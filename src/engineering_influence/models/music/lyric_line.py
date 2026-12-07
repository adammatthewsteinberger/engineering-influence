# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""One line of a lyric."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.lyric_line_interface import LyricLineInterface
from engineering_influence.models.music.lyric_word import LyricWord


@dataclass(frozen=True, slots=True)
class LyricLine(LyricLineInterface):
    """The words of one sung line, in order."""

    words: tuple[LyricWord, ...]

    def __post_init__(self) -> None:
        """Refuse an empty line or anything that is not a word."""
        if (
            not isinstance(self.words, tuple)
            or not self.words
            or any(not isinstance(w, LyricWord) for w in self.words)
        ):
            raise ValueError("words is a non-empty tuple of LyricWord")

    @property
    def text(self) -> str:
        """The line as plain text."""
        return " ".join(word.text for word in self.words)

    @property
    def syllable_count(self) -> int:
        """How many syllables the line is sung on."""
        return sum(word.syllable_count for word in self.words)

    @property
    def end_word(self) -> str:
        """The last word, which carries the rhyme."""
        return self.words[-1].text
