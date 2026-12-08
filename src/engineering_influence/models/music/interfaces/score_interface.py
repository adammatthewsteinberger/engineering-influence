# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for Score."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.chord_symbol import ChordSymbol
    from engineering_influence.models.music.note import Note
    from engineering_influence.models.music.section_label import SectionLabel


class ScoreInterface(ABC):
    """A song written out: its melody, the lyric syllables it carries and the chords under it."""

    __slots__ = ()

    @property
    @abstractmethod
    def total_ticks(self) -> int:
        """The length of the song in ticks."""

    @property
    @abstractmethod
    def seconds(self) -> float:
        """The length of the song in seconds."""

    @property
    @abstractmethod
    def centre(self) -> float:
        """Where the melody sits: its pitches as MIDI numbers, each weighted by how long its note lasts."""

    @property
    @abstractmethod
    def low(self) -> bool:
        """True when the melody sits below middle C, so a lead sheet writes it an octave up."""

    @abstractmethod
    def chord_at(self, tick: int) -> ChordSymbol | None:
        """The chord sounding at ``tick``, or None where no chord is written."""

    @abstractmethod
    def section_spans(self) -> tuple[tuple[SectionLabel, int, int], ...]:
        """Each section's label with the tick it starts and the tick it ends."""

    @abstractmethod
    def groups(self) -> tuple[tuple[Note, ...], ...]:
        """The notes that sing each syllable, one group per syllable."""
