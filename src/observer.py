"""Observer pattern.

ReviewSubject = the thing being watched (reviews of ONE media item).
Observer      = a user who marked that media as favorite. When a new review
                is added, every observer is told, and each saves a
                notification that is shown the next time the CLI is run.
"""
from src.database import get_connection
from src.logger import get_logger

log = get_logger("observer")


class Observer:
    def update(self, event):
        raise NotImplementedError


class UserObserver(Observer):
    """Saves a notification for one user who follows the media."""

    def __init__(self, user_id):
        self.user_id = user_id

    def update(self, event):
        if event["user_id"] == self.user_id:   # no alert about your own review
            return
        message = (f"New {event['rating']}-star review on "
                   f"'{event['title']}' by {event['user_name']}")
        conn = get_connection()
        try:
            conn.execute(
                "INSERT INTO notifications (user_id, media_id, message) VALUES (?, ?, ?)",
                (self.user_id, event["media_id"], message))
            conn.commit()
        finally:
            conn.close()


class ReviewSubject:
    def __init__(self):
        self._observers = []

    def attach(self, observer):
        self._observers.append(observer)

    def detach(self, observer):
        self._observers.remove(observer)

    def notify(self, event):
        for observer in self._observers:
            observer.update(event)
        log.debug("Notified %d observer(s) for media %s",
                  len(self._observers), event["media_id"])


def load_subject(media_id):
    """Build a subject with one observer per user who favorited this media."""
    subject = ReviewSubject()
    conn = get_connection()
    rows = conn.execute("SELECT user_id FROM favorites WHERE media_id = ?",
                        (media_id,)).fetchall()
    conn.close()
    for row in rows:
        subject.attach(UserObserver(row["user_id"]))
    return subject


def add_favorite(user_id, media_id):
    """Follow a media item. Returns True if new, False if already following."""
    conn = get_connection()
    try:
        if not conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone():
            raise ValueError(f"User with id {user_id} not found")
        if not conn.execute("SELECT 1 FROM media WHERE id = ?", (media_id,)).fetchone():
            raise ValueError(f"Media with id {media_id} not found")
        cur = conn.execute(
            "INSERT OR IGNORE INTO favorites (user_id, media_id) VALUES (?, ?)",
            (user_id, media_id))
        conn.commit()
        added = cur.rowcount == 1
    finally:
        conn.close()
    if added:
        log.info("User %s added media %s to favorites", user_id, media_id)
    return added


def get_unread(user_id):
    """Return the user's unread notifications and mark them as read."""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT created_at, message FROM notifications "
            "WHERE user_id = ? AND is_read = 0 ORDER BY id", (user_id,)).fetchall()
        conn.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ? AND is_read = 0",
                     (user_id,))
        conn.commit()
    finally:
        conn.close()
    if rows:
        log.info("Showed %d unread notification(s) to user %s", len(rows), user_id)
    return [(r["created_at"], r["message"]) for r in rows]


def get_media_notifications(user_id, media_id, limit=10):
    """Latest notifications for one media item (read or unread)."""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT created_at, message FROM notifications "
            "WHERE user_id = ? AND media_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, media_id, limit)).fetchall()
        conn.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ? AND media_id = ?",
                     (user_id, media_id))
        conn.commit()
    finally:
        conn.close()
    return [(r["created_at"], r["message"]) for r in rows]
