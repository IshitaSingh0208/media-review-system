from src.models import Movie, WebShow, Song


class MediaFactory:
    """Factory pattern: build the right Media object from a type string."""

    _types = {"movie": Movie, "webshow": WebShow, "song": Song}

    @staticmethod
    def create(media_type, media_id, title):
        cls = MediaFactory._types.get(media_type)
        if cls is None:
            raise ValueError(f"Unknown media type: {media_type}")
        return cls(media_id, title)
