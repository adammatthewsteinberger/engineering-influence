# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""What a singer can sing: a hard range and a safer one inside it."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.voice_profile_interface import (
    VoiceProfileInterface,
)
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.voice_part import VoicePart


@dataclass(frozen=True, slots=True)
class VoiceProfile(VoiceProfileInterface):
    """The ``hard`` range is the most the voice can reach (a note outside it blocks a score); the ``safe`` range sits
    inside it and is where a melody should live (a note outside it is only a warning)."""

    part: VoicePart
    hard_low: Pitch
    hard_high: Pitch
    safe_low: Pitch
    safe_high: Pitch

    def __post_init__(self) -> None:
        """Refuse a range that is upside down or a safe range that leaves the hard one."""
        if self.hard_low.midi > self.hard_high.midi:
            raise ValueError("the hard range's low note is above its high note")
        if self.safe_low.midi > self.safe_high.midi:
            raise ValueError("the safe range's low note is above its high note")
        if self.safe_low.midi < self.hard_low.midi or self.safe_high.midi > self.hard_high.midi:
            raise ValueError("the safe range sits inside the hard range")

    def contains_hard(self, pitch: Pitch) -> bool:
        """Whether the voice can reach the pitch at all."""
        return self.hard_low.midi <= pitch.midi <= self.hard_high.midi

    def contains_safe(self, pitch: Pitch) -> bool:
        """Whether the pitch is in the range a melody should stay in."""
        return self.safe_low.midi <= pitch.midi <= self.safe_high.midi
