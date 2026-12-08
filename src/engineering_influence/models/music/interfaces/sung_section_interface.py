# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for SungSection."""

from abc import ABC


class SungSectionInterface(ABC):
    """One sung section of a song: its words, the bars under them, and where both sit in the whole song."""

    __slots__ = ()
