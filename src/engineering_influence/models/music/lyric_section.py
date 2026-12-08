# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""One section of a lyric: a verse, a chorus and so on."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.lyric_section_interface import (
    LyricSectionInterface,
)
from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.section_label import SectionLabel


@dataclass(frozen=True, slots=True)
class LyricSection(LyricSectionInterface):
    """A labelled run of lines."""

    label: SectionLabel
    lines: tuple[LyricLine, ...]

    def __post_init__(self) -> None:
        """Refuse a label that is not a section label, or no lines."""
        if (
            not isinstance(self.label, SectionLabel)
            or not isinstance(self.lines, tuple)
            or not self.lines
            or any(not isinstance(line, LyricLine) for line in self.lines)
        ):
            raise ValueError("a section has a SectionLabel and a non-empty tuple of LyricLine")
