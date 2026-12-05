# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for AudiobookPart."""

from abc import ABC


class AudiobookPartInterface(ABC):
    """One narrated piece of an audiobook: a chapter or a set of credits, with the audio it is stored as."""

    __slots__ = ()
