# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""A chord as a lead sheet writes it."""

import re
from dataclasses import dataclass
from typing import ClassVar

from engineering_influence.models.music.interfaces.chord_symbol_interface import (
    ChordSymbolInterface,
)


@dataclass(frozen=True, slots=True)
class ChordSymbol(ChordSymbolInterface):
    """A root, a quality and an optional bass note, such as ``Am7/G``."""

    NOTE: ClassVar[str] = "[A-G][#b]?"
    QUALITIES: ClassVar[frozenset[str]] = frozenset(
        {
            "",
            "m",
            "7",
            "maj7",
            "m7",
            "dim",
            "dim7",
            "aug",
            "sus2",
            "sus4",
            "6",
            "m6",
            "9",
            "m9",
            "maj9",
            "add9",
            "m7b5",
            "5",
        }
    )
    TEXT: ClassVar[re.Pattern[str]] = re.compile(rf"({NOTE})([^/]*)(?:/({NOTE}))?")

    root: str
    quality: str = ""
    bass: str | None = None

    def __post_init__(self) -> None:
        """Refuse a root, quality or bass a lead sheet does not use."""
        notes_ok = re.fullmatch(self.NOTE, self.root or "") and (
            self.bass is None or re.fullmatch(self.NOTE, self.bass) is not None
        )
        if not notes_ok or self.quality not in self.QUALITIES:
            raise ValueError(
                f"not a chord: root {self.root!r}, quality {self.quality!r}, bass {self.bass!r}"
            )

    @classmethod
    def parse(cls, text: str) -> "ChordSymbol":
        """Read a symbol such as ``G/B`` or ``F#m7b5``."""
        found = cls.TEXT.fullmatch(text) if isinstance(text, str) else None
        if found is None:
            raise ValueError(
                f"not a chord: {text!r}; write a root, a quality and an optional /bass, as in Am7/G"
            )
        root, quality, bass = found.groups()
        return cls(root, quality, bass)

    @property
    def text(self) -> str:
        """The symbol as written, such as ``Am7/G``."""
        return f"{self.root}{self.quality}" + (f"/{self.bass}" if self.bass else "")
