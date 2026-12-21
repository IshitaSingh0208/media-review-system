from src.database import get_connection
from src.factory import MediaFactory


def _row_to_media(row):
    return MediaFactory.create(row["type"], row["id"], row["title"])


def list_media():
    conn = get_connection()
    rows = conn.execute("SELECT id, title, type FROM media ORDER BY id").fetchall()
    conn.close()
    return [_row_to_media(r) for r in rows]


def add_review(media_id, user_id, rating, comment):
    if not 1 <= rating <= 5:
        raise ValueError("Rating must be between 1 and 5")

    conn = get_connection()
    try:
        exists = conn.execute("SELECT 1 FROM media WHERE id = ?", (media_id,)).fetchone()
        if not exists:
            raise ValueError(f"Media with id {media_id} not found")

        conn.execute(
            "INSERT INTO reviews (media_id, user_id, rating, comment) VALUES (?, ?, ?, ?)",
            (media_id, user_id, rating, comment),
        )
        conn.commit()
    finally:
        conn.close()


def search_media(title):
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, title, type FROM media WHERE title LIKE ? ORDER BY title",
        (f"%{title}%",),
    ).fetchall()
    conn.close()
    return [_row_to_media(r) for r in rows]


def top_rated(limit=5):
    conn = get_connection()
    rows = conn.execute("""
        SELECT m.id, m.title, m.type,
               ROUND(AVG(r.rating), 2) AS avg_rating,
               COUNT(r.id) AS total_reviews
        FROM media m
        JOIN reviews r ON r.media_id = m.id
        GROUP BY m.id
        ORDER BY avg_rating DESC, total_reviews DESC
        LIMIT ?
    """, (limit,)).fetchall()
    conn.close()
    return [(_row_to_media(r), r["avg_rating"], r["total_reviews"]) for r in rows]