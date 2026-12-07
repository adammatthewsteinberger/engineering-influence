# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""One note a band part plays: when it starts, how long it lasts, its pitch and how hard it is struck."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.band_note_interface import BandNoteInterface


@dataclass(frozen=True, slots=True)
class BandNote(BandNoteInterface):
    """A MIDI note of the accompaniment. Unlike a melody note it carries no syllable, and notes of one part may overlap
    (a chord is several notes that start together)."""

    start_tick: int
    duration_ticks: int
    pitch: int
    velocity: int

    def __post_init__(self) -> None:
        """Refuse a note outside what MIDI can hold."""
        whole = all(
            isinstance(n, int) and not isinstance(n, bool)
            for n in (self.start_tick, self.duration_ticks, self.pitch, self.velocity)
        )
        if not (
            whole
            and self.start_tick >= 0
            and self.duration_ticks >= 1
            and 0 <= self.pitch <= 127
            and 1 <= self.velocity <= 127
        ):
            raise ValueError(
                "a band note starts at a whole tick from 0, lasts at least one tick, and has a pitch from 0 to 127 "
                "and a velocity from 1 to 127"
            )

    @property
    def end_tick(self) -> int:
        """The tick where the note stops."""
        return self.start_tick + self.duration_ticks
