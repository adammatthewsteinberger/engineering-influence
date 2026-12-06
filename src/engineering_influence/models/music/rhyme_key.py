# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The sounds a word offers a rhyme."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.rhyme_key_interface import RhymeKeyInterface


@dataclass(frozen=True, slots=True)
class RhymeKey(RhymeKeyInterface):
    """The consonants just before the last primary-stressed vowel (`onset`), that vowel, and every sound after it (`tail`).

    Phones are ARPAbet symbols with the stress digit removed, so ``rain`` is ``(R,) EY (N,)``."""

    onset: tuple[str, ...]
    vowel: str
    tail: tuple[str, ...]

    def __post_init__(self) -> None:
        """Refuse a vowel that is not an uppercase phone without a digit, or an onset or tail that is not phones."""
        if not isinstance(self.vowel, str) or not self.vowel.isalpha() or not self.vowel.isupper():
            raise ValueError("vowel is an uppercase phone without a stress digit")
        for name, phones in (("onset", self.onset), ("tail", self.tail)):
            if not isinstance(phones, tuple) or any(
                not isinstance(p, str) or not p.strip() for p in phones
            ):
                raise ValueError(f"{name} is a tuple of phones")
