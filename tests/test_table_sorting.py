"""Regression tests for user filters and pagination, and maintenance sorting."""
import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from flask import template_rendered
from config import Config


class TableSortingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bootstrap = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.bootstrap.cleanup)
        with patch.object(Config, 'DATABASE', Path(cls.bootstrap.name) / 'bootstrap.db'), patch.dict(os.environ, {'SECRET_KEY': 'table-tests-only'}):
            from app import app
        cls.app = app

    def setUp(self):
        from database.db import init_db, get_db
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        old = self.app.config.copy()
        def restore():
            self.app.config.clear()
            self.app.config.update(old)
        self.addCleanup(restore)
        self.app.config.update(TESTING=True, DATABASE=Path(self.temp.name) / 'test.db', SECRET_KEY='table-tests-only', WTF_CSRF_ENABLED=False, SESSION_COOKIE_SECURE=False)
        with self.app.app_context():
            init_db()
            db = get_db()
            db.execute("INSERT INTO users(full_name,email,password_hash,role) VALUES('Owner','owner@example.test','test','fleet_owner')")
            # Mix the roles in insertion order. Some names repeat to check stable ordering.
            for i in range(22):
                role = 'driver' if i % 2 == 0 else 'mechanic'
                db.execute('INSERT INTO users(full_name,email,password_hash,role) VALUES(?,?,?,?)', (f'Employee {i//4:02d}',f'user{i}@example.test','test',role))
            db.commit()
        self.client = self.app.test_client()
        self.login(1, 'fleet_owner')

    def login(self, user_id, role):
        with self.client.session_transaction() as session:
            session.clear()
            session.update(user_id=user_id, role=role, session_version=0)

    def rendered(self, path):
        contexts = []
        def capture(sender, template, context, **extra):
            contexts.append(context)
        with template_rendered.connected_to(capture, self.app):
            response = self.client.get(path)
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True)[:500])
        self.assertEqual(len(contexts), 1)
        return contexts[0], response.get_data(as_text=True)

    def test_user_pagination_and_boundaries(self):
        all_ids = []
        for page, length in ((1, 10), (2, 10), (3, 3)):
            ctx, html = self.rendered(f'/users?page={page}')
            self.assertEqual(len(ctx['users']), length)
            self.assertEqual(ctx['stats']['total_users'], 23)
            self.assertEqual(ctx['pages'], 3)
            self.assertIn(f'Showing {(page-1)*10+1}\u2013{min(page*10,23)} of 23 users', html)
            self.assertIn(f'aria-current="page" aria-label="Page {page}"', html)
            all_ids.extend(u['id'] for u in ctx['users'])
        self.assertEqual(len(set(all_ids)), 23)
        self.assertEqual(all_ids[0], 1)  # Original default owner-first order.
        for query, expected in [('page=-3',1),('page=invalid',1),('page=999',3)]:
            self.assertEqual(self.rendered('/users?'+query)[0]['page'],expected)

    def test_role_filter_across_all_pages(self):
        for role in ('driver', 'mechanic'):
            users = []
            for page, length in ((1, 10), (2, 1)):
                ctx, html = self.rendered(f'/users?role={role}&page={page}')
                self.assertEqual(ctx['filtered_total'], 11)
                self.assertEqual(ctx['stats']['total_users'], 23)
                self.assertEqual(ctx['pages'], 2)
                self.assertEqual(len(ctx['users']), length)
                self.assertIn(f'<option value="{role}" selected>', html)
                self.assertIn(f'role={role}&amp;page={3-page}', html)
                self.assertIn(f'Showing {(page-1)*10+1}–{min(page*10,11)} of 11 users', html)
                self.assertNotIn('role_sort', html)
                self.assertNotIn('aria-sort=', html)
                users.extend(ctx['users'])
            self.assertTrue(all(u['role'] == role for u in users))
            self.assertEqual(len({u['id'] for u in users}), 11)
            order = [(u['full_name'],u['id']) for u in users]
            self.assertEqual(order, sorted(order))
        ctx, html = self.rendered('/users?role=fleet_owner')
        self.assertEqual([u['id'] for u in ctx['users']], [1])
        self.assertIn('Protected', html)
        self.assertEqual(self.rendered('/users?role=driver&page=999')[0]['page'], 2)

    def test_user_search_by_name_and_email(self):
        ctx, html = self.rendered('/users?q=EMPLOYEE+00')
        self.assertEqual(ctx['filtered_total'], 4)
        self.assertTrue(all(u['full_name'] == 'Employee 00' for u in ctx['users']))
        self.assertIn('value="EMPLOYEE 00"', html)
        ctx, _ = self.rendered('/users?q=+USER20%40EXAMPLE.TEST+')
        self.assertEqual([u['email'] for u in ctx['users']], ['user20@example.test'])
        self.assertEqual(ctx['search'], 'USER20@EXAMPLE.TEST')
        # Search applies across all pages, not just the initially displayed rows.
        ctx, _ = self.rendered('/users?q=Employee+05')
        self.assertEqual(ctx['filtered_total'], 2)
        self.assertEqual(len(ctx['users']), 2)

    def test_user_combined_filters_and_pagination(self):
        ctx, html = self.rendered('/users?q=Employee&role=mechanic&page=2')
        self.assertEqual(ctx['filtered_total'], 11)
        self.assertEqual(len(ctx['users']), 1)
        self.assertEqual(ctx['users'][0]['role'], 'mechanic')
        self.assertIn('q=Employee&amp;role=mechanic&amp;page=1', html)
        self.assertIn('value="Employee"', html)
        self.assertIn('<option value="mechanic" selected>', html)
        self.assertIn('href="/users">Reset</a>', html)
        ctx, _ = self.rendered('/users?q=Employee+00&role=driver')
        self.assertEqual(ctx['filtered_total'], 2)
        self.assertTrue(all(u['role']=='driver' and u['full_name']=='Employee 00' for u in ctx['users']))
        self.assertEqual(self.rendered('/users')[0]['filtered_total'], 23)

    def test_user_empty_results_and_literal_search(self):
        for query in ('q=nonexistent', 'q=%25', 'q=_', 'q=%27+OR+1%3D1--', 'q=Owner&role=driver'):
            ctx, html = self.rendered('/users?' + query + '&page=99')
            self.assertEqual(ctx['filtered_total'], 0)
            self.assertEqual(len(ctx['users']), 0)
            self.assertEqual(ctx['page'], 1)
            self.assertEqual(ctx['pages'], 1)
            self.assertIn('Showing 0–0 of 0 users', html)
            self.assertIn('No users match your search or role filter.', html)
            self.assertNotIn('rel="next"', html)
            self.assertNotIn('rel="prev"', html)

    def test_user_invalid_filter_legacy_sort_and_access(self):
        ctx, html = self.rendered('/users?role=invalid&role_sort=desc')
        self.assertEqual(ctx['selected_role'], '')
        self.assertEqual(ctx['filtered_total'], 23)
        self.assertEqual(ctx['users'][0]['id'], 1)
        self.assertNotIn('role_sort', html)
        self.login(2, 'driver')
        self.assertEqual(self.client.get('/users?role=driver&q=Employee').status_code, 403)
        self.login(3, 'mechanic')
        self.assertEqual(self.client.get('/users?page=2').status_code, 403)

    def seed_schedules(self):
        from database.db import get_db
        today = date.today()
        with self.app.app_context():
            db = get_db()
            for i in range(1,15):
                db.execute('INSERT INTO vehicles(vehicle_name,plate_number,vehicle_type,make_model,year,fuel_type,current_odometer,status) VALUES(?,?,?,?,?,?,?,?)', (f'Test Fleet {i:02d}',f'TEST-{i:02d}','Van' if i<=12 else 'Truck','Test',2020,'Diesel',100,'Under Maintenance' if i==2 else 'Active'))
                # Date boundary and mileage boundary both count as due today.
                if i%2 == 0:
                    db.execute("INSERT INTO maintenance_schedules(vehicle_id,maintenance_name,schedule_type,next_due_odometer) VALUES(?,?,'mileage',100)", (i,'Due mileage'))
                else:
                    db.execute("INSERT INTO maintenance_schedules(vehicle_id,maintenance_name,schedule_type,next_due_date) VALUES(?,?,'date',?)", (i,'Upcoming date',(today+timedelta(days=2)).isoformat()))
                if i==2:
                    db.execute("INSERT INTO maintenance_schedules(vehicle_id,maintenance_name,schedule_type,next_due_date) VALUES(?,?,'date',?)", (i,'Due today',today.isoformat()))
                    db.execute("INSERT INTO maintenance_schedules(vehicle_id,maintenance_name,schedule_type,next_due_odometer) VALUES(?,?,'mileage',101)", (i,'Upcoming mileage'))
            db.commit()

    def test_maintenance_sort_before_pagination_and_details(self):
        self.seed_schedules()
        for uid, role in ((1,'fleet_owner'),(3,'mechanic')):
            self.login(uid, role)
            for direction in ('asc','desc'):
                groups = []
                for page in (1,2):
                    ctx, html = self.rendered(f'/maintenance?status_sort={direction}&page={page}')
                    self.assertEqual(len(ctx['groups']),10 if page==1 else 4)
                    groups.extend(ctx['groups'])
                    self.assertIn('name="status_sort" value="'+direction+'"',html)
                    self.assertIn('status_sort='+direction+'&amp;page='+str(3-page),html)
                    self.assertIn('aria-sort="'+('ascending' if direction=='asc' else 'descending')+'"',html)
                keys = [not bool(group['overdue']) for group in groups]
                self.assertEqual(keys,sorted(keys,reverse=direction=='desc'))
                self.assertEqual(len({g['id'] for g in groups}),14)
                mixed = next(g for g in groups if g['id']==2)
                self.assertEqual(mixed['overdue'],2)
                due_flags = [s['maintenance_name'].startswith('Due') for s in mixed['schedules']]
                self.assertEqual(due_flags, [True,True,False] if direction=='asc' else [False,True,True])

    def test_maintenance_sort_preserves_filters_and_focus(self):
        self.seed_schedules()
        self.login(3,'mechanic')
        ctx, html = self.rendered('/maintenance?q=Test&vehicle_type=Van&status_sort=desc')
        self.assertEqual(ctx['filtered_count'],12)
        self.assertTrue(all(g['type']=='Van' for g in ctx['groups']))
        self.assertIn('q=Test&amp;vehicle_type=Van&amp;status=',html)
        ctx, _ = self.rendered('/maintenance?status=Under+Maintenance&status_sort=asc')
        self.assertEqual([g['id'] for g in ctx['groups']],[2])
        self.login(1,'fleet_owner')
        ctx, html = self.rendered('/maintenance?status_sort=desc&vehicle_id=2')
        self.assertIn(2,[g['id'] for g in ctx['groups']])
        self.assertIn('id="maintenance-2"',html)
        self.assertIn('aria-controls="maintenance-2" aria-expanded="true"',html)
        self.assertNotIn('id="maintenance-"',html)
        self.assertEqual(self.rendered('/maintenance?status_sort=invalid')[0]['status_sort'],'')
        self.login(2,'driver')
        self.assertEqual(self.client.get('/maintenance?status_sort=desc').status_code,403)
