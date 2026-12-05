# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Written prose as spoken words: what a text-to-speech voice would otherwise spell, skip or get wrong."""

import re
from collections.abc import Mapping
from typing import ClassVar

from engineering_influence.services.interfaces.speech_normalizer_interface import (
    SpeechNormalizerInterface,
)


class SpeechNormalizer(SpeechNormalizerInterface):
    """Rules proven on whole books, kept free of any one author's names.

    * Callout tags go and a heading ``Chapter 3: Water`` becomes ``Chapter 3. Water.``, so the voice stops after the number.
    * Acronyms are spelled letter by letter (``CEO`` is ``C E O``); a few are said as words. Other short capital
      runs are left as written, and a longer shouted word (``CHAIRMAN``) is lowercased so it is read, not spelled.
    * Digit ranges are read ``to`` (``10-20`` is ``10 to 20``), ``%`` is ``percent``, ``=`` is ``equals``, and a
      slash between words is a pause, not a joined word.
    * Scripture references are read as a person reads them: ``1 John 2:2`` is ``First John 2, verse 2``.
    * Common abbreviations and units are spoken out.
    * The author's own respellings (``pronunciations``) win over everything else, so a name the voice gets wrong is
      fixed once, in one file, for every book.
    """

    SPELLED: ClassVar[tuple[str, ...]] = (
        "AI",
        "CEO",
        "CFO",
        "CTO",
        "COO",
        "CIO",
        "CPU",
        "GPU",
        "API",
        "URL",
        "USB",
        "HTML",
        "CSS",
        "SQL",
        "PDF",
        "FAQ",
        "DNA",
        "RNA",
        "MRI",
        "ICU",
        "TV",
        "UV",
        "CT",
        "PS",
        "PR",
        "HR",
        "DM",
        "VIP",
        "VPN",
        "SSO",
        "SEO",
        "CRM",
        "KPI",
        "ROI",
        "B2B",
        "B2C",
        "LLC",
        "UK",
        "US",
        "USA",
        "EU",
        "UN",
        "UAE",
        "FBI",
        "CIA",
        "IRS",
        "FDA",
        "CDC",
        "NIH",
        "NASB",
        "ESV",
        "NIV",
        "KJV",
        "ADHD",
        "ASD",
        "OCD",
        "PTSD",
        "DSM",
        "CBT",
        "GDPR",
        "EVA",
    )
    WORDS: ClassVar[Mapping[str, str]] = {
        "NT": "New Testament",
        "OT": "Old Testament",
        "NASA": "NASA",
        "COVID": "Covid",
        "OSINT": "oh sint",
        "NIST": "nist",
    }
    ABBREVIATIONS: ClassVar[tuple[tuple[re.Pattern[str], str], ...]] = (
        (re.compile(r"\bet al\."), "and colleagues"),
        (re.compile(r"\bvs\."), "versus"),
        (re.compile(r"\be\.g\.,?"), "for example,"),
        (re.compile(r"\bi\.e\.,?"), "that is,"),
        (re.compile(r"\bcf\."), "compare"),
        (re.compile(r"\bDr\."), "Doctor"),
        (re.compile(r"\bMr\."), "Mister"),
        (re.compile(r"\bMrs\."), "Missus"),
        (re.compile(r"\bSt\."), "Saint"),
        (re.compile(r"\bNo\.\s*(?=\d)"), "number "),
        (re.compile(r"\bch\.\s*(?=\d)", re.IGNORECASE), "chapter "),
        (re.compile(r"\bpp?\.\s*(?=\d)"), "page "),
    )
    UNITS: ClassVar[tuple[tuple[re.Pattern[str], str], ...]] = (
        (re.compile(r"\bkcal\b", re.IGNORECASE), "kilocalories"),
        (re.compile(r"\bkg\b", re.IGNORECASE), "kilograms"),
        (re.compile(r"\bkm\b"), "kilometers"),
        (re.compile(r"\bppm\b"), "parts per million"),
        (re.compile(r"\bbpm\b"), "beats per minute"),
        (re.compile(r"(?<=\d)\s?°C\b"), " degrees Celsius"),
        (re.compile(r"(?<=\d)\s?°F\b"), " degrees Fahrenheit"),
        (re.compile(r"(?<=\d)\s?mg\b"), " milligrams"),
        (re.compile(r"(?<=\d)\s?m[lL]\b"), " milliliters"),
        (re.compile(r"(?<=\d)\s?oz\b"), " ounces"),
        (re.compile(r"(?<=\d)\s?[mM]\b(?![\w'.])"), " meters"),
        (re.compile(r"(?<=\d)½"), " and a half"),
        (re.compile(r"(?<=\d)¼"), " and a quarter"),
        (re.compile(r"½"), "one half"),
        (re.compile(r"¼"), "one quarter"),
        (re.compile(r"≈"), "about "),
        (re.compile(r"−(?=\d)"), "minus "),
        (re.compile(r"\s×\s"), " times "),
        (re.compile(r"(?<=\d) x (?=\d)"), " by "),
        (re.compile(r"\s→\s"), " to "),
        (re.compile(r"\bwww\.[A-Za-z0-9./_-]+"), "the website"),
    )
    ORDINALS: ClassVar[Mapping[str, str]] = {"1": "First", "2": "Second", "3": "Third"}
    NUMBERED_BOOKS: ClassVar[str] = (
        "Samuel|Kings|Chronicles|Corinthians|Thessalonians|Timothy|Peter|John"
    )
    BIBLE_BOOKS: ClassVar[frozenset[str]] = frozenset(
        [
            "Genesis",
            "Exodus",
            "Leviticus",
            "Numbers",
            "Deuteronomy",
            "Joshua",
            "Judges",
            "Ruth",
            "Samuel",
            "Kings",
            "Chronicles",
            "Ezra",
            "Nehemiah",
            "Esther",
            "Job",
            "Psalm",
            "Psalms",
            "Proverbs",
            "Ecclesiastes",
            "Isaiah",
            "Jeremiah",
            "Lamentations",
            "Ezekiel",
            "Daniel",
            "Hosea",
            "Joel",
            "Amos",
            "Obadiah",
            "Jonah",
            "Micah",
            "Nahum",
            "Habakkuk",
            "Zephaniah",
            "Haggai",
            "Zechariah",
            "Malachi",
            "Matthew",
            "Mark",
            "Luke",
            "John",
            "Acts",
            "Romans",
            "Corinthians",
            "Galatians",
            "Ephesians",
            "Philippians",
            "Colossians",
            "Thessalonians",
            "Timothy",
            "Titus",
            "Philemon",
            "Hebrews",
            "James",
            "Peter",
            "Jude",
            "Revelation",
        ]
    )
    CALLOUT: ClassVar[re.Pattern[str]] = re.compile(r"\[/?CALLOUT\]")
    CHAPTER_HEADING: ClassVar[re.Pattern[str]] = re.compile(
        r"^(Chapter|Part|Section)\s+(\d+|[A-Za-z-]+)\s*[:.—–-]\s*", re.IGNORECASE
    )
    SCRIPTURE: ClassVar[re.Pattern[str]] = re.compile(
        r"\b(?:(?P<num>[123]) )?(?P<book>[A-Z][a-z]+(?: of [A-Z][a-z]+)?) "
        r"(?P<chap>\d{1,3}):(?P<v1>\d{1,3})(?:[-–](?P<v2>\d{1,3}))?\b"
    )
    SHOUTED: ClassVar[re.Pattern[str]] = re.compile(r"\b[A-Z]{5,}(?:['’][A-Z]+)?\b")

    def __init__(self, pronunciations: Mapping[str, str] | None = None) -> None:
        """Remember the author's respellings, applied whole-word and ignoring case."""
        self._pronunciations = tuple(
            (re.compile(rf"\b{re.escape(word)}\b", re.IGNORECASE), spoken)
            for word, spoken in (pronunciations or {}).items()
        )
        spelled = {name: " ".join(name) for name in self.SPELLED}
        names = sorted({*spelled, *self.WORDS}, key=len, reverse=True)
        self._acronyms = re.compile(r"\b(?:" + "|".join(re.escape(name) for name in names) + r")\b")
        self._acronym_speech = {**spelled, **self.WORDS}
        self._numbered = re.compile(rf"\b([123]) ({self.NUMBERED_BOOKS})\b")

    def heading(self, text: str) -> str:
        """A heading as one spoken sentence, with the label and its number set apart from the title."""
        label = self.CHAPTER_HEADING.sub(
            lambda m: f"{m.group(1)} {m.group(2)}. ", self.CALLOUT.sub("", text).strip()
        )
        return self.sentence(label).rstrip(".:;, ") + "."

    def sentence(self, text: str) -> str:
        """Plain prose as the words to say."""
        text = self.CALLOUT.sub("", text).replace("‑", "-").replace("‐", "-")
        for pattern, spoken in self._pronunciations:
            text = pattern.sub(spoken, text)
        if self._shouting(text):
            text = self._sentence_case(text)
        for pattern, spoken in self.UNITS:
            text = pattern.sub(spoken, text)
        text = self.SCRIPTURE.sub(self._scripture, text)
        text = self._numbered.sub(lambda m: f"{self.ORDINALS[m.group(1)]} {m.group(2)}", text)
        for pattern, spoken in self.ABBREVIATIONS:
            text = pattern.sub(spoken, text)
        text = self._acronyms.sub(lambda m: self._acronym_speech[m.group(0)], text)
        text = self.SHOUTED.sub(lambda m: m.group(0).lower(), text)
        text = text.replace("—", ", ")
        text = re.sub(r"(?<=\d)\s*[-–]\s*(?=\d)", " to ", text)
        text = text.replace("–", ", ")
        text = re.sub(r"(\d)\s?%", r"\1 percent", text)
        text = re.sub(r"\s=\s", " equals ", text)
        text = re.sub(r"\s\+\s", " plus ", text)
        text = re.sub(r"(?<=[A-Za-z])/(?=[A-Za-z])", ", ", text)
        text = re.sub(r"#(\d)", r"number \1", text)
        text = re.sub(r"\s*;\s*", "; ", text)
        text = re.sub(r"\s+", " ", text).strip()
        text = re.sub(r",\s*,", ",", text)
        return re.sub(r"\s+,", ",", text)

    def _scripture(self, match: re.Match[str]) -> str:
        """``1 John 2:2`` is ``First John 2, verse 2``; a range is ``verses 1 through 8``. Other pairs are left."""
        book = match.group("book")
        if book.split(" of ")[0] not in self.BIBLE_BOOKS and book != "Song of Solomon":
            return match.group(0)
        number = match.group("num")
        prefix = f"{self.ORDINALS[number]} " if number else ""
        reference = f"{prefix}{book} {match.group('chap')}"
        if match.group("v2"):
            return f"{reference}, verses {match.group('v1')} through {match.group('v2')}"
        return f"{reference}, verse {match.group('v1')}"

    @staticmethod
    def _shouting(text: str) -> bool:
        """A run of mostly capital letters, such as a machine readout, that would be spelled out."""
        letters = [character for character in text if character.isalpha()]
        return len(letters) >= 12 and sum(c.isupper() for c in letters) / len(letters) >= 0.7

    @staticmethod
    def _sentence_case(text: str) -> str:
        return re.sub(
            r"(^|[.!?:]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), text.lower()
        )
