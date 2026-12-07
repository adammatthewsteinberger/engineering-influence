# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The outcome of rendering a MIDI file to sound: whether the synthesizer finished, the WAV it made and the log's tail."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.rendered_audio_interface import (
    RenderedAudioInterface,
)


@dataclass(frozen=True, slots=True)
class RenderedAudio(RenderedAudioInterface):
    """``status`` is the synthesizer's exit status (0 when it finished). ``wav`` is the whole file and ``seconds`` its
    length. Both are empty when it did not finish; ``log`` is the tail of what it said."""

    status: int
    wav: bytes
    seconds: float
    log: str

    def __post_init__(self) -> None:
        """A finished render has sound and a length."""
        if self.status == 0 and (not self.wav or not self.seconds > 0):
            raise ValueError("a finished render has sound and a length")
