# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for AudioFacts."""

from __future__ import annotations

from abc import ABC


class AudioFactsInterface(ABC):
    """What a look through a WAV file found: its length, its loudest sample, clipping, silence and bad samples."""

    __slots__ = ()
