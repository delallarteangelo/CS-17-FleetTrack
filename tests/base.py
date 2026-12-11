
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from flask import Flask

from database.db import init_app, get_db


class DatabaseTestCase(unittest.TestCase):
    """Reusable isolated database fixture."""

    def setUp(self):
        """Create a clean database before each test."""

        self.temp_directory = TemporaryDirectory()

        self.addCleanup(
            self.temp_directory.cleanup
        )

        self.database_path = (
            Path(self.temp_directory.name)
            / "fleettrack-test.db"
        ).resolve()

        self.project_root = (
            Path(__file__).resolve().parent.parent
        )

        self.app = Flask(
            __name__,
            root_path=str(self.project_root)
        )

        self.app.config.update(
            TESTING=True,
            SECRET_KEY="fleettrack-testing-secret",
            DATABASE=self.database_path,
            SESSION_COOKIE_SECURE=False
        )

        init_app(self.app)

        self.context = self.app.app_context()

        self.context.push()

        self.addCleanup(
            self.context.pop
        )

        self.db = get_db()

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
