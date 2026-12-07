# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: asking the tools an album was made with which versions they are."""

from __future__ import annotations

from abc import ABC, abstractmethod


class AlbumToolVersionsInterface(ABC):
    """The versions of the programs the audio and the sheet music were made with, for the release manifest."""

    __slots__ = ()

    @abstractmethod
    def versions(self) -> dict[str, str]:
        """The first line each tool prints for its version, by tool name; ``unknown`` for a tool that is not there or does not say."""
