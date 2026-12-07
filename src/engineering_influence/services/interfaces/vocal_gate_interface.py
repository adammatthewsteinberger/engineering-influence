# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for VocalGate."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.score import Score
    from engineering_influence.models.music.vocal_measure import VocalMeasure
    from engineering_influence.models.music.vocal_verdict import VocalVerdict


class VocalGateInterface(ABC):
    """Decides whether a polished take may replace the guide."""

    __slots__ = ()

    @abstractmethod
    def lyric(self, score: Score) -> str:
        """The words of the song, lower case and without punctuation, for the engine to sing and the recogniser to be checked against."""

    @abstractmethod
    def judge(self, score: Score, guide: VocalMeasure, take: VocalMeasure) -> VocalVerdict:
        """Whether the take keeps the score's notes, the lyric's words and the guide's voice, and what failed if not."""
