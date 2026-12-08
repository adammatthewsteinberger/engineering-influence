# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for ScoreJson."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.score import Score


class ScoreJsonInterface(ABC):
    """Writes a score to the file every later stage reads, and reads it back."""

    __slots__ = ()

    @abstractmethod
    def dumps(self, score: Score) -> str:
        """The score as JSON, in ticks, so nothing is rounded."""

    @abstractmethod
    def loads(self, text: str) -> Score:
        """The score in the text. Raise an ApplicationError coded SCORE_INVALID when the text is not a score."""
