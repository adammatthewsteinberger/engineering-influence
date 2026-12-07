# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for LoudnessMeasurement."""

from __future__ import annotations

from abc import ABC


class LoudnessMeasurementInterface(ABC):
    """The loudness of a recording as an ITU-R BS.1770 meter reads it."""

    __slots__ = ()
