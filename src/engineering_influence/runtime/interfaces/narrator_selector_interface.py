# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for NarratorSelector."""

from abc import ABC, abstractmethod
from pathlib import Path

from engineering_influence.interfaces.narrator_interface import NarratorInterface


class NarratorSelectorInterface(ABC):
    """Chooses the audiobook narrator from the environment, and says how to fix a setup that is not ready."""

    __slots__ = ()

    @abstractmethod
    def models(self) -> Path:
        """The folder the Kokoro model files are kept in."""

    @abstractmethod
    def narrator(self) -> NarratorInterface | None:
        """The narrator the environment asks for, or None when there is none to use."""

    @abstractmethod
    def reason(self) -> str:
        """Why there is no narrator, with the exact fix; empty when there is one or narration is switched off."""

    @abstractmethod
    def status(self) -> str:
        """One line for the person starting a run: the narrator and the packaging, or why the audio will be skipped."""

    @abstractmethod
    def encoder_problem(self) -> str | None:
        """Why the audio cannot be encoded to MP3 and M4B, or None when ffmpeg is there."""
