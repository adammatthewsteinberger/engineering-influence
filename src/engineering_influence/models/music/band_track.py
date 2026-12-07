# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""One instrument's part of an arrangement."""

import re
from dataclasses import dataclass
from typing import ClassVar

from engineering_influence.models.music.band_note import BandNote
from engineering_influence.models.music.interfaces.band_track_interface import BandTrackInterface


@dataclass(frozen=True, slots=True)
class BandTrack(BandTrackInterface):
    """A named part (``piano``, ``bass``, ``drums``) on a MIDI channel with a General MIDI program, and its notes."""

    PART: ClassVar[re.Pattern[str]] = re.compile("[a-z][a-z0-9_]*")

    part: str
    channel: int
    program: int
    notes: tuple[BandNote, ...]

    def __post_init__(self) -> None:
        """Refuse a part that cannot be written as a MIDI track."""
        whole = all(
            isinstance(n, int) and not isinstance(n, bool) for n in (self.channel, self.program)
        )
        named = isinstance(self.part, str) and self.PART.fullmatch(self.part) is not None
        played = (
            isinstance(self.notes, tuple)
            and bool(self.notes)
            and all(isinstance(n, BandNote) for n in self.notes)
        )
        if not (
            named and whole and 0 <= self.channel <= 15 and 0 <= self.program <= 127 and played
        ):
            raise ValueError(
                "a band track has a part name in lower case letters, digits and underscores, a channel from 0 to 15, "
                "a program from 0 to 127 and a non-empty tuple of notes"
            )
