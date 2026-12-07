# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for MasteringGate."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from engineering_influence.models.music.audio_facts import AudioFacts
    from engineering_influence.models.music.loudness_measurement import LoudnessMeasurement
    from engineering_influence.models.quality_issue import QualityIssue


class MasteringGateInterface(ABC):
    """Decides whether a mix may be mastered and whether a master may be released."""

    __slots__ = ()

    @abstractmethod
    def target_lufs(self) -> float:
        """The integrated loudness a master aims at."""

    @abstractmethod
    def true_peak_limit(self) -> float:
        """The highest true peak, in dBTP, a master may have."""

    @abstractmethod
    def mix(self, facts: AudioFacts) -> tuple[QualityIssue, ...]:
        """What is wrong with a mix before it is mastered; a blocking issue means it cannot be."""

    @abstractmethod
    def master(self, facts: AudioFacts, loudness: LoudnessMeasurement) -> tuple[QualityIssue, ...]:
        """What is wrong with a master; a blocking issue means it may not be released."""

    @abstractmethod
    def album(self, integrated: Sequence[float]) -> tuple[QualityIssue, ...]:
        """What is wrong with how the masters sit together, from each one's integrated loudness."""
