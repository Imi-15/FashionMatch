"""
database.py
-----------
SQLite database setup using Python's built-in sqlite3.
No external database needed. The file stylematch.db is created
automatically in your project folder on first run.

Tables:
  users   — stores registered users
  outfits — stores saved outfit recommendations
"""

import sqlite3
import os

DB_PATH = os.getenv("DB_PATH", "stylematch.db")


def get_connection():
    """Open a SQLite connection. Creates the file if it doesn't exist."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # lets us access columns by name
    return conn


def init_db():
    """Create all tables if they don't already exist. Safe to call on every startup."""
    conn = get_connection()
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            username        TEXT    UNIQUE NOT NULL,
            email           TEXT    UNIQUE NOT NULL,
            password_hash   TEXT    NOT NULL,
            style_preference TEXT   DEFAULT '',
            favorite_colors TEXT    DEFAULT '',
            stature         TEXT    DEFAULT 'all',
            created_at      TEXT    DEFAULT (datetime('now'))
        )
    """)

    # Outfits table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS outfits (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            outfit_id   TEXT    NOT NULL,
            category    TEXT    DEFAULT '',
            items       TEXT    DEFAULT '[]',
            occasion    TEXT    DEFAULT '',
            season      TEXT    DEFAULT 'all',
            image_url   TEXT    DEFAULT '',
            saved_at    TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()
    print("✅  Database ready (stylematch.db)")
