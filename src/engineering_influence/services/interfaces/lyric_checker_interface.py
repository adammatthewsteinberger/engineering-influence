# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for LyricChecker."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.lyric_sheet import LyricSheet
    from engineering_influence.models.quality_issue import QualityIssue


class LyricCheckerInterface(ABC):
    """Checks a lyric sheet with no model."""

    __slots__ = ()

    @abstractmethod
    def check(self, sheet: LyricSheet) -> tuple[QualityIssue, ...]:
        """The issues in the sheet. Blocking ones fail the song; the rest are warnings."""
