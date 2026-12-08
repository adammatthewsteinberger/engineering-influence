# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Reads a lyric sheet out of a model's reply."""

import re
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.services.interfaces.json_object_reader_interface import (
    JsonObjectReaderInterface,
)
from engineering_influence.services.interfaces.lyric_sheet_parser_interface import (
    LyricSheetParserInterface,
)
from engineering_influence.services.interfaces.section_label_reader_interface import (
    SectionLabelReaderInterface,
)


class LyricSheetParser(LyricSheetParserInterface):
    """The reply holds one JSON object, bare or inside a code fence or prose:
    ``{"title": "...", "sections": [{"label": "verse", "lines": ["wa-ter runs down"]}]}``.

    A line is words separated by spaces, and a hyphen inside a word marks a syllable break (``wa-ter``). Edge punctuation is
    stripped and tokens with no letter (a dash, ``&``) are dropped. A word with digits and no letters, or a line left with no
    words, is refused, because the syllable check cannot say how many syllables a numeral takes. An intro or outro with no
    lines marks a part that is played, not sung, and is dropped (gpt-oss:20b wrote ``{"label": "intro", "lines": []}``;
    refusing it told the model the intro needed words, and it wrote some); any other section with no lines is refused,
    because its words are missing."""

    PLAYED: ClassVar[frozenset[SectionLabel]] = frozenset({SectionLabel.INTRO, SectionLabel.OUTRO})
    EDGE: ClassVar[re.Pattern[str]] = re.compile("^[^\\w']+|[^\\w']+$")

    QUOTED: ClassVar[re.Pattern[str]] = re.compile("'(.*?)[^\\w']*'")

    def __init__(
        self, reader: JsonObjectReaderInterface, labels: SectionLabelReaderInterface
    ) -> None:
        """Use the reader that finds the JSON and the reader that names sections."""
        self._reader = reader
        self._labels = labels

    def parse(self, text: str) -> LyricSheet:
        """The sheet in the text."""
        try:
            data = self._reader.read(text)
        except ValueError as error:
            raise self._refuse(str(error)) from error
        title, sections = data.get("title"), data.get("sections")
        if not isinstance(title, str) or not title.strip():
            raise self._refuse("the sheet has no title")
        read = [self._section(item) for item in sections] if isinstance(sections, list) else []
        sung = tuple(section for section in read if section is not None)
        if not sung:
            raise self._refuse("the sheet has no sections")
        return LyricSheet(title.strip(), sung)

    def _section(self, item: object) -> LyricSection | None:
        """The section, or None for an intro or outro with no lines."""
        if not isinstance(item, dict) or not isinstance(item.get("label"), str):
            raise self._refuse("each section needs a text label")
        try:
            label = self._labels.read(item["label"])
        except ValueError as error:
            raise self._refuse(str(error)) from error
        lines = item.get("lines")
        if isinstance(lines, list):
            lines = [line for line in lines if not (isinstance(line, str) and not line.strip())]
        if isinstance(lines, list) and not lines and label in self.PLAYED:
            return None
        if not isinstance(lines, list) or not lines:
            raise self._refuse(f"the {label.value} section has no lines")
        return LyricSection(label, tuple(self._line(line) for line in lines))

    def _line(self, text: object) -> LyricLine:
        if not isinstance(text, str):
            raise self._refuse("a line is text")
        words: list[LyricWord] = []
        spaced = re.sub(
            "[\u2014\u2013\u2026_]|\\.{2,}",
            " ",
            text.replace("\u2019", "'")
            .replace("\u2018", "'")
            .replace("\u2010", "-")
            .replace("\u2011", "-")
            .replace("\u00ad", ""),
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

    @staticmethod
    def _refuse(reason: str) -> ApplicationError:
        return ApplicationError(
            code="LYRICS_UNPARSEABLE",
            message=f"the lyrics cannot be read: {reason}",
            http_status=422,
        )
