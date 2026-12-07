# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for SongChart."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.harmony import Harmony
    from engineering_influence.models.music.lyric_sheet import LyricSheet
    from engineering_influence.models.music.time_signature import TimeSignature


class SongChartInterface(ABC):
    """Writes a song's words and chords as the plain text a prompt shows a model."""

    __slots__ = ()

    @abstractmethod
    def lyrics(self, sheet: LyricSheet) -> str:
        """The words with every syllable numbered from 0 through the whole song and each stressed syllable in upper case."""

    @abstractmethod
    def outline(self, sheet: LyricSheet) -> str:
        """One line for each section: its label, its lines and its syllables."""

    @abstractmethod
    def harmony(self, harmony: Harmony, time: TimeSignature) -> str:
        """The chords bar by bar, with each section's bars and the length of the song."""
