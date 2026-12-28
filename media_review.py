import argparse
import time

from src import auth, observer, services
from src.database import init_db, seed_data
from src.logger import get_logger

log = get_logger("cli")

DEFAULT_USER_ID = 1   # used when nobody is logged in and --user is not given


def build_parser():
    p = argparse.ArgumentParser(description="Media Review System")
    p.add_argument("--user", type=int, help="Act as this user id (overrides login)")

    p.add_argument("--list", action="store_true", help="View all media")
    p.add_argument("--review", nargs="+", metavar="VALUE",
                   help="Add a review: MEDIA_ID RATING [COMMENT]  (comment is optional)")
    p.add_argument("--bulk-review", metavar="FILE_NAME",
                   help="Add many reviews from a file (media_id, rating, comment)")
    p.add_argument("--search", metavar="TITLE", help="Search by title")
    p.add_argument("--top-rated", action="store_true", help="Get top-rated media")
    p.add_argument("--recommend", type=int, metavar="USER_ID", help="Get recommendations")
    p.add_argument("--notification", type=int, metavar="MEDIA_ID",
                   help="Follow a media item and see its notifications")

    p.add_argument("--add-user", metavar="NAME", help="Add a user")
    p.add_argument("--list-users", action="store_true", help="List users")

    p.add_argument("--register", nargs=2, metavar=("NAME", "PASSWORD"),
                   help="Create an account with a password")
    p.add_argument("--login", nargs=2, metavar=("NAME", "PASSWORD"), help="Log in")
    p.add_argument("--logout", action="store_true", help="Log out")
    return p


def acting_user_id(args):
    """Who is running this command? --user, else the logged-in user, else default."""
    if args.user is not None:
        return args.user
    return auth.current_user_id() or DEFAULT_USER_ID


def show_alerts(user_id):
    """Observer pattern output: shown every time the CLI is invoked."""
    notes = observer.get_unread(user_id)
    if notes:
        print(f"[NOTIFICATIONS] {len(notes)} new notification(s):")
        for created, message in notes:
            print(f"  - {message} ({created})")
        print()


def main():
    init_db()
    seed_data()
    parser = build_parser()
    args = parser.parse_args()

    user_id = acting_user_id(args)
    # never log the arguments themselves: --login/--register contain passwords
    command = next((k for k, v in vars(args).items()
                    if k != "user" and v not in (None, False)), "help")
    log.info("Command: %s (user_id=%s)", command, user_id)

    try:
        if command not in ("register", "login", "logout"):
            show_alerts(user_id)

        if args.list:
            for media in services.list_media():
                print(media)

        elif args.review:
            if len(args.review) < 2:
                parser.error("--review needs MEDIA_ID and RATING (COMMENT is optional)")
            media_id, rating, *comment_parts = args.review
            comment = " ".join(comment_parts) or None      # no comment -> stored as empty
            services.add_review(int(media_id), user_id, int(rating), comment)
            print("Review added successfully")

        elif args.bulk_review:
            start = time.time()
            summary = services.bulk_review(args.bulk_review, user_id=user_id)
            took = time.time() - start
            print(f"Bulk review finished: {summary['success']}/{summary['total']} "
                  f"added in {took:.2f}s")
            for line_no, reason in summary["errors"]:
                print(f"  line {line_no}: {reason}")

        elif args.search:
            results = services.search_media(args.search)
            if not results:
                print("No media found")
            for media in results:
                print(media)

        elif args.top_rated:
            results, source = services.top_rated()
            if not results:
                print("No reviews yet")
            for media, avg, total in results:
                print(f"{media}  |  {avg} stars ({total} reviews)")
            print(f"(source: {source})")

        elif args.recommend is not None:
            results = services.recommend(args.recommend)
            if not results:
                print("Nothing to recommend yet")
            for media, avg, total in results:
                print(f"{media}  |  {avg} stars ({total} reviews)")

        elif args.notification is not None:
            if observer.add_favorite(user_id, args.notification):
                print(f"Media {args.notification} added to your favorites. "
                      "You will be alerted about new reviews.")
            history = observer.get_media_notifications(user_id, args.notification)
            if history:
                print("Notifications for this media:")
                for created, message in history:
                    print(f"  - {message} ({created})")
            else:
                print("No notifications for this media yet")

        elif args.add_user:
            new_id = services.add_user(args.add_user)
            print(f"User added with id {new_id}")

        elif args.list_users:
            for uid, name, total in services.list_users():
                print(f"[{uid}] {name}  ({total} reviews)")

        elif args.register:
            name, password = args.register
            new_id = auth.register(name, password)
            print(f"Registered '{name}' with id {new_id}. Now run --login.")

        elif args.login:
            name, password = args.login
            uid, uname = auth.login(name, password)
            print(f"Logged in as {uname} (id {uid})")

        elif args.logout:
            print("Logged out" if auth.logout() else "You are not logged in")

        else:
            parser.print_help()

    except (ValueError, OSError) as e:
        print(f"Error: {e}")
    except Exception:
        log.exception("Unexpected error while running '%s'", command)
        print("Something went wrong. Details are in logs/media_review.log")


if __name__ == "__main__":
    main()