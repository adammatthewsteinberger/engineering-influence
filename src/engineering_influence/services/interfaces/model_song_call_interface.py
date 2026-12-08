# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for ModelSongCall."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.book_run import BookRun
    from engineering_influence.services.interfaces.spend_guard_interface import SpendGuardInterface


class ModelSongCallInterface(ABC):
    """One model call for one song of an album: a prompt filled in, sent through the tool loop, the answer returned."""

    __slots__ = ()

    @abstractmethod
    def ask(
        self,
        run: BookRun,
        guard: SpendGuardInterface,
        number: int,
        values: dict[str, str],
        try_number: int,
        findings: str = "",
        part: str = "",
    ) -> str:
        """The model's answer, or an ApplicationError coded STAGE_ANSWER_UNUSABLE when it is incomplete or empty. A
        `part` (``section3.1``) names which piece of the song a prompt asks for, after the try in its version."""
