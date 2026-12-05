# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for PronunciationFile."""

from abc import ABC, abstractmethod


class PronunciationFileInterface(ABC):
    """The author's respellings, read from a file kept outside any book."""

    __slots__ = ()

    @abstractmethod
    def load(self) -> dict[str, str]:
        """The respellings, or an error that names the file and what is wrong with it."""
