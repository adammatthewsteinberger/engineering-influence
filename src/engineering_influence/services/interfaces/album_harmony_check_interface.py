# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for AlbumHarmonyCheck."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.genre_profile import GenreProfile
    from engineering_influence.models.music.harmony import Harmony
    from engineering_influence.models.music.lyric_sheet import LyricSheet
    from engineering_influence.models.music.song_plan import SongPlan


class AlbumHarmonyCheckInterface(ABC):
    """Checks a song's chords against what the tracklist planned and what the words need."""

    __slots__ = ()

    @abstractmethod
    def problems(
        self, harmony: Harmony, sheet: LyricSheet, plan: SongPlan, profile: GenreProfile
    ) -> tuple[str, ...]:
        """What is wrong with the harmony, one sentence for each problem; empty when nothing blocks it."""
