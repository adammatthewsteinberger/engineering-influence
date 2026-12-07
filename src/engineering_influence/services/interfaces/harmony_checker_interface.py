# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for HarmonyChecker."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.score import Score
    from engineering_influence.models.quality_issue import QualityIssue


class HarmonyCheckerInterface(ABC):
    """Checks that the melody and the chords agree."""

    __slots__ = ()

    @abstractmethod
    def check(self, score: Score) -> tuple[QualityIssue, ...]:
        """The issues in the score. All of them are warnings."""
