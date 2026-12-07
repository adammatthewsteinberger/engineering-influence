# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""What a person asks of an album, beyond the idea."""

import re
from dataclasses import dataclass
from typing import ClassVar

from engineering_influence.models.music.interfaces.album_spec_interface import AlbumSpecInterface


@dataclass(frozen=True, slots=True)
class AlbumSpec(AlbumSpecInterface):
    """A genre (the name of a genre profile), how many songs, and optionally a preferred voice, a length and a content
    flag.

    ``voice`` is one lowercase token: a part such as ``tenor``, a style such as ``warm``, or a voice id such as
    ``lem_ds25:civet``; casting reads it. ``minutes`` is the length of the whole album and must fit the songs, since a
    song runs 1:30 to 6:00 whatever its genre. ``explicit`` says the lyrics may be explicit, which rules out voicebanks
    whose terms do not allow it."""

    MIN_SONGS: ClassVar[int] = 1
    MAX_SONGS: ClassVar[int] = 20
    DEFAULT_SONGS: ClassVar[int] = 10
    NAME: ClassVar[re.Pattern[str]] = re.compile("[a-z][a-z0-9_]*")
    VOICE: ClassVar[re.Pattern[str]] = re.compile("[a-z][a-z0-9_]*(:[a-z0-9_]+)?")

    genre: str
    songs: int = DEFAULT_SONGS
    voice: str | None = None
    minutes: int | None = None
    explicit: bool = False

    def __post_init__(self) -> None:
        """Refuse settings an album cannot be made from."""
        if not isinstance(self.genre, str) or self.NAME.fullmatch(self.genre) is None:
            raise ValueError(
                "an album's genre is the name of a genre profile: lowercase letters, digits and underscores"
            )
        if (
            not isinstance(self.songs, int)
            or isinstance(self.songs, bool)
            or not self.MIN_SONGS <= self.songs <= self.MAX_SONGS
        ):
            raise ValueError(f"an album has {self.MIN_SONGS} to {self.MAX_SONGS} songs")
        if self.voice is not None and (
            not isinstance(self.voice, str) or self.VOICE.fullmatch(self.voice) is None
        ):
            raise ValueError(
                "an album's voice is a part, a style or a voice id such as bank:mode, in lowercase"
            )
        if self.minutes is not None:
            if not isinstance(self.minutes, int) or isinstance(self.minutes, bool):
                raise ValueError("an album's minutes is a whole number")
            if not 3 * self.songs <= 2 * self.minutes <= 12 * self.songs:
                raise ValueError(
                    f"{self.songs} songs run from {self.songs * 3 / 2:g} to {self.songs * 6} minutes (1:30 to 6:00 each), "
                    f"not {self.minutes}"
                )
        if type(self.explicit) is not bool:
            raise ValueError("an album's explicit flag is True or False")
