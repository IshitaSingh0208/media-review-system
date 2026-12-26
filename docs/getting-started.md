# Getting Started

## Install

```bash
git clone https://github.com/IshitaSingh0208/media-review-system.git
cd media-review-system
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

## Run

```bash
python media_review.py --list
```

The database file `data/media_review.db` and the sample data are created
automatically on the first run.

## Redis (optional)

Redis makes `--top-rated` faster. If Redis is not running the app still works
and reads from the database instead. The output line `(source: cache)` or
`(source: database)` tells you which one was used.

## Run the tests

```bash
python -m pytest
```

## View these docs

```bash
mkdocs serve
```

Then open <http://127.0.0.1:8000>.
