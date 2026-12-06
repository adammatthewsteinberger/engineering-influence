# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The stress pattern of one word, and how it was found."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.word_stress_interface import WordStressInterface


@dataclass(frozen=True, slots=True)
class WordStress(WordStressInterface):
    """One stress per syllable (0 none, 1 primary, 2 secondary). `alternatives` holds the other pronunciations' patterns
    when they differ (``fire`` is two syllables or one), so a syllable-count check can accept any of them. `estimated` is True when the dictionary did not know the
    word and the pattern is a guess from its spelling; `function_word` is True for the small words a singer may
    leave unstressed."""

    word: str
    stresses: tuple[int, ...]
    estimated: bool = False
    function_word: bool = False
    alternatives: tuple[tuple[int, ...], ...] = ()

    def __post_init__(self) -> None:
        """Refuse a blank word, an empty pattern, a stress the dictionary never gives, or a flag that is not a bool."""
        if not isinstance(self.word, str) or not self.word.strip():
            raise ValueError("a word has text")
        if (
            not isinstance(self.stresses, tuple)
            or not self.stresses
            or any(
                isinstance(s, bool) or not isinstance(s, int) or s not in (0, 1, 2)
                for s in self.stresses
            )
        ):
            raise ValueError("stresses is a non-empty tuple of 0, 1 or 2")
        if not isinstance(self.alternatives, tuple) or any(
            self._bad(pattern) for pattern in self.alternatives
        ):
            raise ValueError("alternatives is a tuple of non-empty stress patterns")
        if self.estimated is not True and self.estimated is not False:
            raise ValueError("estimated is True or False")
        if self.function_word is not True and self.function_word is not False:
            raise ValueError("function_word is True or False")

    @staticmethod
    def _bad(pattern: object) -> bool:
        """True when the pattern is not a non-empty tuple of 0, 1 or 2."""
        return (
            not isinstance(pattern, tuple)
            or not pattern
            or any(
                isinstance(s, bool) or not isinstance(s, int) or s not in (0, 1, 2) for s in pattern
            )
        )
