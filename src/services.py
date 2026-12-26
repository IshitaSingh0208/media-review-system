from concurrent.futures import ThreadPoolExecutor

from src import cache
from src.database import get_connection
from src.factory import MediaFactory
from src.logger import get_logger
from src.observer import load_subject

log = get_logger("services")

TOP_RATED_PREFIX = "top_rated:"


def _row_to_media(row):
    return MediaFactory.create(row["type"], row["id"], row["title"])


# ---------- users ----------

def add_user(name):
    name = name.strip()
    if not name:
        raise ValueError("User name cannot be empty")
    conn = get_connection()
    try:
        if conn.execute("SELECT 1 FROM users WHERE LOWER(name) = LOWER(?)", (name,)).fetchone():
            raise ValueError(f"User '{name}' already exists")
        cur = conn.execute("INSERT INTO users (name) VALUES (?)", (name,))
        conn.commit()
        user_id = cur.lastrowid
    finally:
        conn.close()
    log.info("User added: id=%s name=%s", user_id, name)
    return user_id


def list_users():
    conn = get_connection()
    rows = conn.execute("""
        SELECT u.id, u.name, COUNT(r.id) AS total_reviews
        FROM users u LEFT JOIN reviews r ON r.user_id = u.id
        GROUP BY u.id ORDER BY u.id""").fetchall()
    conn.close()
    return [(r["id"], r["name"], r["total_reviews"]) for r in rows]


# ---------- media and reviews ----------

def list_media():
    conn = get_connection()
    rows = conn.execute("SELECT id, title, type FROM media ORDER BY id").fetchall()
    conn.close()
    return [_row_to_media(r) for r in rows]


def add_review(media_id, user_id, rating, comment):
    if not 1 <= rating <= 5:
        log.warning("Rejected review: rating %s out of range (media=%s user=%s)",
                    rating, media_id, user_id)
        raise ValueError("Rating must be between 1 and 5")

    conn = get_connection()
    try:
        media = conn.execute("SELECT id, title FROM media WHERE id = ?",
                             (media_id,)).fetchone()
        if not media:
            log.warning("Rejected review: media %s not found", media_id)
            raise ValueError(f"Media with id {media_id} not found")
        user = conn.execute("SELECT id, name FROM users WHERE id = ?",
                            (user_id,)).fetchone()
        if not user:
            log.warning("Rejected review: user %s not found", user_id)
            raise ValueError(f"User with id {user_id} not found")

        conn.execute(
            "INSERT INTO reviews (media_id, user_id, rating, comment) VALUES (?, ?, ?, ?)",
            (media_id, user_id, rating, comment),
        )
        conn.commit()
    finally:
        conn.close()

    log.info("Review added: media=%s user=%s rating=%s", media_id, user_id, rating)

    # Data changed, so the cached top-rated list is now out of date
    cache.delete_prefix(TOP_RATED_PREFIX)

    # Observer pattern: tell everyone who marked this media as favorite
    subject = load_subject(media_id)
    subject.notify({"media_id": media_id, "title": media["title"],
                    "user_id": user_id, "user_name": user["name"], "rating": rating})


def search_media(title):
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, title, type FROM media WHERE title LIKE ? ORDER BY title",
        (f"%{title}%",),
    ).fetchall()
    conn.close()
    log.info("Search '%s' returned %d result(s)", title, len(rows))
    return [_row_to_media(r) for r in rows]


def top_rated(limit=5):
    """Return (results, source). source is 'cache' or 'database'."""
    key = f"{TOP_RATED_PREFIX}{limit}"

    cached = cache.get(key)
    if cached is not None:
        log.info("top_rated served from cache")
        results = [(MediaFactory.create(c["type"], c["id"], c["title"]),
                    c["avg"], c["total"]) for c in cached]
        return results, "cache"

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
    log.info("top_rated served from database")

    cache.put(key, [{"id": r["id"], "title": r["title"], "type": r["type"],
                     "avg": r["avg_rating"], "total": r["total_reviews"]} for r in rows])
    results = [(_row_to_media(r), r["avg_rating"], r["total_reviews"]) for r in rows]
    return results, "database"


def recommend(user_id, limit=5):
    """Best-rated media that this user has not reviewed yet."""
    conn = get_connection()
    try:
        if not conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone():
            raise ValueError(f"User with id {user_id} not found")
        rows = conn.execute("""
            SELECT m.id, m.title, m.type,
                   ROUND(AVG(r.rating), 2) AS avg_rating,
                   COUNT(r.id) AS total_reviews
            FROM media m
            JOIN reviews r ON r.media_id = m.id
            WHERE m.id NOT IN (SELECT media_id FROM reviews WHERE user_id = ?)
            GROUP BY m.id
            ORDER BY avg_rating DESC, total_reviews DESC
            LIMIT ?
        """, (user_id, limit)).fetchall()
    finally:
        conn.close()
    log.info("Recommendations for user %s: %d item(s)", user_id, len(rows))
    return [(_row_to_media(r), r["avg_rating"], r["total_reviews"]) for r in rows]


# ---------- bulk review with threading ----------

def _parse_line(line):
    """File format: media_id, rating, comment  (comment may contain commas)."""
    parts = [p.strip() for p in line.split(",", 2)]
    if len(parts) != 3:
        raise ValueError("expected: media_id, rating, comment")
    media_id, rating, comment = parts
    if not (media_id.isdigit() and rating.isdigit()):
        raise ValueError("media_id and rating must be numbers")
    return int(media_id), int(rating), comment


def bulk_review(path, user_id=1, workers=4):
    """Read reviews from a file and save them using several threads."""
    log.info("Bulk review started: file=%s user=%s workers=%s", path, user_id, workers)
    with open(path, encoding="utf-8") as f:
        lines = list(enumerate(f, start=1))

    jobs = []
    errors = []
    for line_no, raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue                          # skip blank lines and comments
        if line.split(",")[0].strip().lower() == "media_id":
            continue                          # skip a header row
        try:
            jobs.append((line_no, *_parse_line(line)))
        except ValueError as e:
            log.warning("Bulk review line %d skipped: %s", line_no, e)
            errors.append((line_no, str(e)))

    parse_failures = len(errors)

    def worker(job):
        line_no, media_id, rating, comment = job
        try:
            add_review(media_id, user_id, rating, comment)
            return line_no, None
        except Exception as e:                # one bad line must not stop the others
            return line_no, str(e)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(worker, jobs))

    for line_no, err in results:
        if err:
            errors.append((line_no, err))

    total = len(jobs) + parse_failures
    success = len(jobs) - (len(errors) - parse_failures)
    log.info("Bulk review finished: %d/%d added", success, total)
    return {"total": total, "success": success, "errors": sorted(errors)}
