# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for SectionLabelReader."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.section_label import SectionLabel


class SectionLabelReaderInterface(ABC):
    """Turns the label a model wrote into a section."""

    __slots__ = ()

    @abstractmethod
    def read(self, text: str) -> SectionLabel:
        """The section the label names. Raise ValueError when it names none."""
