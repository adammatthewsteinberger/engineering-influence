# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""One castable voice: a singing mode of a voicebank."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.voice_interface import VoiceInterface


@dataclass(frozen=True, slots=True)
class Voice(VoiceInterface):
    """A bank counts each of its distinct singing modes as a voice, so ``lem_ds25`` has ``civet``, ``phascogale`` and ``quoll``."""

    bank_id: str
    mode: str

    def __post_init__(self) -> None:
        """Refuse a blank bank or mode."""
        if any(not isinstance(v, str) or not v.strip() for v in (self.bank_id, self.mode)):
            raise ValueError("a voice has a bank id and a mode")

    @property
    def id(self) -> str:
        """The voice as ``bank:mode``."""
        return f"{self.bank_id}:{self.mode}"
