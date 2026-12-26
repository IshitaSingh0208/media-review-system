# Design Patterns

## Factory pattern

`MediaFactory.create("movie", 1, "Inception")` returns a `Movie` object. The
database stores the type as text, and the factory turns it into the right
class in one place. Adding a new type means adding one class and one entry in
the factory dictionary.

## Observer pattern

- **Subject:** `ReviewSubject`, the reviews of one media item
- **Observers:** one `UserObserver` per user who marked the media as favorite

When a review is added, `notify()` tells every observer. Each observer saves a
notification, which is shown the next time that user runs the CLI. The code
that adds a review does not need to know who is listening.
