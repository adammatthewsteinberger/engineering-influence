# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for LyricSheetJson."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.lyric_sheet import LyricSheet


class LyricSheetJsonInterface(ABC):
    """Writes a lyric sheet in the form the later stages read."""

    __slots__ = ()

    @abstractmethod
    def dumps(self, sheet: LyricSheet) -> str:
        """The sheet as JSON that the lyric sheet parser reads back to the same sheet."""
