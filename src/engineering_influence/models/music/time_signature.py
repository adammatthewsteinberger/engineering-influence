# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""A time signature such as 4/4 or 6/8."""

from dataclasses import dataclass
from typing import ClassVar

from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.interfaces.time_signature_interface import (
    TimeSignatureInterface,
)


@dataclass(frozen=True, slots=True)
class TimeSignature(TimeSignatureInterface):
    """Beats to the bar over the note value that counts as a beat."""

    DENOMINATORS: ClassVar[tuple[int, ...]] = (1, 2, 4, 8, 16, 32)

    numerator: int
    denominator: int

    def __post_init__(self) -> None:
        """Refuse a meter that cannot be written."""
        whole = all(
            isinstance(n, int) and not isinstance(n, bool)
            for n in (self.numerator, self.denominator)
        )
        if not whole or self.numerator < 1 or self.denominator not in self.DENOMINATORS:
            raise ValueError(
                "a meter has at least one beat over a denominator of 1, 2, 4, 8, 16 or 32"
            )

    @property
    def ticks_per_bar(self) -> int:
        """The length of a bar in ticks."""
        return self.numerator * 4 * Duration.PPQ // self.denominator
