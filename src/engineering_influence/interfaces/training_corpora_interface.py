# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: the singing corpora a voice may be trained from."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.training_corpus import TrainingCorpus


class TrainingCorporaInterface(ABC):
    """The corpora that ship with the package, with the terms they were found under."""

    __slots__ = ()

    @abstractmethod
    def corpora(self) -> tuple[TrainingCorpus, ...]:
        """Every corpus, sorted by id."""
