import pytest

from src import auth, cache, database, observer, services
from src.factory import MediaFactory
from src.models import Movie, Song


@pytest.fixture(autouse=True)
def fresh_env(tmp_path, monkeypatch):
    """Every test gets its own empty database, no Redis and its own session file."""
    monkeypatch.setattr(database, "DB_NAME", str(tmp_path / "test.db"))
    monkeypatch.setattr(cache, "_get_client", lambda: None)
    monkeypatch.setattr(auth, "SESSION_FILE", str(tmp_path / "session.json"))
    database.init_db()
    database.seed_data()


class FakeRedis:
    """Tiny in-memory stand-in for Redis, so tests need no server."""
    def __init__(self):
        self.data = {}

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value, ex=None):
        self.data[key] = value

    def scan_iter(self, pattern):
        prefix = pattern.rstrip("*")
        return [k for k in list(self.data) if k.startswith(prefix)]

    def delete(self, key):
        self.data.pop(key, None)


# ---------- Factory pattern ----------

def test_factory_creates_correct_type():
    assert isinstance(MediaFactory.create("movie", 1, "X"), Movie)
    assert isinstance(MediaFactory.create("song", 2, "Y"), Song)


def test_factory_rejects_unknown_type():
    with pytest.raises(ValueError):
        MediaFactory.create("book", 1, "Z")


# ---------- reviews, search, top rated, recommend ----------

def test_add_review_rejects_bad_rating():
    with pytest.raises(ValueError):
        services.add_review(1, 1, 9, "bad")


def test_add_review_rejects_unknown_media():
    with pytest.raises(ValueError):
        services.add_review(999, 1, 4, "nope")


def test_add_review_rejects_unknown_user():
    with pytest.raises(ValueError):
        services.add_review(1, 999, 4, "nope")


def test_search_is_partial_match():
    assert [m.title for m in services.search_media("idiot")] == ["3 Idiots"]


def test_top_rated_orders_by_average():
    services.add_review(1, 1, 5, "a")
    services.add_review(2, 1, 3, "b")
    results, source = services.top_rated()
    assert results[0][0].title == "Inception"
    assert source == "database"


def test_recommend_skips_already_reviewed():
    services.add_review(1, 1, 5, "a")
    services.add_review(2, 2, 5, "b")
    titles = [m.title for m, _, _ in services.recommend(1)]
    assert "Inception" not in titles
    assert "3 Idiots" in titles


def test_add_user_and_duplicate():
    new_id = services.add_user("Kabir")
    assert new_id > 3
    with pytest.raises(ValueError):
        services.add_user("kabir")


# ---------- Redis cache ----------

def test_top_rated_uses_cache_then_refreshes(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(cache, "_get_client", lambda: fake)
    services.add_review(1, 1, 5, "a")
    _, first = services.top_rated()
    _, second = services.top_rated()
    assert (first, second) == ("database", "cache")
    services.add_review(2, 1, 4, "b")      # new data must clear the cache
    _, third = services.top_rated()
    assert third == "database"


# ---------- bulk review and multithreading ----------

def test_bulk_review_counts_good_and_bad_lines(tmp_path):
    f = tmp_path / "reviews.txt"
    f.write_text("# media_id, rating, comment\n1, 5, Great\n2, 4, Fine, with comma\n"
                 "1, 9, Bad rating\n99, 4, No media\nabc, 4, Not a number\n",
                 encoding="utf-8")
    summary = services.bulk_review(str(f))
    assert summary["total"] == 5
    assert summary["success"] == 2
    assert len(summary["errors"]) == 3


def test_bulk_review_threads_save_every_line(tmp_path):
    f = tmp_path / "many.txt"
    f.write_text("\n".join(f"1, 5, review {i}" for i in range(40)), encoding="utf-8")
    summary = services.bulk_review(str(f), user_id=1, workers=8)
    assert summary["success"] == 40
    conn = database.get_connection()
    count = conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
    conn.close()
    assert count == 40


# ---------- Observer pattern ----------

def test_favorite_gets_alert_on_new_review():
    observer.add_favorite(1, 1)
    services.add_review(1, 2, 5, "wow")
    notes = observer.get_unread(1)
    assert len(notes) == 1 and "Inception" in notes[0][1]
    assert observer.get_unread(1) == []          # already read


def test_reviewer_is_not_alerted_about_own_review():
    observer.add_favorite(2, 1)
    services.add_review(1, 2, 5, "mine")
    assert observer.get_unread(2) == []


def test_media_notification_history():
    observer.add_favorite(1, 1)
    services.add_review(1, 2, 4, "a")
    services.add_review(1, 3, 5, "b")
    assert len(observer.get_media_notifications(1, 1)) == 2


def test_add_favorite_twice_returns_false():
    assert observer.add_favorite(1, 1) is True
    assert observer.add_favorite(1, 1) is False


# ---------- authentication ----------

def test_register_login_logout():
    auth.register("Neha", "secret1")
    uid, name = auth.login("neha", "secret1")
    assert name == "Neha" and auth.current_user_id() == uid
    assert auth.logout() is True
    assert auth.current_user_id() is None


def test_login_rejects_wrong_password():
    auth.register("Neha", "secret1")
    with pytest.raises(ValueError):
        auth.login("Neha", "wrong")


def test_password_is_not_stored_in_plain_text():
    auth.register("Neha", "secret1")
    conn = database.get_connection()
    stored = conn.execute("SELECT password_hash FROM users WHERE name = 'Neha'").fetchone()[0]
    conn.close()
    assert "secret1" not in stored


def test_expired_session_is_ignored(monkeypatch):
    auth.register("Neha", "secret1")
    monkeypatch.setattr(auth, "SESSION_SECONDS", -1)
    auth.login("Neha", "secret1")
    assert auth.current_user_id() is None
