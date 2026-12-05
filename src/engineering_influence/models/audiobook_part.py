# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""One narrated piece of an audiobook, in reading order."""

from dataclasses import dataclass

from engineering_influence.models.interfaces.audiobook_part_interface import (
    AudiobookPartInterface,
)


@dataclass(frozen=True, slots=True)
class AudiobookPart(AudiobookPartInterface):
    """``title`` is what a player shows, ``artifact`` is the WAV the run stored, and ``chapter`` is false for credits,
    which are never merged into a neighbour."""

    title: str
    artifact: str
    chapter: bool = True

    def __post_init__(self) -> None:
        """Validate the part's title and artifact name when it is built."""
        if not self.title.strip() or not self.artifact.strip():
            raise ValueError("an audiobook part has a title and the name of its audio")
