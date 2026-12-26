class Media:
    """Base class for everything that can be reviewed."""

    def __init__(self, media_id, title):
        self.id = media_id
        self.title = title

    def label(self):
        return "Media"

    def __str__(self):
        return f"[{self.id}] {self.label()}: {self.title}"


class Movie(Media):
    def label(self):
        return "Movie"


class WebShow(Media):
    def label(self):
        return "Web Show"


class Song(Media):
    def label(self):
        return "Song"
