# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for Voicebank."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.voice import Voice


class VoicebankInterface(ABC):
    """A singing voicebank as the registry records it."""

    __slots__ = ()

    @abstractmethod
    def voices(self) -> tuple[Voice, ...]:
        """One voice for each singing mode."""
