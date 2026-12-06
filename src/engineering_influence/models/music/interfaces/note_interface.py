# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for Note."""

from abc import ABC, abstractmethod


class NoteInterface(ABC):
    """One note of a melody, tied to the syllable it carries."""

    __slots__ = ()

    @property
    @abstractmethod
    def end_tick(self) -> int:
        """The tick where the note stops."""
