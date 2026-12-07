# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Finds the phones of each syllable of a sung word."""

import itertools

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.services.interfaces.word_phonemes_interface import WordPhonemesInterface


class WordPhonemes(WordPhonemesInterface):
    """Looks the word up in the dictionary and takes the first pronunciation with as many vowels as the score has
    syllables for it. The phones are cut at the vowels: a single consonant between two vowels starts the next
    syllable, a longer run gives its first consonant to the syllable before and the rest to the next, the consonants
    before the first vowel belong to the first syllable and those after the last to the last.

    A word the dictionary does not know, or knows only with a different number of syllables, is refused: a singer
    cannot be told to guess a pronunciation."""

    def __init__(self, pronunciations: PronunciationsInterface) -> None:
        """Use the pronunciation dictionary."""
        self._pronunciations = pronunciations

    def syllables(self, word: str, count: int) -> tuple[tuple[str, ...], ...]:
        """The ARPAbet phones of each of the ``count`` syllables, stress digits kept on the vowels."""
        variants = self._pronunciations.lookup(word)
        for phones in variants:
            if sum(p[-1].isdigit() for p in phones) == count:
                return self._cut(phones)
        known = sorted({sum(p[-1].isdigit() for p in phones) for phones in variants})
        raise ApplicationError(
            code="SCORE_UNWRITABLE",
            message=(
                f"the score cannot be written out: the word {word!r} is sung in {count} syllable(s) but "
                + (
                    f"the dictionary gives it {known}"
                    if known
                    else "the dictionary does not know it"
                )
            ),
            http_status=422,
        )

    @staticmethod
    def _cut(phones: tuple[str, ...]) -> tuple[tuple[str, ...], ...]:
        nuclei = [i for i, p in enumerate(phones) if p[-1].isdigit()]
        bounds = [0]
        for before, after in itertools.pairwise(nuclei):
            run = after - before - 1
            bounds.append(before + 1 + (1 if run >= 2 else 0))
        bounds.append(len(phones))
        return tuple(tuple(phones[a:b]) for a, b in itertools.pairwise(bounds))
