# CLI Commands

| Operation | Command |
|---|---|
| View all media | `python media_review.py --list` |
| Add a review | `python media_review.py --review <media_id> <rating> <comment>` |
| Add multiple reviews | `python media_review.py --bulk-review <file_name>` |
| Search by title | `python media_review.py --search <title>` |
| Get top-rated | `python media_review.py --top-rated` |
| Get recommendations | `python media_review.py --recommend <user_id>` |
| Get notifications | `python media_review.py --notification <media_id>` |
| Add a user | `python media_review.py --add-user <name>` |
| List users | `python media_review.py --list-users` |
| Register (bonus) | `python media_review.py --register <name> <password>` |
| Log in (bonus) | `python media_review.py --login <name> <password>` |
| Log out (bonus) | `python media_review.py --logout` |

## Which user is acting?

1. `--user <id>` if given
2. otherwise the logged-in user
3. otherwise user 1 (default)

## Bulk review file

```text
# media_id, rating, comment
1, 5, Mind blowing
2, 4, Good, but long
```

Lines starting with `#` and blank lines are ignored. A bad line (rating 9,
unknown media) is reported by line number and does not stop the others.

## Notifications example

```bash
python media_review.py --user 1 --notification 1          # user 1 follows media 1
python media_review.py --user 2 --review 1 5 "Loved it"   # user 2 reviews it
python media_review.py --user 1 --list                    # alert is shown first
```
