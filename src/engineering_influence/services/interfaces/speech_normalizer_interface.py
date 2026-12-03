# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for SpeechNormalizer."""

from __future__ import annotations

from abc import ABC, abstractmethod


class SpeechNormalizerInterface(ABC):
    """Rewrites written prose into the words a narrator should say: acronyms, ranges, units, references."""

    __slots__ = ()

    @abstractmethod
    def heading(self, text: str) -> str:
        """A heading as one spoken sentence: ``Chapter 3: Water`` is read ``Chapter 3. Water.``."""

    @abstractmethod
    def sentence(self, text: str) -> str:
        """Plain prose, with no markdown left in it, as the words to say."""
