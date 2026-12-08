# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for SongSections."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.harmony import Harmony
    from engineering_influence.models.music.lyric_sheet import LyricSheet
    from engineering_influence.models.music.note import Note
    from engineering_influence.models.music.pitch import Pitch
    from engineering_influence.models.music.sung_section import SungSection
    from engineering_influence.models.music.time_signature import TimeSignature
    from engineering_influence.models.music.voice_profile import VoiceProfile


class SongSectionsInterface(ABC):
    """Cuts a song into its sung sections and puts the notes written for each back into the song."""

    __slots__ = ()

    @abstractmethod
    def split(
        self, sheet: LyricSheet, harmony: Harmony, time: TimeSignature
    ) -> tuple[SungSection, ...]:
        """The sung sections in order, each paired with its words; raise ALBUM_SECTIONS_MISMATCH when they do not pair."""

    @abstractmethod
    def voiced(
        self, notes: tuple[Note, ...], voice: VoiceProfile, previous: Pitch | None
    ) -> tuple[Note, ...]:
        """The section's notes in the octave that fits the voice, nearest the note the section before ended on."""

    @abstractmethod
    def placed(self, notes: tuple[Note, ...], section: SungSection) -> tuple[Note, ...]:
        """Notes written from the section's beat 0 and syllable 0, moved to where the section sits in the song."""

    @abstractmethod
    def problems(self, notes: tuple[Note, ...], section: SungSection) -> tuple[str, ...]:
        """Why the notes cannot stand for the section: the syllables they sing, the bars they fill, the overlaps."""
