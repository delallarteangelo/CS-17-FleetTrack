"""Regression coverage for the requested sidebar and donor comparison page."""
from html.parser import HTMLParser
import unittest
from tests import test_api as api_fixture


class Navigation(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links = {}
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a' and 'nav-link' in attrs.get('class', '').split():
            self.links[attrs.get('href')] = attrs


class SystemNavigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = api_fixture.ApiTests('test_vehicle_crud')
        api_fixture.ApiTests.setUpClass()
        cls.addClassCleanup(api_fixture.ApiTests.doClassCleanups)

    def setUp(self):
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.client = self.fixture.client

    def page(self, path):
        with self.client.get(path) as response:
            self.assertEqual(response.status_code, 200, path)
            return response.get_data(as_text=True)

    def test_owner_navigation(self):
        html = self.page('/dashboard')
        self.assertIn('SYSTEM INFORMATION', html)
        links = Navigation(html).links
        for url, label in (('/pipeline', 'Data Pipeline'), ('/compare', 'AI Comparison'), ('/architecture/expanded', 'System Architecture')):
            self.assertEqual(links[url]['aria-label'], label)
        self.assertLess(html.index('SYSTEM INFORMATION'), html.index('aria-label="Data Pipeline"'))
        self.assertLess(html.index('aria-label="System Architecture"'), html.index('class="sidebar-bottom"'))
        self.assertIn('/users', links)

    def test_employee_navigation_and_pipeline_access(self):
        for uid, role in ((2, 'driver'), (3, 'mechanic')):
            with self.subTest(role=role):
                self.fixture.login(uid, role)
                links = Navigation(self.page('/compare')).links
                self.assertNotIn('/pipeline', links)
                self.assertNotIn('/users', links)
                self.assertIn('/compare', links)
                self.assertIn('/architecture/expanded', links)
                self.assertEqual(self.client.get('/pipeline').status_code, 403)
                self.assertEqual('/vehicles' in links, role == 'driver')

    def test_active_navigation(self):
        for path, href in (('/pipeline', '/pipeline'), ('/compare', '/compare'), ('/compare/fuel', '/compare'), ('/compare/legacy', '/compare'), ('/architecture/expanded', '/architecture/expanded')):
            with self.subTest(path=path):
                links = Navigation(self.page(path)).links
                self.assertIn('active', links[href]['class'].split())

    def test_new_comparison_evidence_and_legacy_page(self):
        html = self.page('/compare')
        for heading in ('Desktop Comparison', 'Mobile Comparison', 'Engineered Fuel Entry Form', 'Ten-Criteria Comparison', 'Automated Comparison Results', 'Conclusion and Limitations'):
            self.assertIn(heading, html)
        for value in ('7.69%', '100.0%', '188/188', '/compare/legacy'):
            self.assertIn(value, html)
        self.assertIn('Automated Comparison Results', self.page('/compare/fuel'))
        legacy = self.page('/compare/legacy')
        for image in ('dashboard-before-desktop.png', 'maintenance-before.png'):
            self.assertIn(image, legacy)
        for folder, names in (('ai-slop', ('desktop', 'mobile')), ('engineered', ('desktop', 'mobile', 'form-desktop', 'form-mobile'))):
            for name in names:
                path = f'/static/images/comparison/{folder}/{name}.png'
                self.assertIn(path, html)
                with self.client.get(path) as response:
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.mimetype, 'image/png')
        with self.client.get('/static/css/compare.css') as response:
            self.assertEqual(response.status_code, 200)

    def test_guests_cannot_access_technical_pages(self):
        with self.client.session_transaction() as session:
            session.clear()
        for path in ('/pipeline', '/compare', '/compare/fuel', '/compare/legacy', '/architecture/expanded'):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 302)
                self.assertIn('/login', response.location)
