# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for MusicXmlWriter."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.score import Score


class MusicXmlWriterInterface(ABC):
    """Writes a score as MusicXML 4.0."""

    __slots__ = ()

    @abstractmethod
    def write(self, score: Score) -> str:
        """The score-partwise document. Raise ApplicationError SCORE_UNWRITABLE for a length off the 64th-note grid."""
