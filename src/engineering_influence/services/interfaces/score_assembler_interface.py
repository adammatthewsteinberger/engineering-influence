# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for ScoreAssembler."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.harmony import Harmony
    from engineering_influence.models.music.key_signature import KeySignature
    from engineering_influence.models.music.lyric_sheet import LyricSheet
    from engineering_influence.models.music.note import Note
    from engineering_influence.models.music.score import Score
    from engineering_influence.models.music.syllable import Syllable
    from engineering_influence.models.music.tempo import Tempo
    from engineering_influence.models.music.time_signature import TimeSignature


class ScoreAssemblerInterface(ABC):
    """Joins lyrics, harmony and melody into a score."""

    __slots__ = ()

    @abstractmethod
    def assemble(
        self,
        lyrics: LyricSheet,
        harmony: Harmony,
        notes: tuple[Note, ...],
        key: KeySignature,
        time: TimeSignature,
        tempo: Tempo,
    ) -> Score:
        """The score. Raise an ApplicationError coded SCORE_LYRIC_MISMATCH when the notes do not sing the lyrics."""

    @abstractmethod
    def syllables(self, lyrics: LyricSheet) -> tuple[Syllable, ...]:
        """Every syllable of the lyrics in singing order, each with its stress."""
