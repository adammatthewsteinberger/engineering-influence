# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Whether a voicebank may sing an album, and what stands in the way."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.eligibility_interface import (
    EligibilityInterface,
)


@dataclass(frozen=True, slots=True)
class Eligibility(EligibilityInterface):
    """``blocked`` holds reasons nothing a person can record will lift (the terms forbid it); ``unverified`` holds what a
    person can fix by attesting."""

    blocked: tuple[str, ...] = ()
    unverified: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Refuse reasons that are not text."""
        if any(not isinstance(r, str) for r in (*self.blocked, *self.unverified)):
            raise ValueError("reasons are text")

    @property
    def eligible(self) -> bool:
        """True when nothing blocks the bank and nothing is unverified."""
        return not self.blocked and not self.unverified
