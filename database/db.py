
import sqlite3

from flask import current_app, g

from database.migrations import run_migrations


def get_db():

    if "db" not in g:

        g.db = sqlite3.connect(
            current_app.config["DATABASE"]
        )

        g.db.row_factory = sqlite3.Row

        g.db.execute(
            "PRAGMA foreign_keys = ON"
        )

    return g.db


def close_db(error=None):

    db = g.pop("db", None)

    if db is not None:

        db.close()


def init_db():

    db = get_db()

    # CREATE DATABASE TABLES

    with current_app.open_resource(
        "database/schema.sql"
    ) as schema:

        db.executescript(
            schema.read().decode("utf-8")
        )

    db.commit()

    # UPDATE EXISTING DATABASE STRUCTURE

    run_migrations(db)


def init_app(app):

    app.teardown_appcontext(close_db)

    with app.app_context():

        init_db()
