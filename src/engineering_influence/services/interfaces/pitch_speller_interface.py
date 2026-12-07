# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for PitchSpeller."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.key_signature import KeySignature
    from engineering_influence.models.music.pitch import Pitch


class PitchSpellerInterface(ABC):
    """Names a pitch the way its key would write it."""

    __slots__ = ()

    @abstractmethod
    def spell(self, pitch: Pitch, key: KeySignature) -> tuple[str, int, int]:
        """The letter, the alteration (-1, 0 or 1) and the octave of the pitch."""
