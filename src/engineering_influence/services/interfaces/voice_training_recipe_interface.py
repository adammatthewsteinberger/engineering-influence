# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for VoiceTrainingRecipe."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.training_corpus import TrainingCorpus


class VoiceTrainingRecipeInterface(ABC):
    """Writes the steps for training a voice from a corpus."""

    __slots__ = ()

    @abstractmethod
    def recipe(
        self, corpus: TrainingCorpus, bank_id: str, part: str, by: str, today: str
    ) -> tuple[str, ...]:
        """The recipe, one printable line each. Raise ValueError for a bank id or part that cannot be used."""
