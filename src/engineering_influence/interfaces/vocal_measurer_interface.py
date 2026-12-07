# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: measuring a recording of a song."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.vocal_measure import VocalMeasure


class VocalMeasurerInterface(ABC):
    """Tracks the pitch, transcribes the words and fingerprints the voice of a WAV. An adapter runs the analysis tools."""

    __slots__ = ()

    @abstractmethod
    def locate(self) -> str:
        """The path of the analysis program, or an ApplicationError coded VOCAL_TOOL_NOT_FOUND saying what to set."""

    @abstractmethod
    def measure(self, wav: bytes) -> VocalMeasure:
        """What the WAV measures, or an ApplicationError coded STAGE_OUTPUT_INVALID quoting the tool's log when it cannot be measured."""
