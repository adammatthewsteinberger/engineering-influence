# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for ModelJson."""

from abc import ABC, abstractmethod
from typing import Any


class ModelJsonInterface(ABC):
    """Finds the JSON object in a model's answer."""

    __slots__ = ()

    @abstractmethod
    def load(self, text: str) -> dict[str, Any]:
        """The JSON object in the answer. Raise ValueError saying what is wrong when there is none."""
