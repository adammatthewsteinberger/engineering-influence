# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for DiffSingerScript."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.score import Score


class DiffSingerScriptInterface(ABC):
    """Writes a score as a DiffSinger script."""

    __slots__ = ()

    @abstractmethod
    def write(self, score: Score) -> str:
        """The script as JSON text. Raise ApplicationError SCORE_UNWRITABLE for an unknown word or a phone the bank's
        map lacks."""
