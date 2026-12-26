# Media Review System

A CLI app to review movies, web shows and songs. Built with Python, SQLite,
Redis (cache), multithreading, the Factory and Observer patterns, and tested with pytest.

## Quick start

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python media_review.py --list
```

## Commands

| Operation | Command |
|---|---|
| View all media | `python media_review.py --list` |
| Add a review | `python media_review.py --review <media_id> <rating> <comment>` |
| Add multiple reviews | `python media_review.py --bulk-review <file_name>` |
| Search by title | `python media_review.py --search <title>` |
| Get top-rated | `python media_review.py --top-rated` |
| Get recommendations | `python media_review.py --recommend <user_id>` |
| Get notifications | `python media_review.py --notification <media_id>` |

More commands and details are in the `docs/` folder (run `mkdocs serve`).

## Tests

```bash
python -m pytest
```
