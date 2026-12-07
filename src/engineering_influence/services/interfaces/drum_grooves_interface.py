# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for DrumGrooves."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.time_signature import TimeSignature


class DrumGroovesInterface(ABC):
    """The drum patterns a genre names."""

    __slots__ = ()

    @abstractmethod
    def hits(self, groove: str, time: TimeSignature) -> tuple[tuple[int, int, int], ...]:
        """One bar of the groove as ``(tick in the bar, General MIDI drum note, velocity)``, in time order."""
