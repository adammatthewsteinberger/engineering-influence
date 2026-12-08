# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""One sung section of a song, cut out so a model can set it to a tune on its own."""

from dataclasses import dataclass

from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.interfaces.sung_section_interface import (
    SungSectionInterface,
)
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.section_label import SectionLabel


@dataclass(frozen=True, slots=True)
class SungSection(SungSectionInterface):
    """The section's words as a one-section sheet, numbered from syllable 0, and its bars as a one-section harmony
    that starts at beat 0. ``start_tick`` and ``first_syllable`` say where the section sits in the whole song, so
    notes written for it can be moved back; ``ticks`` is how long it lasts. ``number`` counts the sung sections
    from 1."""

    number: int
    lyrics: LyricSheet
    harmony: Harmony
    start_tick: int
    first_syllable: int
    ticks: int

    def __post_init__(self) -> None:
        """Refuse anything that is not one section of words over one section of bars, placed inside a song."""
        counts = (self.number, self.start_tick, self.first_syllable, self.ticks)
        whole = all(isinstance(n, int) and not isinstance(n, bool) for n in counts)
        if (
            not whole
            or self.number < 1
            or self.start_tick < 0
            or self.first_syllable < 0
            or self.ticks < 1
            or not isinstance(self.lyrics, LyricSheet)
            or len(self.lyrics.sections) != 1
            or not isinstance(self.harmony, Harmony)
            or len(self.harmony.form) != 1
        ):
            raise ValueError(
                "a sung section is one section of words over one section of bars, numbered from 1, "
                "starting at a tick and a syllable of the song that are not negative, and lasting at least a tick"
            )

    @property
    def label(self) -> SectionLabel:
        """What kind of section it is."""
        return self.lyrics.sections[0].label

    @property
    def syllables(self) -> int:
        """How many syllables it sings."""
        return sum(line.syllable_count for line in self.lyrics.sections[0].lines)
