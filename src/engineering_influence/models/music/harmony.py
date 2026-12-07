# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The form and chords of a song, before any melody is set to them."""

from dataclasses import dataclass

from engineering_influence.models.music.chord_span import ChordSpan
from engineering_influence.models.music.form_section import FormSection
from engineering_influence.models.music.interfaces.harmony_interface import HarmonyInterface


@dataclass(frozen=True, slots=True)
class Harmony(HarmonyInterface):
    """The sections in the order they are played and the chords under them, in time order with no overlap."""

    form: tuple[FormSection, ...]
    chords: tuple[ChordSpan, ...]

    def __post_init__(self) -> None:
        """Refuse an empty form, no chords, or chords that overlap or run out of order."""
        if (
            not isinstance(self.form, tuple)
            or not self.form
            or any(not isinstance(s, FormSection) for s in self.form)
        ):
            raise ValueError("form is a non-empty tuple of FormSection")
        if (
            not isinstance(self.chords, tuple)
            or not self.chords
            or any(not isinstance(c, ChordSpan) for c in self.chords)
        ):
            raise ValueError("chords is a non-empty tuple of ChordSpan")
        for before, after in zip(self.chords, self.chords[1:], strict=False):
            if after.start_tick < before.end_tick:
                raise ValueError("chords are in time order and do not overlap")
