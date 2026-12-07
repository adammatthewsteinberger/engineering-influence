# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""One word of a lyric, split into the syllables it is sung on."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.lyric_word_interface import LyricWordInterface


@dataclass(frozen=True, slots=True)
class LyricWord(LyricWordInterface):
    """A word as its syllable texts, so ``water`` is ``("wa", "ter")``."""

    parts: tuple[str, ...]

    def __post_init__(self) -> None:
        """Refuse an empty word or a syllable that is blank or holds a space."""
        if (
            not isinstance(self.parts, tuple)
            or not self.parts
            or any(
                not isinstance(p, str) or not p.strip() or any(c.isspace() for c in p)
                for p in self.parts
            )
        ):
            raise ValueError("parts is a non-empty tuple of syllable texts without spaces")

    @property
    def text(self) -> str:
        """The word with its syllables joined."""
        return "".join(self.parts)

    @property
    def syllable_count(self) -> int:
        """How many syllables the word is sung on."""
        return len(self.parts)
