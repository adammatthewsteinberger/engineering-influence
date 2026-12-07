# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""What one song asks of its singer."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.voice_request_interface import (
    VoiceRequestInterface,
)
from engineering_influence.models.music.voice_part import VoicePart


@dataclass(frozen=True, slots=True)
class VoiceRequest(VoiceRequestInterface):
    """A preferred voice part and style, either of which may be left open. A request is a preference: no voice that
    fits it never makes a bank castable that is not."""

    part: VoicePart | None = None
    style: str | None = None

    def __post_init__(self) -> None:
        """Refuse a part that is not a voice part or a style that is blank."""
        if (self.part is not None and not isinstance(self.part, VoicePart)) or (
            self.style is not None and (not isinstance(self.style, str) or not self.style.strip())
        ):
            raise ValueError("a voice request has a VoicePart and a style, either may be None")
