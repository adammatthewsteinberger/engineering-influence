# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Splits the words a lyricist left whole, or split wrongly, into the syllables the dictionary gives them."""

from dataclasses import replace
from typing import ClassVar

from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.services.interfaces.lyric_syllabifier_interface import (
    LyricSyllabifierInterface,
)
from engineering_influence.services.interfaces.syllable_stress_interface import (
    SyllableStressInterface,
)


class LyricSyllabifier(LyricSyllabifierInterface):
    """A word's syllable count decides how many notes the melody gives it. The lyricist writes words whole (prompt
    v4: in runs 15 to 19 the hyphenated 3% of words held 16 of the 20 unsayable ones, such as ``hi-den``), which
    would make ``ticking`` one note, and a model that hyphenates anyway may split a word wrongly (``ar-ri-ve``). The dictionary knows the count, so a word it knows whose split gives a count none of
    its pronunciations has is split again here, into the nearest count one of them has, the smaller on a tie: a whole
    ``every`` is sung on two. A word whose split the dictionary allows (``fire`` whole or ``fi-re``) and a word the
    dictionary does not know are left as written, for the lyrics check to judge.

    Only the count comes from the dictionary. Where the hyphens fall is a rule of spelling and shows only on the sheet
    music: a cut goes before a lone consonant (``wa-ter``), after the first of several (``num-bers``), and after
    ``ck`` or ``ng`` (``tick-ing``); ``th``, ``sh``, ``ch``, ``ph``, ``wh`` and ``qu`` stay with the vowel after them
    (``fa-ther``, ``e-qual``), the ``u`` of ``qu`` is not a vowel (``qui-et``), and a contraction's ``n't`` is a
    syllable of its own (``could-n't``).

    A hyphen also joins words (``Low-tide``), and read as a syllable break it makes one word the singer cannot say
    (``lowtide``); a model kept doing it after the prompt asked it not to. So a word the dictionary does not know
    becomes separate words when every hyphen-split part is plainly a word: a function word (``we-see``,
    ``sun-is-gone``), or three letters or more, in the dictionary, and not only an ending such as ``ing`` or ``ness``.
    A word one letter away from a word the dictionary knows is a
    misspelling, not two words, and is left whole: the dictionary also holds syllables and names, so ``Yellow-ning``
    (run 15), ``wind-dow`` and ``plan-net`` would otherwise be sung as ``yellow ning``, ``wind dow`` and ``plan net``.
    Anything left whole goes to the lyrics check."""

    VOWELS: ClassVar[frozenset[str]] = frozenset("aeiou")
    KEPT_LEFT: ClassVar[frozenset[str]] = frozenset({"ck", "ng"})
    KEPT_RIGHT: ClassVar[frozenset[str]] = frozenset({"th", "sh", "ch", "ph", "wh", "qu"})
    SHORTEST_PART: ClassVar[int] = 3
    ENDINGS: ClassVar[frozenset[str]] = frozenset(
        {
            "ing",
            "ings",
            "ed",
            "er",
            "ers",
            "est",
            "ness",
            "less",
            "ful",
            "ment",
            "ments",
            "ly",
            "ous",
            "ish",
        }
    )

    def __init__(self, stress: SyllableStressInterface) -> None:
        """Count syllables with `stress`."""
        self._stress = stress

    def split(self, sheet: LyricSheet) -> LyricSheet:
        """The sheet with every word the dictionary knows split into a count it gives; everything else as written."""
        sections = tuple(
            replace(section, lines=tuple(self._line(line) for line in section.lines))
            for section in sheet.sections
        )
        return replace(sheet, sections=sections)

    def spell(self, word: str, count: int) -> tuple[str, ...]:
        """The word's letters as `count` syllable texts, or the word whole when it has fewer letters than that."""
        if count <= 1 or len(word) < count:
            return (word,)
        if word.lower().endswith("n't") and len(word) - 3 >= count - 1:
            return (*self.spell(word[:-3], count - 1), word[-3:])  # couldn't is could-n't
        groups = self._groups(word, count)
        if groups is None:
            size, extra = divmod(len(word), count)
            cuts = [(i + 1) * size + min(i + 1, extra) for i in range(count - 1)]
        else:
            cuts = [self._cut(word, groups[i][1], groups[i + 1][0]) for i in range(count - 1)]
        edges = [0, *cuts, len(word)]
        return tuple(word[edges[i] : edges[i + 1]] for i in range(count))

    def _line(self, line: LyricLine) -> LyricLine:
        return replace(line, words=tuple(w for word in line.words for w in self._words(word)))

    def _words(self, word: LyricWord) -> tuple[LyricWord, ...]:
        if self._joined(word):
            return tuple(self._word(LyricWord((part,))) for part in word.parts)
        return (self._word(word),)

    def _joined(self, word: LyricWord) -> bool:
        """Whether the word is several words a hyphen joined, by the rules in the class docstring."""
        if word.syllable_count < 2 or self._known(word.text):
            return False
        text = word.text.lower()
        if any(self._known(text[:i] + text[i + 1 :]) for i in range(len(text))):
            return False
        return all(self._plainly_a_word(part) for part in word.parts)

    def _plainly_a_word(self, part: str) -> bool:
        stress = self._stress.of(part)
        if stress.function_word:
            return True
        return (
            len(part) >= self.SHORTEST_PART
            and part.lower() not in self.ENDINGS
            and not stress.estimated
        )

    def _known(self, text: str) -> bool:
        return not self._stress.of(text).estimated

    def _word(self, word: LyricWord) -> LyricWord:
        stress = self._stress.of(word.text)
        allowed = {len(pattern) for pattern in (stress.stresses, *stress.alternatives)}
        if stress.estimated or word.syllable_count in allowed:
            return word
        nearest = min(allowed, key=lambda count: (abs(count - word.syllable_count), count))
        return LyricWord(self.spell(word.text, nearest))

    def _groups(self, word: str, count: int) -> list[tuple[int, int]] | None:
        """The vowel groups of the word, as (start, end), made `count` long; None when it has no vowel to split."""
        lower = word.lower()
        vowel = [
            (c in self.VOWELS and lower[i - 1 : i + 1] != "qu") or (c == "y" and i > 0)
            for i, c in enumerate(lower)
        ]
        groups: list[tuple[int, int]] = []
        for i, sung in enumerate(vowel):
            if sung and groups and groups[-1][1] == i:
                groups[-1] = (groups[-1][0], i + 1)
            elif sung:
                groups.append((i, i + 1))
        if len(groups) > count and lower.endswith("e") and groups[-1] == (len(word) - 1, len(word)):
            groups.pop()  # a silent final e
        while len(groups) > count:
            groups[-2:] = [(groups[-2][0], groups[-1][1])]
        while len(groups) < count:
            widest = max(
                range(len(groups)), key=lambda i: groups[i][1] - groups[i][0], default=None
            )
            if widest is None or groups[widest][1] - groups[widest][0] < 2:
                return None
            start, end = groups[widest]
            groups[widest : widest + 1] = [(start, start + 1), (start + 1, end)]
        return groups

    def _cut(self, word: str, left: int, right: int) -> int:
        """Where the hyphen goes in the consonants between one vowel group, ending at `left`, and the next, at `right`."""
        cluster = word[left:right].lower()
        if len(cluster) <= 1:
            return left
        if cluster[:2] in self.KEPT_LEFT:
            return left + 2
        if cluster[-2:] in self.KEPT_RIGHT:
            return right - 2
        return left + 1
