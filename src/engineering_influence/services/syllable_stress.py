# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Finds the syllable count and stress of a word."""

import re
from typing import ClassVar

from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.models.music.word_stress import WordStress
from engineering_influence.services.interfaces.syllable_stress_interface import (
    SyllableStressInterface,
)


class SyllableStress(SyllableStressInterface):
    """The first dictionary pronunciation gives the pattern. A one-syllable function word is unstressed, because a singer
    puts weight on ``rain`` and not on ``the`` (the Rock Corpus does the same). A word the dictionary lacks is
    estimated by counting vowel groups in its spelling, with a silent final ``e`` dropped and the first syllable
    stressed; the result says `estimated=True` so a check can warn instead of trust it."""

    FUNCTION_WORDS: ClassVar[frozenset[str]] = frozenset(
        [
            "a",
            "an",
            "the",
            "and",
            "but",
            "or",
            "nor",
            "so",
            "yet",
            "for",
            "of",
            "in",
            "on",
            "at",
            "to",
            "by",
            "up",
            "as",
            "is",
            "am",
            "are",
            "was",
            "were",
            "be",
            "been",
            "it",
            "its",
            "i",
            "me",
            "my",
            "we",
            "us",
            "our",
            "you",
            "your",
            "he",
            "him",
            "his",
            "she",
            "her",
            "they",
            "them",
            "their",
            "this",
            "that",
            "these",
            "those",
            "with",
            "from",
            "into",
            "onto",
            "than",
            "then",
            "if",
            "not",
            "no",
            "do",
            "does",
            "did",
            "can",
            "could",
            "will",
            "would",
            "shall",
            "should",
            "may",
            "might",
            "must",
        ]
    )
    VOWEL_GROUP: ClassVar[re.Pattern[str]] = re.compile("[aeiouy]+")
    SILENT_ED: ClassVar[re.Pattern[str]] = re.compile("([^aeioutd])ed$")
    SILENT_ES: ClassVar[re.Pattern[str]] = re.compile("([^aeiousxzcgh])es$")

    def __init__(self, pronunciations: PronunciationsInterface) -> None:
        """Look words up in the given pronunciations."""
        self._pronunciations = pronunciations

    def of(self, word: str) -> WordStress:
        """The stress pattern of the word. Raise ValueError when the token has no letters, since it is not a word."""
        text = (
            word.replace("\u2019", "'")
            .replace("\u2018", "'")
            .lower()
            .strip(' \t\n.,;:!?"“”()[]-—…')
        )
        if not re.search("[a-z]", text):
            raise ValueError("a word has letters")
        function_word = text in self.FUNCTION_WORDS
        patterns, estimated = self._patterns(text)
        if function_word:
            patterns = [(0,) if len(pattern) == 1 else pattern for pattern in patterns]
        distinct = tuple(dict.fromkeys(patterns))
        return WordStress(text, distinct[0], estimated, function_word, distinct[1:])

    def _patterns(self, text: str) -> tuple[list[tuple[int, ...]], bool]:
        known = self._pronunciations.lookup(text)
        if known:
            found = [
                tuple(int(phone[-1]) for phone in variant if phone[-1].isdigit())
                for variant in known
            ]
            return [pattern or (1,) for pattern in found], not found[0]
        parts = [part for part in text.split("-") if re.search("[a-z]", part)]
        if len(parts) > 1:
            pieces = [self.of(part) for part in parts]
            joined = tuple(stress for piece in pieces for stress in piece.stresses)
            return [joined], any(piece.estimated for piece in pieces)
        return [self._guess(text)], True

    def _guess(self, text: str) -> tuple[int, ...]:
        letters = re.sub("[^a-z]", "", text)
        trimmed = self.SILENT_ES.sub(r"\1", self.SILENT_ED.sub(r"\1", letters))
        if trimmed.endswith("e") and not trimmed.endswith(("le", "ee")):
            trimmed = trimmed[:-1]
        count = max(1, len(self.VOWEL_GROUP.findall(trimmed)))
        return (1,) + (0,) * (count - 1)
