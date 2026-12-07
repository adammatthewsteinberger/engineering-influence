# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for RangeChecker."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.score import Score
    from engineering_influence.models.music.voice_profile import VoiceProfile
    from engineering_influence.models.quality_issue import QualityIssue


class RangeCheckerInterface(ABC):
    """Checks a melody against the voice that will sing it."""

    __slots__ = ()

    @abstractmethod
    def check(self, score: Score, voice: VoiceProfile) -> tuple[QualityIssue, ...]:
        """The issues in the score for this voice. A note beyond the hard range blocks."""
