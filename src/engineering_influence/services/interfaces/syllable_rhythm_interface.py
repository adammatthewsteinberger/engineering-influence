# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The port for setting the rhythm of a sung section from the stress of its syllables."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.syllable import Syllable
    from engineering_influence.models.music.time_signature import TimeSignature


class SyllableRhythmInterface(ABC):
    """Says where each syllable of a section starts and how long it lasts."""

    __slots__ = ()

    @abstractmethod
    def set(
        self, syllables: tuple[Syllable, ...], time: TimeSignature, ticks: int
    ) -> tuple[tuple[int, int], ...]:
        """One ``(start, length)`` in ticks for each syllable, in order, counted from the start of the section."""
