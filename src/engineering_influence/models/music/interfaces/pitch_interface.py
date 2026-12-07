# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for Pitch."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.pitch import Pitch


class PitchInterface(ABC):
    """A pitch as a MIDI note number, with the names a score uses."""

    __slots__ = ()

    @classmethod
    @abstractmethod
    def parse(cls, text: str) -> Pitch:
        """Read a name such as ``C4``, ``F#3`` or ``Bb2``."""

    @property
    @abstractmethod
    def name(self) -> str:
        """The name with sharps, such as ``C#4``."""

    @abstractmethod
    def semitones_to(self, other: Pitch) -> int:
        """The signed distance to ``other``."""
