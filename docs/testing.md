# Testing

```bash
python -m pytest
```

Every test uses its own temporary database, a fake Redis and a temporary
session file, so tests never touch real data and need no server.

Covered: Factory pattern, review validation, search, top-rated ordering,
recommendations, Redis caching and clearing, bulk review with 40 threaded
reviews, Observer notifications, and login / logout / session expiry.
