# Media Review System

A command-line application where users review **movies, web shows and songs**,
rate them, search, and get recommendations.

## Technologies

| Technology | Used for |
|---|---|
| Python | Core application |
| SQLite | Storing users, media and reviews |
| Redis | Caching the top-rated list |
| Multithreading | Saving many reviews at the same time |
| Factory pattern | Creating Movie / WebShow / Song objects |
| Observer pattern | Alerts when a favorite media gets a new review |
| Git | Version control with feature branches |
| pytest | Unit tests |
| MkDocs | This documentation |

## Features

- Register users and review media (rating 1 to 5)
- Bulk review from a file using several threads
- Search by title, top-rated list, personal recommendations
- Notifications for favorite media, shown whenever the CLI runs
- Logging of everything the app does
- Bonus: register / login / logout with sessions

See [Getting Started](getting-started.md) to run it.
