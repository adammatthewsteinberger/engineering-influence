# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: whether what a stage wrote can be used by the stage that reads it."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.book_brief import BookBrief


class StageOutputCheckInterface(ABC):
    """Checks a stage's answer before it is stored, so a malformed one stops the run where it was written."""

    __slots__ = ()

    @abstractmethod
    def check(self, stage: str, text: str, target_words: int | None) -> None:
        """Return when the answer is usable; raise an ApplicationError saying what is wrong when it is not.

        ``target_words`` is the brief's length, so an outline can be checked for the number of chapters it
        should have; it is None when the brief gives no length.
        """

    def check_for(self, brief: BookBrief, stage: str, text: str) -> None:
        """Check the answer against the whole brief; by default only its length is read, as ``check`` does."""
        self.check(stage, text, brief.target_words)

    def repairable(self, stage: str) -> bool:
        """Whether a stage whose answer fails the check gets one more call, with the findings in its prompt."""
        return False

    def final_code(self, stage: str) -> str:
        """The error code raised when the repair call also fails the check."""
        return "STAGE_OUTPUT_INVALID"
