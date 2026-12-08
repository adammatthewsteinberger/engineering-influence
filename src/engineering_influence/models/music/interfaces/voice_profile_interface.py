# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for VoiceProfile."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.pitch import Pitch


class VoiceProfileInterface(ABC):
    """What a singer can sing: a hard range and a safer one inside it."""

    __slots__ = ()

    @abstractmethod
    def contains_hard(self, pitch: Pitch) -> bool:
        """Whether the voice can reach the pitch at all."""

    @abstractmethod
    def contains_safe(self, pitch: Pitch) -> bool:
        """Whether the pitch is in the range a melody should stay in."""
