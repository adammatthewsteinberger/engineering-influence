# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for NoteSplitter."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.note_piece import NotePiece
    from engineering_influence.models.music.score import Score
    from engineering_influence.models.music.time_signature import TimeSignature


class NoteSplitterInterface(ABC):
    """Cuts notes and rests into pieces that fit a bar and are one written value."""

    __slots__ = ()

    @abstractmethod
    def split(
        self, start_tick: int, ticks: int, time: TimeSignature
    ) -> tuple[tuple[int, int], ...]:
        """The ``(start, length)`` of each piece of the stretch. Raise ApplicationError SCORE_UNWRITABLE when the
        stretch is off the 64th-note grid."""

    @abstractmethod
    def pieces(self, score: Score) -> tuple[NotePiece, ...]:
        """Every note and rest of the score as pieces, from tick 0 to the end of the last bar."""
