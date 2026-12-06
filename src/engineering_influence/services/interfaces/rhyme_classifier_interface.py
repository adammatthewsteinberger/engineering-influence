# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for RhymeClassifier."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.rhyme_key import RhymeKey
    from engineering_influence.models.music.rhyme_type import RhymeType


class RhymeClassifierInterface(ABC):
    """Says how two rhyme keys relate."""

    __slots__ = ()

    @abstractmethod
    def classify(self, first: RhymeKey, second: RhymeKey) -> RhymeType:
        """What the two keys share, from identical down to none."""

    @abstractmethod
    def best(self, firsts: tuple[RhymeKey, ...], seconds: tuple[RhymeKey, ...]) -> RhymeType:
        """The strongest relation over every pairing of the two words' pronunciations; none when either has no key."""
