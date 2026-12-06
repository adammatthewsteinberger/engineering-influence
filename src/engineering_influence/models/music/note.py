# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""One note of a melody, tied to the syllable it carries."""

from dataclasses import dataclass

from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.interfaces.note_interface import NoteInterface
from engineering_influence.models.music.pitch import Pitch


@dataclass(frozen=True, slots=True)
class Note(NoteInterface):
    """A pitch that starts at ``start_tick`` and lasts ``duration``; a gap between notes is a rest.

    ``syllable_index`` is the position of the syllable in the song's lyric that this note sings, or None for a
    note that carries no new syllable (a held or tied note).
    """

    pitch: Pitch
    start_tick: int
    duration: Duration
    syllable_index: int | None = None

    def __post_init__(self) -> None:
        """Refuse a note that starts before the song or points at no syllable."""
        if not self._whole(self.start_tick) or self.start_tick < 0:
            raise ValueError("a note's start is a whole number of ticks from 0")
        if self.syllable_index is not None and (
            not self._whole(self.syllable_index) or self.syllable_index < 0
        ):
            raise ValueError("a syllable index is None or a whole number from 0")

    @staticmethod
    def _whole(value: object) -> bool:
        """Whether ``value`` is an int and not a bool."""
        return isinstance(value, int) and not isinstance(value, bool)

    @property
    def end_tick(self) -> int:
        """The tick where the note stops."""
        return self.start_tick + self.duration.ticks
