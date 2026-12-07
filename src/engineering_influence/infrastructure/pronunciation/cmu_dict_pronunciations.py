# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Pronunciations from the vendored Carnegie Mellon Pronouncing Dictionary."""

import re
from collections.abc import Callable
from importlib import resources
from typing import ClassVar

from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface


class CmuDictPronunciations(PronunciationsInterface):
    """Reads `cmudict.dict` once, on the first lookup. Lines are ``word PHONE PHONE``; a second pronunciation is written
    ``word(2)``; ``;;;`` lines and ``# comments`` are skipped. The data is vendored and the GPL `cmudict` package is never
    imported (ADR 0020)."""

    EDGE: ClassVar[re.Pattern[str]] = re.compile("^[^\\w']+|[^\\w']+$")

    def __init__(self, read: Callable[[], str] | None = None) -> None:
        """Read the dictionary text with `read`, which defaults to the copy shipped in the wheel."""
        self._read = read or self._packaged_text
        self._words: dict[str, tuple[tuple[str, ...], ...]] | None = None

    def lookup(self, word: str) -> tuple[tuple[str, ...], ...]:
        """Every pronunciation of the word, or an empty tuple when the dictionary does not have it."""
        if self._words is None:
            self._words = self._parse(self._read())
        key = self.EDGE.sub("", word.replace("\u2019", "'").replace("\u2018", "'").lower())
        return self._words.get(key, ())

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
