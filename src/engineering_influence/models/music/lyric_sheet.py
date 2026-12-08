# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The lyrics of one song."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.lyric_sheet_interface import LyricSheetInterface
from engineering_influence.models.music.lyric_section import LyricSection


@dataclass(frozen=True, slots=True)
class LyricSheet(LyricSheetInterface):
    """A title and the sections in the order they are sung."""

    title: str
    sections: tuple[LyricSection, ...]

    def __post_init__(self) -> None:
        """Refuse a blank title or no sections."""
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("a lyric sheet has a title")
        if (
            not isinstance(self.sections, tuple)
            or not self.sections
            or any(not isinstance(s, LyricSection) for s in self.sections)
        ):
            raise ValueError("sections is a non-empty tuple of LyricSection")
