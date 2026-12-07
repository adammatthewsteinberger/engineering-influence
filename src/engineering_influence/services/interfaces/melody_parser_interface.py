# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for MelodyParser."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.note import Note


class MelodyParserInterface(ABC):
    """Reads the melody a model wrote."""

    __slots__ = ()

    @abstractmethod
    def parse(self, text: str) -> tuple[Note, ...]:
        """The notes in the text. Raise an ApplicationError coded MELODY_UNPARSEABLE when there are none."""
