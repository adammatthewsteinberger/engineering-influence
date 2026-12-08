# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Checks a lyric sheet against the dictionary and the craft of songwriting, with no model."""

import re
import string
from collections import Counter
from typing import ClassVar

from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.quality_issue import QualityIssue
from engineering_influence.services.interfaces.lyric_checker_interface import LyricCheckerInterface
from engineering_influence.services.interfaces.rhyme_scheme_finder_interface import (
    RhymeSchemeFinderInterface,
)
from engineering_influence.services.interfaces.syllable_stress_interface import (
    SyllableStressInterface,
)


class LyricChecker(LyricCheckerInterface):
    """Three checks block: the title must sit in the first or last line of a chorus (if the song has one), every word
    must be in the dictionary, because the singer takes a word's sounds from it and cannot say one it lacks, and a word
    must be split into a syllable count the dictionary allows. The rest warn: uneven lines, an odd line count, four or
    more lines that never rhyme, stock rhymes, and words a model overuses.

    A model never judges rhyme or meter here; the dictionary and rules do. The tell list and the stock rhymes are short
    on purpose and move to a data file with the genre profiles."""

    STAGE: ClassVar[str] = "lyrics"
    PAIRED: ClassVar[frozenset[SectionLabel]] = frozenset(
        {SectionLabel.VERSE, SectionLabel.CHORUS, SectionLabel.PRE_CHORUS}
    )
    MAX_SPREAD: ClassVar[int] = 3
    LETTERS: ClassVar[str] = string.ascii_lowercase
    MOST_NAMED: ClassVar[int] = 3
    TELLS: ClassVar[frozenset[str]] = frozenset(
        [
            "tapestry",
            "tapestries",
            "symphony",
            "kaleidoscope",
            "labyrinth",
            "ethereal",
            "shimmering",
            "whispers",
            "echoes",
            "embers",
            "neon",
        ]
    )
    STOCK: ClassVar[frozenset[frozenset[str]]] = frozenset(
        frozenset(pair.split("/"))
        for pair in [
            "love/above",
            "fire/desire",
            "heart/apart",
            "heart/part",
            "eyes/skies",
            "night/light",
            "me/see",
            "you/true",
            "pain/rain",
            "tears/years",
            "away/stay",
            "home/alone",
            "soul/whole",
            "free/me",
            "dreams/seems",
            "mind/find",
            "time/rhyme",
        ]
    )

    def __init__(self, stress: SyllableStressInterface, scheme: RhymeSchemeFinderInterface) -> None:
        """Use the syllable counter and the rhyme-scheme finder."""
        self._stress = stress
        self._scheme = scheme

    def check(self, sheet: LyricSheet) -> tuple[QualityIssue, ...]:
        """The issues in the sheet, blocking ones first within each check."""
        found = self._title(sheet) + self._words(sheet)
        counts: Counter[SectionLabel] = Counter()
        stock: set[frozenset[str]] = set()
        for section in sheet.sections:
            counts[section.label] += 1
            where = f"{section.label.value} {counts[section.label]}"
            found += self._section(
                where,
                section.label,
                [line.syllable_count for line in section.lines],
                [line.end_word for line in section.lines],
                stock,
            )
        return tuple(found)

    def _title(self, sheet: LyricSheet) -> list[QualityIssue]:
        choruses = [s for s in sheet.sections if s.label is SectionLabel.CHORUS]
        target = self._squash(re.sub("\\(.*?\\)", " ", sheet.title))
        if not choruses or not target:
            return []
        for chorus in choruses:
            if any(self._contains(line, target) for line in (chorus.lines[0], chorus.lines[-1])):
                return []
        return [
            self._issue(
                "LYRICS_TITLE_MISSING",
                f"the title {sheet.title!r} is not in the first or last line of a chorus",
                True,
            )
        ]

    def _contains(self, line: LyricLine, target: str) -> bool:
        """True when some run of whole words in the line spells the title, ignoring punctuation, digits and case."""
        pieces = [self._squash(word.text) for word in line.words]
        for start in range(len(pieces)):
            spelled = ""
            for piece in pieces[start:]:
                spelled += piece
                if spelled == target:
                    return True
                if len(spelled) >= len(target):
                    break
        return False

    def _words(self, sheet: LyricSheet) -> list[QualityIssue]:
        found: list[QualityIssue] = []
        reported: set[tuple[str, str]] = set()
        for section in sheet.sections:
            for line in section.lines:
                for word in line.words:
                    for kind, blocking, detail in self._problems(word):
                        key = (kind, word.text.lower())
                        if key not in reported:
                            reported.add(key)
                            found.append(self._issue(kind, detail, blocking))
        return found

    def _problems(self, word: LyricWord) -> list[tuple[str, bool, str]]:
        stress = self._stress.of(word.text)
        allowed = {len(stress.stresses), *(len(a) for a in stress.alternatives)}
        problems: list[tuple[str, bool, str]] = []
        if stress.estimated:
            # Blocks: the singer reads each word's sounds from the dictionary, and a model joins words with hyphens.
            problems.append(
                (
                    "LYRICS_UNKNOWN_WORD",
                    True,
                    f"the singer cannot say {'-'.join(word.parts)!r}: it is not a word in the dictionary. If it "
                    + "is two or more words, write them with a space between each, never a hyphen, because a "
                    + "hyphen only splits one word into its syllables; otherwise use a word the dictionary has, "
                    + "and spell out numbers, letters and short forms"
                    + self._near(word.text),
                )
            )
        elif word.syllable_count not in allowed:
            problems.append(
                (
                    "LYRICS_SYLLABLE_COUNT",
                    True,
                    f"{'-'.join(word.parts)!r} is split into {word.syllable_count} syllables; the dictionary gives {sorted(allowed)}",
                )
            )
        if word.text.lower() in self.TELLS:
            problems.append(
                (
                    "LYRICS_AI_TELL",
                    False,
                    f"{word.text.lower()!r} is a word models overuse in lyrics",
                )
            )
        return problems

    def _near(self, text: str) -> str:
        """A hint naming up to `MOST_NAMED` dictionary words one letter shorter or longer than `text`, or nothing when
        there are none. Run 15 wrote ``Yellow-ning`` for the title ``Yellowing`` three times, and run 17 wrote
        ``Per-chor-ate`` for ``perchlorate`` three times, because nothing said which word it had missed."""
        plain = text.lower()
        shorter = (plain[:i] + plain[i + 1 :] for i in range(len(plain)))
        longer = (plain[:i] + c + plain[i:] for i in range(len(plain) + 1) for c in self.LETTERS)
        near = list(
            dict.fromkeys(
                w for w in (*shorter, *longer) if len(w) > 1 and not self._stress.of(w).estimated
            )
        )[: self.MOST_NAMED]
        return f"; the dictionary has {' and '.join(repr(w) for w in near)}" if near else ""

    def _section(
        self,
        where: str,
        label: SectionLabel,
        counts: list[int],
        ends: list[str],
        stock: set[frozenset[str]],
    ) -> list[QualityIssue]:
        found: list[QualityIssue] = []
        if max(counts) - min(counts) > self.MAX_SPREAD:
            found.append(
                self._issue(
                    "LYRICS_UNEVEN_LINES",
                    f"{where}: lines run from {min(counts)} to {max(counts)} syllables",
                    False,
                )
            )
        if label in self.PAIRED and len(ends) % 2:
            found.append(
                self._issue(
                    "LYRICS_ODD_LINE_COUNT",
                    f"{where}: {len(ends)} lines leave one without a partner",
                    False,
                )
            )
        scheme = self._scheme.scheme(tuple(ends))
        if len(ends) >= 4 and "?" not in scheme and len(set(scheme)) == len(scheme):
            found.append(
                self._issue(
                    "LYRICS_NO_RHYME", f"{where}: no two of its {len(ends)} lines rhyme", False
                )
            )
        spoken = {end.lower() for end in ends}
        for pair in sorted(self.STOCK, key=sorted):
            if pair <= spoken and pair not in stock:
                stock.add(pair)
                found.append(
                    self._issue(
                        "LYRICS_CLICHE_RHYME",
                        f"{where}: {'/'.join(sorted(pair))} is a stock rhyme",
                        False,
                    )
                )
        return found

    def _issue(self, code: str, detail: str, blocking: bool) -> QualityIssue:
        return QualityIssue(self.STAGE, code, detail, blocking)

    @staticmethod
    def _squash(text: str) -> str:
        """Only the letters, lower case, so ``Don\u2019t`` and ``don't`` and ``Heart-Shaped`` and ``heartshaped`` agree."""
        return "".join(char for char in text.lower() if char.isalpha())
