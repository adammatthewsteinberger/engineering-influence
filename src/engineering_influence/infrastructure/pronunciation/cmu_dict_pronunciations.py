# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Pronunciations from the vendored Carnegie Mellon Pronouncing Dictionary."""

import re
import unicodedata
from collections.abc import Callable
from importlib import resources
from typing import ClassVar

from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface


class CmuDictPronunciations(PronunciationsInterface):
    """Reads `cmudict.dict` once, on the first lookup. Lines are ``word PHONE PHONE``; a second pronunciation is written
    ``word(2)``; ``;;;`` lines and ``# comments`` are skipped. The data is vendored and the GPL `cmudict` package is never
    imported (ADR 0020).

    Spellings the dictionary leaves out are read from the word it has, because English says them by rule rather than
    by guess. An accented letter is the plain one (``Tomás`` is ``tomas``). A word ending in ``'s``, ``s``, ``es`` or
    ``ies`` is its stem with the sound of the ``s``: ``IH0 Z`` after a hissing sound (``kisses``), ``S`` after another
    voiceless one (``cats``), else ``Z`` (``rain's``, ``glints`` is ``glint`` and ``S``, ``skies`` is ``sky`` and ``Z``).
    A word ending in ``ed`` is its stem and ``IH0 D`` after ``T`` or ``D`` (``glided``), ``T`` after another voiceless
    sound (``kissed``), else ``D``; one ending in ``ing`` is its stem and ``IH0 NG``. The stem may have dropped an ``e``
    (``gliding``) or doubled its last letter (``stopped``). The dictionary's own entry always comes first (``it's``), and
    a stem must be in the dictionary itself, so a made-up word stays unknown. Run 13 stopped on ``glints``, a word every
    reader knows that the dictionary does not list."""

    EDGE: ClassVar[re.Pattern[str]] = re.compile("^[^\\w']+|[^\\w']+$")
    HISSING: ClassVar[frozenset[str]] = frozenset({"S", "Z", "SH", "ZH", "CH", "JH"})
    VOICELESS: ClassVar[frozenset[str]] = frozenset({"P", "T", "K", "F", "TH"})

    def __init__(self, read: Callable[[], str] | None = None) -> None:
        """Read the dictionary text with `read`, which defaults to the copy shipped in the wheel."""
        self._read = read or self._packaged_text
        self._words: dict[str, tuple[tuple[str, ...], ...]] | None = None

    def lookup(self, word: str) -> tuple[tuple[str, ...], ...]:
        """Every pronunciation of the word, or an empty tuple when the dictionary does not have it."""
        if self._words is None:
            self._words = self._parse(self._read())
        key = self.EDGE.sub("", word.replace("\u2019", "'").replace("\u2018", "'").lower())
        plain = "".join(
            c for c in unicodedata.normalize("NFKD", key) if not unicodedata.combining(c)
        )
        found = self._words.get(key) or self._words.get(plain, ())
        if found:
            return found
        if plain.endswith("'s") and len(plain) > 2:
            return tuple(
                (*phones, *self._s_after(phones[-1])) for phones in self.lookup(plain[:-2])
            )
        return self._inflected(self._words, plain)

    def _inflected(
        self, words: dict[str, tuple[tuple[str, ...], ...]], word: str
    ) -> tuple[tuple[str, ...], ...]:
        """The word read as a stem the dictionary has and a regular ending, or an empty tuple."""
        doubled = len(word) > 4 and word[-4] == word[-5]
        if word.endswith("ing"):
            stems = [word[:-3], word[:-3] + "e"] + ([word[:-4]] if doubled else [])
            return self._stem_and(words, stems, lambda last: ("IH0", "NG"))
        if word.endswith("ed"):
            twice = len(word) > 3 and word[-3] == word[-4]
            stems = [word[:-2], word[:-1]] + ([word[:-3]] if twice else [])
            return self._stem_and(words, stems, self._ed_after)
        if word.endswith("s"):
            # The two-letter cut is only for "es" (boxes): taken from any "s", "reddus" read as redd and s (run 16).
            plural = [word[:-3] + "y"] if word.endswith("ies") else []
            es = [word[:-2]] if word.endswith("es") else []
            return self._stem_and(words, [*plural, word[:-1], *es], self._s_after)
        return ()

    @staticmethod
    def _stem_and(
        words: dict[str, tuple[tuple[str, ...], ...]],
        stems: list[str],
        ending: Callable[[str], tuple[str, ...]],
    ) -> tuple[tuple[str, ...], ...]:
        for stem in stems:
            found = words.get(stem, ()) if len(stem) > 1 else ()
            if found:
                return tuple((*phones, *ending(phones[-1])) for phones in found)
        return ()

    def _ed_after(self, phone: str) -> tuple[str, ...]:
        if phone in {"T", "D"}:
            return ("IH0", "D")
        return ("T",) if phone in self.VOICELESS | self.HISSING - {"Z", "ZH", "JH"} else ("D",)

    def _s_after(self, phone: str) -> tuple[str, ...]:
        if phone in self.HISSING:
            return ("IH0", "Z")
        return ("S",) if phone in self.VOICELESS else ("Z",)

    @staticmethod
    def _packaged_text() -> str:
        """The dictionary file shipped inside the wheel (see assets/CMUDICT-SOURCE.txt for where it came from)."""
        return (
            resources.files("engineering_influence.infrastructure.pronunciation")
            .joinpath("assets/cmudict.dict")
            .read_text(encoding="utf-8")
        )

    @staticmethod
    def _parse(text: str) -> dict[str, tuple[tuple[str, ...], ...]]:
        found: dict[str, list[tuple[str, ...]]] = {}
        for line in text.splitlines():
            entry = line.split("#", 1)[0].strip()
            if not entry or entry.startswith(";;;"):
                continue
            head, *phones = entry.split()
            found.setdefault(head.split("(", 1)[0], []).append(tuple(phones))
        return {word: tuple(variants) for word, variants in found.items()}
