# Database

SQLite file: `data/media_review.db`

| Table | Columns | Purpose |
|---|---|---|
| users | id, name, password_hash, salt | People who review (password only for registered users) |
| media | id, title, type | type is `movie`, `webshow` or `song` |
| reviews | id, media_id, user_id, rating, comment | rating must be 1 to 5 |
| favorites | id, user_id, media_id | Media a user wants alerts for |
| notifications | id, user_id, media_id, message, is_read, created_at | Alerts for favorites |

Foreign keys link reviews, favorites and notifications to users and media.
`CHECK` constraints make the database reject a bad rating or media type.
All queries use `?` placeholders to prevent SQL injection.
