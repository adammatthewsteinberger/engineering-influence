# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for FormChecker."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.score import Score
    from engineering_influence.models.quality_issue import QualityIssue


class FormCheckerInterface(ABC):
    """Checks the length and pacing of a song."""

    __slots__ = ()

    @abstractmethod
    def check(self, score: Score) -> tuple[QualityIssue, ...]:
        """The issues in the score. A song under 1:30 or over 6:00 blocks."""
