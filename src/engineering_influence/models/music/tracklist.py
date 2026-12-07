# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The songs of an album, in order."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.tracklist_interface import TracklistInterface
from engineering_influence.models.music.song_plan import SongPlan


@dataclass(frozen=True, slots=True)
class Tracklist(TracklistInterface):
    """At least one song, numbered 1, 2, 3 and so on in order."""

    songs: tuple[SongPlan, ...]

    def __post_init__(self) -> None:
        """Refuse an empty tracklist or one whose numbers are not 1, 2, 3 in order."""
        if not isinstance(self.songs, tuple) or not self.songs:
            raise ValueError("a tracklist has at least one song")
        if [song.number for song in self.songs] != list(range(1, len(self.songs) + 1)):
            raise ValueError("a tracklist numbers its songs 1, 2, 3 in order")
