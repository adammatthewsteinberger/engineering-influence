# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for TracklistParser."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.tracklist import Tracklist


class TracklistParserInterface(ABC):
    """Turns a model's tracklist answer into a tracklist."""

    __slots__ = ()

    @abstractmethod
    def parse(self, text: str) -> Tracklist:
        """The tracklist in the answer. Raise ValueError naming what is wrong."""
