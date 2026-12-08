# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for ProsodyChecker."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.score import Score
    from engineering_influence.models.quality_issue import QualityIssue


class ProsodyCheckerInterface(ABC):
    """Checks how well the melody fits the stress of the words."""

    __slots__ = ()

    @abstractmethod
    def check(self, score: Score) -> tuple[QualityIssue, ...]:
        """The issues in the score. Blocking ones fail the song; the rest are warnings."""
