# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for VoicebankParser."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Mapping

    from engineering_influence.models.music.voicebank import Voicebank


class VoicebankParserInterface(ABC):
    """Turns a TOML table into a voicebank."""

    __slots__ = ()

    @abstractmethod
    def parse(self, data: Mapping[str, Any]) -> Voicebank:
        """The voicebank in the table. Raise ValueError when it is not a usable entry."""
