# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Plain, speakable text from a manuscript chapter: markdown taken out, written forms spoken, sentences kept whole."""

import re
from typing import ClassVar

from engineering_influence.services.interfaces.narration_text_interface import (
    NarrationTextInterface,
)
from engineering_influence.services.interfaces.speech_normalizer_interface import (
    SpeechNormalizerInterface,
)
from engineering_influence.services.speech_normalizer import SpeechNormalizer


class NarrationText(NarrationTextInterface):
    """Headings become sentences, links keep their words, emphasis, callout tags and footnote marks go, list items are
    sentences, a table is read row by row (``Header: cell.``), code blocks and rules are skipped, and paragraphs are
    kept. What is left is rewritten for the ear by the speech normalizer (acronyms, ranges, references, units).

    A segment is at most ``MAX_CHARACTERS`` long and ends at a sentence where it can; a sentence that is longer
    than that is cut at its last space. Segments never split a word.
    """

    MAX_CHARACTERS: ClassVar[int] = 900
    LINK: ClassVar[re.Pattern[str]] = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
    FOOTNOTE: ClassVar[re.Pattern[str]] = re.compile(r"\[\^[^\]]*\]")
    EMPHASIS: ClassVar[re.Pattern[str]] = re.compile(r"(\*\*|__|\*|(?<!\w)_|_(?!\w)|`)")
    SENTENCE_END: ClassVar[re.Pattern[str]] = re.compile(r"(?<=[.!?])\s+")
    FENCE: ClassVar[re.Pattern[str]] = re.compile(r"^```.*?^```[ \t]*$", re.DOTALL | re.MULTILINE)
    RULE: ClassVar[re.Pattern[str]] = re.compile(r"^(-{3,}|\*{3,}|_{3,})$")
    ITEM: ClassVar[re.Pattern[str]] = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
    TABLE_RULE: ClassVar[re.Pattern[str]] = re.compile(r"^:?-{2,}:?$")

    def __init__(self, normalizer: SpeechNormalizerInterface | None = None) -> None:
        """Remember the normalizer that rewrites written forms as spoken ones."""
        self._speech = normalizer or SpeechNormalizer()

    def segments(self, markdown: str) -> tuple[str, ...]:
        """The speakable segments of the chapter, in order."""
        out: list[str] = []
        for paragraph in re.split(r"\n\s*\n", self.FENCE.sub("", markdown)):
            text = self._paragraph(paragraph)
            if text:
                out.extend(self._cut(text))
        return tuple(out)

    def _paragraph(self, paragraph: str) -> str:
        lines = [line.strip() for line in paragraph.splitlines() if line.strip()]
        if lines and lines[0].startswith("|"):
            return " ".join(self._table(lines))
        spoken: list[str] = []
        for line in lines:
            if self.RULE.match(line):
                continue
            heading = line.startswith("#")
            item = bool(self.ITEM.match(line))
            text = self._plain(line.lstrip("#").strip() if heading else self.ITEM.sub("", line))
            if not text:
                continue
            if heading:
                spoken.append(self._speech.heading(text))
            else:
                text = self._speech.sentence(text.lstrip("> ").strip())
                if text:
                    spoken.append(text + "." if item and text[-1] not in ".!?:" else text)
        return " ".join(spoken)

    def _table(self, lines: list[str]) -> list[str]:
        """A Markdown table as ``Header: cell.`` sentences, one per row."""
        rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in lines]
        rows = [row for row in rows if not all(self.TABLE_RULE.match(cell) for cell in row)]
        if len(rows) < 2:
            return [self._speech.sentence(self._plain(" ".join(" ".join(row) for row in rows)))]
        header = rows[0]
        return [
            self._speech.sentence(
                self._plain(". ".join(f"{name}: {cell}" for name, cell in zip(header, row) if cell))
            )
            + "."
            for row in rows[1:]
        ]

    def _plain(self, line: str) -> str:
        text = self.LINK.sub(r"\1", line)
        text = self.FOOTNOTE.sub("", text)
        text = self.EMPHASIS.sub("", text)
        return " ".join(text.split())

    def _cut(self, text: str) -> list[str]:
        """Sentences packed into segments up to the limit, with any over-long sentence cut at spaces."""
        segments: list[str] = []
        current = ""
        for sentence in self.SENTENCE_END.split(text):
            for piece in self._fit(sentence):
                if current and len(current) + 1 + len(piece) > self.MAX_CHARACTERS:
                    segments.append(current)
                    current = piece
                else:
                    current = f"{current} {piece}".strip()
        segments.append(current)
        return segments

    def _fit(self, sentence: str) -> list[str]:
        pieces: list[str] = []
        rest = sentence
        while len(rest) > self.MAX_CHARACTERS:
            cut = rest.rfind(" ", 0, self.MAX_CHARACTERS + 1)
            cut = cut if cut > 0 else self.MAX_CHARACTERS
            pieces.append(rest[:cut].strip())
            rest = rest[cut:].strip()
        pieces.append(rest)
        return pieces
