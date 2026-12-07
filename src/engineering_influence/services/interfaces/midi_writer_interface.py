# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for MidiWriter."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from engineering_influence.models.music.arrangement import Arrangement
    from engineering_influence.models.music.score import Score


class MidiWriterInterface(ABC):
    """Writes a score as a Standard MIDI File."""

    __slots__ = ()

    @abstractmethod
    def write(self, score: Score) -> bytes:
        """The bytes of a format 1 file holding the tempo map, the melody with its lyrics and the chord names."""

    @abstractmethod
    def write_band(
        self, score: Score, arrangement: Arrangement, parts: Sequence[str] | None = None
    ) -> bytes:
        """The bytes of a format 1 file of the conductor track and the arrangement's parts, or only the named `parts`."""
