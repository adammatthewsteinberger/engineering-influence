# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""One written note or rest."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.note_piece_interface import NotePieceInterface
from engineering_influence.models.music.pitch import Pitch


@dataclass(frozen=True, slots=True)
class NotePiece(NotePieceInterface):
    """A note or rest cut to fit a bar and a single written value, so it can be engraved as one symbol.

    A note that crosses a barline or runs longer than one value is several pieces joined by ``tie_next``. The piece that
    starts a sung syllable carries ``syllable_index``; ``melisma`` marks it when more notes hold the syllable, and
    ``slur_start`` and ``slur_stop`` bracket those notes. A rest (``pitch`` None) carries none of these."""

    start_tick: int
    ticks: int
    pitch: Pitch | None
    syllable_index: int | None = None
    tie_next: bool = False
    slur_start: bool = False
    slur_stop: bool = False
    melisma: bool = False

    def __post_init__(self) -> None:
        """Refuse a piece that is not a real stretch of time, or a rest that carries a note's marks."""
        whole = (self.start_tick, self.ticks)
        flags = (self.tie_next, self.slur_start, self.slur_stop, self.melisma)
        if (
            any(not isinstance(v, int) or isinstance(v, bool) for v in whole)
            or self.start_tick < 0
            or self.ticks <= 0
            or not (self.pitch is None or isinstance(self.pitch, Pitch))
            or any(not isinstance(f, bool) for f in flags)
            or not (
                self.syllable_index is None
                or (
                    isinstance(self.syllable_index, int)
                    and not isinstance(self.syllable_index, bool)
                    and self.syllable_index >= 0
                )
            )
        ):
            raise ValueError(
                "a note piece has a start, a positive length, a pitch or None, and True or False marks"
            )
        if self.pitch is None and (self.syllable_index is not None or any(flags)):
            raise ValueError("a rest carries no syllable, tie or slur")

    @property
    def end_tick(self) -> int:
        """The tick where the piece ends."""
        return self.start_tick + self.ticks
