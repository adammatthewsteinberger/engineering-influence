# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: looking through a WAV for clipping, silence and bad samples."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.audio_facts import AudioFacts


class AudioInspectorInterface(ABC):
    """Reads every sample of a WAV."""

    __slots__ = ()

    @abstractmethod
    def inspect(self, wav: bytes) -> AudioFacts:
        """What the file holds, or an ApplicationError coded STAGE_OUTPUT_INVALID when it is not a WAV this can read."""
