# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for JsonObjectReader."""

from abc import ABC, abstractmethod
from typing import Any


class JsonObjectReaderInterface(ABC):
    """Pulls the JSON object out of a reply."""

    __slots__ = ()

    @abstractmethod
    def read(self, text: str) -> dict[str, Any]:
        """The JSON object in the text. Raise ValueError when there is none."""
