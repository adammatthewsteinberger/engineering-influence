# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for LyricSyllabifier."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.lyric_sheet import LyricSheet


class LyricSyllabifierInterface(ABC):
    """Splits the words a lyricist left whole into the syllables the dictionary gives them."""

    __slots__ = ()

    @abstractmethod
    def split(self, sheet: LyricSheet) -> LyricSheet:
        """The sheet with every whole word of two or more syllables split; everything else as written."""

    @abstractmethod
    def spell(self, word: str, count: int) -> tuple[str, ...]:
        """The word's letters as `count` syllable texts, or the word whole when it has fewer letters than that."""
