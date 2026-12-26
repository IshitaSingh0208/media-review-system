"""Authentication and session management (bonus).

- register: stores a salted, hashed password (never the real password)
- login:    checks the password and writes a session file with an expiry time
- logout:   deletes the session file
- current_user_id: who is logged in right now (None if nobody / expired)
"""
import hashlib
import hmac
import json
import os
import time

from src.database import get_connection
from src.logger import get_logger

log = get_logger("auth")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SESSION_FILE = os.path.join(BASE_DIR, ".session")
SESSION_SECONDS = 3600          # a session lasts 1 hour


def _hash_password(password, salt_hex):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                               bytes.fromhex(salt_hex), 100_000).hex()


def register(name, password):
    name = name.strip()
    if not name:
        raise ValueError("User name cannot be empty")
    if len(password) < 4:
        raise ValueError("Password must be at least 4 characters")

    salt = os.urandom(16).hex()
    conn = get_connection()
    try:
        if conn.execute("SELECT 1 FROM users WHERE LOWER(name) = LOWER(?)", (name,)).fetchone():
            raise ValueError(f"User '{name}' already exists")
        cur = conn.execute(
            "INSERT INTO users (name, password_hash, salt) VALUES (?, ?, ?)",
            (name, _hash_password(password, salt), salt))
        conn.commit()
        user_id = cur.lastrowid
    finally:
        conn.close()
    log.info("User registered: id=%s name=%s", user_id, name)
    return user_id


def login(name, password):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id, name, password_hash, salt FROM users WHERE LOWER(name) = LOWER(?)",
            (name.strip(),)).fetchone()
    finally:
        conn.close()

    # same message for "no such user" and "wrong password", so nothing leaks
    if not row or not row["password_hash"] or not hmac.compare_digest(
            row["password_hash"], _hash_password(password, row["salt"])):
        log.warning("Failed login attempt for '%s'", name)
        raise ValueError("Invalid username or password")

    with open(SESSION_FILE, "w", encoding="utf-8") as f:
        json.dump({"user_id": row["id"], "name": row["name"],
                   "expires_at": time.time() + SESSION_SECONDS}, f)
    log.info("User logged in: id=%s", row["id"])
    return row["id"], row["name"]


def logout():
    if os.path.exists(SESSION_FILE):
        os.remove(SESSION_FILE)
        log.info("User logged out")
        return True
    return False


def current_user_id():
    """Return the logged-in user id, or None if there is no valid session."""
    try:
        with open(SESSION_FILE, encoding="utf-8") as f:
            session = json.load(f)
    except (OSError, ValueError):
        return None
    if time.time() > session.get("expires_at", 0):
        log.info("Session expired for user %s", session.get("user_id"))
        logout()
        return None
    return session.get("user_id")
