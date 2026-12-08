# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for HarmonyJson."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.harmony import Harmony
    from engineering_influence.models.music.time_signature import TimeSignature


class HarmonyJsonInterface(ABC):
    """Writes a harmony in the form the later stages read."""

    __slots__ = ()

    @abstractmethod
    def dumps(self, harmony: Harmony, time: TimeSignature) -> str:
        """The harmony as JSON that the harmony parser reads back to the same harmony."""
