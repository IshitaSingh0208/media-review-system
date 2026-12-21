import argparse

from src.database import init_db, seed_data
from src import services

CURRENT_USER_ID = 1   # temporary; becomes real login in the bonus part (auth.py)


def build_parser():
    parser = argparse.ArgumentParser(description="Media Review System")
    parser.add_argument("--list", action="store_true", help="List all media")
    parser.add_argument("--review", nargs=3,
                        metavar=("MEDIA_ID", "RATING", "COMMENT"),
                        help="Review a media item")
    parser.add_argument("--search", metavar="TITLE", help="Search media by title")
    parser.add_argument("--top-rated", action="store_true", help="Show top rated media")
    return parser


def main():
    init_db()
    seed_data()
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.list:
            for media in services.list_media():
                print(media)

        elif args.review:
            media_id, rating, comment = args.review
            services.add_review(int(media_id), CURRENT_USER_ID, int(rating), comment)
            print("Review added successfully")

        elif args.search:
            results = services.search_media(args.search)
            if not results:
                print("No media found")
            for media in results:
                print(media)

        elif args.top_rated:
            for media, avg, total in services.top_rated():
                print(f"{media}  |  {avg} stars ({total} reviews)")

        else:
            parser.print_help()

    except ValueError as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()