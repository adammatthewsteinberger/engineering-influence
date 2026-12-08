# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""One sung syllable with the stress the dictionary gives it."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.syllable_interface import SyllableInterface


@dataclass(frozen=True, slots=True)
class Syllable(SyllableInterface):
    """A piece of a word: its text, its stress (0 none, 1 primary, 2 secondary) and whether its word is a function word.

    ``starts_word`` is False for the second and later syllables of a word, and ``ends_line`` is True for the last
    syllable of a lyric line, so a check can tell a rest inside a word from a rest between words or lines."""

    text: str
    stress: int
    function_word: bool = False
    starts_word: bool = True
    ends_line: bool = False

    def __post_init__(self) -> None:
        """Refuse a blank syllable, a stress the dictionary never gives, or a flag that is not a bool."""
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("a syllable has text")
        if (
            isinstance(self.stress, bool)
            or not isinstance(self.stress, int)
            or self.stress not in (0, 1, 2)
        ):
            raise ValueError("stress is the whole number 0, 1 or 2")
        for flag in (self.function_word, self.starts_word, self.ends_line):
            if flag is not True and flag is not False:
                raise ValueError("function_word, starts_word and ends_line are True or False")
