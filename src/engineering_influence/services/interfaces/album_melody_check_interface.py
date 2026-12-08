# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for AlbumMelodyCheck."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.score import Score
    from engineering_influence.models.music.voice_profile import VoiceProfile


class AlbumMelodyCheckInterface(ABC):
    """Checks a song's melody against the cast voice and the rules of singing words."""

    __slots__ = ()

    @abstractmethod
    def problems(self, score: Score, voice: VoiceProfile) -> tuple[str, ...]:
        """What is wrong with the score, one sentence for each blocking problem; empty when nothing blocks it."""

    @abstractmethod
    def section_problems(self, score: Score, voice: VoiceProfile) -> tuple[str, ...]:
        """What blocks a score of one section of a song: every check but the form, which measures a whole song."""
