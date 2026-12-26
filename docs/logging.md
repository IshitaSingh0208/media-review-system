# Logging

All activity is written to `logs/media_review.log` (not printed to the
screen). The file rotates at about 1 MB and keeps 3 old copies.

Format: `time | level | thread | module | message`

| Level | Used for |
|---|---|
| DEBUG | Detail for developers (cache stored, observers notified) |
| INFO | Normal events (review added, user logged in, cache hit) |
| WARNING | Problems that were handled (bad rating, bad file line, failed login, Redis down) |
| ERROR | Unexpected failures, logged with the full traceback |

The thread name in each line shows which worker thread did the work during a
bulk review. Passwords are never logged.
