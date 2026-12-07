# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for HarmonyParser."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.harmony import Harmony
    from engineering_influence.models.music.time_signature import TimeSignature


class HarmonyParserInterface(ABC):
    """Reads the chords a model wrote."""

    __slots__ = ()

    @abstractmethod
    def parse(self, text: str, time: TimeSignature) -> Harmony:
        """The harmony in the text. Raise an ApplicationError coded HARMONY_UNPARSEABLE when there is none."""
