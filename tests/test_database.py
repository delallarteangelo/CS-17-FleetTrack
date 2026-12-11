
from pathlib import Path

from tests.base import DatabaseTestCase


class TestDatabase(DatabaseTestCase):
    """Verify database initialization and isolation."""

    def test_database_file_exists(self):

        self.assertTrue(
            self.database_path.exists()
        )

    def test_database_path_is_isolated(self):

        actual_path = Path(
            self.db.execute(
                "PRAGMA database_list"
            ).fetchone()["file"]
        ).resolve()

        self.assertEqual(
            actual_path,
            self.database_path
        )

        self.assertNotEqual(
            actual_path,
            (
                self.project_root
                / "database"
                / "fleettrack.db"
            ).resolve()
        )

    def test_all_required_tables_exist(self):

        expected_tables = {
            "users",
            "vehicles",
            "fuel_logs",
            "maintenance_schedules",
            "maintenance_records",
            "vehicle_assignments",
            "audit_logs",
            "pipeline_runs",
            "pipeline_stage_logs",
            "pipeline_results",
            "holiday_cache"
        }

        actual_tables = {
            row["name"]
            for row in self.db.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
            """)
        }

        self.assertTrue(
            expected_tables.issubset(actual_tables)
        )

    def test_new_database_has_no_users(self):

        count = self.db.execute("""
            SELECT COUNT(*) FROM users
        """).fetchone()[0]

        self.assertEqual(count, 0)

    def test_new_database_has_no_vehicles(self):

        count = self.db.execute("""
            SELECT COUNT(*) FROM vehicles
        """).fetchone()[0]

        self.assertEqual(count, 0)

    def test_foreign_keys_are_enabled(self):

        enabled = self.db.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0]

        self.assertEqual(enabled, 1)

    def test_database_integrity(self):

        result = self.db.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        self.assertEqual(result, "ok")

    def test_foreign_key_integrity(self):

        violations = self.db.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        self.assertEqual(len(violations), 0)

    def test_database_write_and_read(self):

        self.db.execute("""
            CREATE TABLE test_probe (
                id INTEGER PRIMARY KEY,
                message TEXT NOT NULL
            )
        """)

        self.db.execute("""
            INSERT INTO test_probe (message)
            VALUES (?)
        """, ("FleetTrack test record",))

        self.db.commit()

        result = self.db.execute("""
            SELECT message
            FROM test_probe
        """).fetchone()

        self.assertEqual(
            result["message"],
            "FleetTrack test record"
        )

    def test_previous_test_records_do_not_exist(self):

        result = self.db.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name = ?
        """, ("test_probe",)).fetchone()

        self.assertIsNone(result)
