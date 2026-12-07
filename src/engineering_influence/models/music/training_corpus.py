# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""A singing corpus a voicebank can be trained from, and the terms it was found under."""

import math
import re
from dataclasses import dataclass
from datetime import date
from typing import ClassVar

from engineering_influence.models.music.interfaces.training_corpus_interface import (
    TrainingCorpusInterface,
)


@dataclass(frozen=True, slots=True)
class TrainingCorpus(TrainingCorpusInterface):
    """Metadata only: the package never downloads a corpus. ``licence`` is the line the maker's page gives, read on
    ``retrieved`` at ``source_url`` (empty for a person's own recordings), and ``terms_url`` is the page of terms the
    maker's voice carries (empty when there is none). ``commercial_ok`` is whether the licence allows a released album.
    ``download`` are the maker's own steps for getting it, and ``notes`` are what the page leaves unsaid or a part of
    the release that must not be used. The text goes into a catalog entry, so none of it may hold a quote, a backslash
    or a control character."""

    ID: ClassVar[re.Pattern[str]] = re.compile("[a-z][a-z0-9_]*")

    id: str
    name: str
    source_url: str
    terms_url: str
    download: tuple[str, ...]
    licence: str
    commercial_ok: bool
    credit: str
    languages: tuple[str, ...]
    hours: float
    retrieved: str
    notes: tuple[str, ...]

    def __post_init__(self) -> None:
        """Refuse an entry that is incomplete or whose text cannot be written into a catalog entry."""
        problem = self._problem()
        if problem:
            raise ValueError(f"training corpus {self.id!r}: {problem}")

    def _problem(self) -> str:
        if not isinstance(self.id, str) or not self.ID.fullmatch(self.id):
            return "id is lower case letters, digits and underscores"
        text = (self.name, self.licence, self.credit)
        if any(not isinstance(t, str) or not t.strip() for t in text):
            return "name, licence and credit are text"
        links = (self.source_url, self.terms_url)
        if any(
            not isinstance(u, str) or (u and not u.startswith(("http://", "https://")))
            for u in links
        ):
            return "source_url and terms_url are http(s) links or empty"
        lists = (self.download, self.languages, self.notes)
        if any(not isinstance(item, tuple) for item in lists) or any(
            not isinstance(entry, str) for item in lists for entry in item
        ):
            return "download, languages and notes are lists of text"
        if any(not self._plain(t) for t in (*text, *links, *self.languages)):
            return "text holds no quote, backslash or control character"
        if not isinstance(self.commercial_ok, bool) or not self.languages:
            return "commercial_ok is true or false and languages are named"
        if (
            isinstance(self.hours, bool)
            or not isinstance(self.hours, int | float)
            or not math.isfinite(self.hours)
            or self.hours < 0
        ):
            return "hours is a finite number, 0 when not stated"
        try:
            date.fromisoformat(self.retrieved)
        except (TypeError, ValueError):
            return "retrieved is written YYYY-MM-DD"
        return ""

    @staticmethod
    def _plain(text: str) -> bool:
        return '"' not in text and "\\" not in text and text.isprintable()
