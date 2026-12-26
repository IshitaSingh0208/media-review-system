# Architecture

```text
media_review.py        CLI: reads the command, prints the result
src/
  services.py          business logic and SQL
  database.py          tables and connections
  models.py            Media, Movie, WebShow, Song
  factory.py           MediaFactory
  cache.py             Redis cache with fallback
  observer.py          Observer pattern and notifications
  auth.py              register, login, sessions
  logger.py            logging setup
data/                  database file and sample reviews
tests/                 unit tests
docs/                  this documentation
```

## Request flow

```text
command -> media_review.py -> services.py -> database.py
                                  |-> cache.py     (top-rated)
                                  |-> observer.py  (notify favorites)
```

Each layer has one job (separation of concerns), so the logic can be tested
without the CLI.

## Multithreading

`--bulk-review` uses a `ThreadPoolExecutor` with 4 workers. Each thread opens
its own SQLite connection and waits up to 30 seconds if another writer holds
the lock. Several CLI processes can also write at the same time for the same
reason.

## Caching

`--top-rated` reads from Redis first (60 second expiry). Adding a review
clears the cached list so the data is never stale.
