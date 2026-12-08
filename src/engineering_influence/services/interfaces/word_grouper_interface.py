# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for WordGrouper."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.score import Score


class WordGrouperInterface(ABC):
    """Says which syllables make up each word."""

    __slots__ = ()

    @abstractmethod
    def words(self, score: Score) -> tuple[tuple[int, ...], ...]:
        """The syllable numbers of each word, in order."""
