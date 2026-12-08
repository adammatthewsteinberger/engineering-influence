# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for ChordSymbol."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.chord_symbol import ChordSymbol


class ChordSymbolInterface(ABC):
    """A chord as a lead sheet writes it."""

    __slots__ = ()

    @classmethod
    @abstractmethod
    def parse(cls, text: str) -> ChordSymbol:
        """Read a symbol such as ``G/B`` or ``F#m7b5``."""

    @property
    @abstractmethod
    def text(self) -> str:
        """The symbol as written."""
