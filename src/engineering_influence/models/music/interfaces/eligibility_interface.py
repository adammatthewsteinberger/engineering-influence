# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for Eligibility."""

from abc import ABC, abstractmethod


class EligibilityInterface(ABC):
    """Whether a voicebank may sing an album."""

    __slots__ = ()

    @property
    @abstractmethod
    def eligible(self) -> bool:
        """True when nothing blocks the bank and nothing is unverified."""
