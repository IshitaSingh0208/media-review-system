import os
import sqlite3

# Project root = one level above src/. The DB lives in data/ so the path
# is the same no matter which folder you run the program from.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_NAME = os.path.join(BASE_DIR, "data", "media_review.db")


def get_connection():
    os.makedirs(os.path.dirname(DB_NAME), exist_ok=True)
    # timeout=30: if another thread/CLI is writing, wait up to 30s instead of
    # failing with "database is locked" (needed for concurrent submissions)
    conn = sqlite3.connect(DB_NAME, timeout=30)
    conn.row_factory = sqlite3.Row            # access columns by name
    conn.execute("PRAGMA foreign_keys = ON")  # SQLite ignores foreign keys unless enabled
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            password_hash TEXT,
            salt TEXT
        )""")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS media (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            type TEXT NOT NULL CHECK(type IN ('movie','webshow','song'))
        )""")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            media_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
            comment TEXT,
            FOREIGN KEY (media_id) REFERENCES media(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )""")

    # A user's favorite media (the Observer pattern watches these)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            media_id INTEGER NOT NULL,
            UNIQUE(user_id, media_id),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (media_id) REFERENCES media(id)
        )""")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            media_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (media_id) REFERENCES media(id)
        )""")

    conn.commit()
    conn.close()


def seed_data():
    """Insert sample users and media, only if the media table is empty."""
    conn = get_connection()
    count = conn.execute("SELECT COUNT(*) FROM media").fetchone()[0]
    if count > 0:
        conn.close()
        return

    conn.executemany("INSERT INTO users (name) VALUES (?)",
                     [("Ishita",), ("Aman",), ("Riya",)])

    conn.executemany("INSERT INTO media (title, type) VALUES (?, ?)", [
        ("Inception", "movie"), ("3 Idiots", "movie"), ("Dangal", "movie"),
        ("Mirzapur", "webshow"), ("Panchayat", "webshow"), ("Scam 1992", "webshow"),
        ("Kesariya", "song"), ("Tum Hi Ho", "song"), ("Chaiyya Chaiyya", "song"),
    ])
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database ready")
