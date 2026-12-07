# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for Duration."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.tempo import Tempo


class DurationInterface(ABC):
    """A length of time in a score, counted in ticks."""

    __slots__ = ()

    @property
    @abstractmethod
    def beats(self) -> float:
        """The length in quarter notes."""

    @abstractmethod
    def seconds(self, tempo: Tempo) -> float:
        """The length in seconds at ``tempo``."""
