# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Finds the rhyme scheme of a run of line endings."""

from engineering_influence.models.music.rhyme_key import RhymeKey
from engineering_influence.models.music.rhyme_type import RhymeType
from engineering_influence.services.interfaces.rhyme_classifier_interface import (
    RhymeClassifierInterface,
)
from engineering_influence.services.interfaces.rhyme_key_finder_interface import (
    RhymeKeyFinderInterface,
)
from engineering_influence.services.interfaces.rhyme_scheme_finder_interface import (
    RhymeSchemeFinderInterface,
)


class RhymeSchemeFinder(RhymeSchemeFinderInterface):
    """A word takes the letter of the first earlier word it rhymes with (perfect, family, or the same word again), or the
    next unused letter. A word the dictionary does not know is ``?`` and rhymes with nothing."""

    RHYMES = frozenset({RhymeType.PERFECT, RhymeType.FAMILY, RhymeType.IDENTICAL})

    def __init__(self, keys: RhymeKeyFinderInterface, classifier: RhymeClassifierInterface) -> None:
        """Use the key finder and the classifier."""
        self._keys = keys
        self._classifier = classifier

    def scheme(self, words: tuple[str, ...]) -> str:
        """One letter per word."""
        seen: list[tuple[str, tuple[RhymeKey, ...]]] = []
        letters: list[str] = []
        for word in words:
            keys = self._keys.find_all(word)
            if not keys:
                letters.append("?")
                continue
            letter = next(
                (
                    known
                    for known, other in seen
                    if self._classifier.best(other, keys) in self.RHYMES
                ),
                None,
            )
            if letter is None:
                letter = chr(65 + len(seen)) if len(seen) < 26 else chr(0x100 + len(seen))
                seen.append((letter, keys))
            letters.append(letter)
        return "".join(letters)
