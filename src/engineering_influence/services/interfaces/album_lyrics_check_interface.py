# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for AlbumLyricsCheck."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.genre_profile import GenreProfile
    from engineering_influence.models.music.lyric_sheet import LyricSheet
    from engineering_influence.models.music.song_plan import SongPlan


class AlbumLyricsCheckInterface(ABC):
    """Holds one song's words to the tracklist and to the lyric checker's blocking rules."""

    __slots__ = ()

    @abstractmethod
    def problems(self, sheet: LyricSheet, plan: SongPlan, profile: GenreProfile) -> tuple[str, ...]:
        """What stops the words from being kept; empty when they may be."""
