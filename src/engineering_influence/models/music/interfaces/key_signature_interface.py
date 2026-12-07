# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for KeySignature."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.key_signature import KeySignature


class KeySignatureInterface(ABC):
    """A key: a tonic and a mode."""

    __slots__ = ()

    @property
    @abstractmethod
    def sharps(self) -> int:
        """Position on the circle of fifths."""

    @abstractmethod
    def distance(self, other: KeySignature) -> int:
        """How many fifths apart two keys are."""
