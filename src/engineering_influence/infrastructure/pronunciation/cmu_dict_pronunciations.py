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

    Two spellings the dictionary leaves out are read from the word it has, because English says them by rule rather
    than by guess: an accented letter is the plain one (``Tomás`` is ``tomas``), and a word ending in ``'s`` is the word
    with the sound of its ``s``: ``IH0 Z`` after a hissing sound (``kiss's``), ``S`` after another voiceless one
    (``cat's``), else ``Z`` (``rain's``). The dictionary's own entry comes first (``it's``)."""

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
        if found or not plain.endswith("'s") or len(plain) < 3:
            return found
        return tuple((*phones, *self._s_after(phones[-1])) for phones in self.lookup(plain[:-2]))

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
