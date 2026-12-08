# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for LyricSheetParser."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.lyric_sheet import LyricSheet


class LyricSheetParserInterface(ABC):
    """Reads the lyrics a model wrote."""

    __slots__ = ()

    @abstractmethod
    def parse(self, text: str) -> LyricSheet:
        """The sheet in the text. Raise an ApplicationError coded LYRICS_UNPARSEABLE when there is none."""
