# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Reads a lyric sheet out of a model's reply."""

import json
import re
from typing import Any, ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.services.interfaces.lyric_sheet_parser_interface import (
    LyricSheetParserInterface,
)


class LyricSheetParser(LyricSheetParserInterface):
    """The reply holds one JSON object, bare or inside a code fence or prose:
    ``{"title": "...", "sections": [{"label": "verse", "lines": ["wa-ter runs down"]}]}``.

    A line is words separated by spaces, and a hyphen inside a word marks a syllable break (``wa-ter``). Edge punctuation is
    stripped and tokens with no letter (a dash, ``&``) are dropped. A word with digits and no letters, or a line left with no
    words, is refused, because the syllable check cannot say how many syllables a numeral takes."""

    EDGE: ClassVar[re.Pattern[str]] = re.compile("^[^\\w']+|[^\\w']+$")

    QUOTED: ClassVar[re.Pattern[str]] = re.compile("'(.*?)[^\\w']*'")
    ALIASES: ClassVar[dict[str, str]] = {"hook": "chorus"}

    def parse(self, text: str) -> LyricSheet:
        """The sheet in the text."""
        data = self._json(text)
        title, sections = data.get("title"), data.get("sections")
        if not isinstance(title, str) or not title.strip():
            raise self._refuse("the sheet has no title")
        if not isinstance(sections, list) or not sections:
            raise self._refuse("the sheet has no sections")
        return LyricSheet(title.strip(), tuple(self._section(item) for item in sections))

    def _json(self, text: str) -> dict[str, Any]:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise self._refuse("no JSON object was found")
        try:
            data = json.loads(text[start : end + 1])
        except json.JSONDecodeError as error:
            raise self._refuse(f"the JSON is not valid ({error})") from error
        return dict(data)  # text that starts with "{" and parses is always an object

    def _section(self, item: object) -> LyricSection:
        if not isinstance(item, dict) or not isinstance(item.get("label"), str):
            raise self._refuse("each section needs a text label")
        name = self._name(item["label"])
        try:
            label = SectionLabel(name)
        except ValueError as error:
            raise self._refuse(f"{item['label']!r} is not a section label") from error
        lines = item.get("lines")
        if isinstance(lines, list):
            lines = [line for line in lines if not (isinstance(line, str) and not line.strip())]
        if not isinstance(lines, list) or not lines:
            raise self._refuse(f"the {name} section has no lines")
        return LyricSection(label, tuple(self._line(line) for line in lines))

    def _line(self, text: object) -> LyricLine:
        if not isinstance(text, str):
            raise self._refuse("a line is text")
        words: list[LyricWord] = []
        spaced = re.sub(
            "[\u2014\u2013\u2026_]|\\.{2,}", " ", text.replace("\u2019", "'").replace("\u2018", "'")
        )
        for token in spaced.split():
            word = self.EDGE.sub("", token)
            quoted = self.QUOTED.fullmatch(word)
            if quoted and any(c.isalnum() for c in quoted.group(1)):
                word = self.EDGE.sub("", quoted.group(1))
            if not any(c.isalnum() for c in word):
                continue
            if not any(c.isalpha() for c in word):
                raise self._refuse(f"{token!r} has no letters; write numbers out as words")
            parts = tuple(part for part in word.split("-") if part)
            words.append(LyricWord(parts))
        if not words:
            raise self._refuse(f"the line {text!r} has no words")
        return LyricLine(tuple(words))

    def _name(self, label: str) -> str:
        """The section label as the enum spells it: ``Chorus (x2)`` is ``chorus``, ``Verse 1`` is ``verse``."""
        first = re.sub("\\(.*?\\)|\\d+", " ", label.lower().split("/")[0])
        name = re.sub("[\\s-]+", "_", first.strip())
        return self.ALIASES.get(name, name)

    @staticmethod
    def _refuse(reason: str) -> ApplicationError:
        return ApplicationError(
            code="LYRICS_UNPARSEABLE",
            message=f"the lyrics cannot be read: {reason}",
            http_status=422,
        )
