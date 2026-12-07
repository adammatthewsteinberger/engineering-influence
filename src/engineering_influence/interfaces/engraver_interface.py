# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: engraving a lead sheet into a PDF and an SVG."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.sheet_engraving import SheetEngraving


class EngraverInterface(ABC):
    """One lead sheet per call. An adapter runs LilyPond; the domain never does."""

    __slots__ = ()

    @abstractmethod
    def locate(self) -> str:
        """The path of the engraver, or an ApplicationError coded ENGRAVER_NOT_FOUND saying how to install it."""

    @abstractmethod
    def engrave(self, source: str) -> SheetEngraving:
        """The LilyPond source engraved. A source LilyPond rejects is returned with its status and log tail, not raised."""
