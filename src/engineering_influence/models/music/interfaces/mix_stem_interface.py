# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for MixStem."""

from __future__ import annotations

from abc import ABC


class MixStemInterface(ABC):
    """One part of a song, as a WAV, and how loud it sits in the mix."""

    __slots__ = ()
