# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for MetricGrid."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Set as AbstractSet

    from engineering_influence.models.music.time_signature import TimeSignature


class MetricGridInterface(ABC):
    """Knows where the strong beats of a bar fall."""

    __slots__ = ()

    @abstractmethod
    def weight(self, time: TimeSignature, tick: int) -> int:
        """2 on a strong beat, 1 on a weak beat and 0 off the beat."""

    @abstractmethod
    def felt(self, time: TimeSignature, tick: int, struck: AbstractSet[int]) -> tuple[int, int]:
        """The tick a note is heard on and its weight, counting a note one subdivision early as on the beat."""
