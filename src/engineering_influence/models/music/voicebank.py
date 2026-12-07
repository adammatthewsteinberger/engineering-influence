# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""A singing voicebank as the registry records it."""

import re
from dataclasses import dataclass
from datetime import date
from typing import ClassVar

from engineering_influence.models.music.interfaces.voicebank_interface import VoicebankInterface
from engineering_influence.models.music.voice import Voice
from engineering_influence.models.music.voice_profile import VoiceProfile


@dataclass(frozen=True, slots=True)
class Voicebank(VoicebankInterface):
    """Metadata only: the package never downloads or bundles a bank. ``commercial`` is ``free``, ``paid_license``,
    ``permission`` or ``forbidden``; ``vocoder_output_commercial`` says whether sound made with the bank's vocoder
    may be used commercially (``yes``, ``no`` or ``unstated``); the content fields say whether the terms allow
    religious, political or explicit songs. ``unstated`` is never treated as allowed. ``terms_sha256`` is a hash of the
    terms page when it was reviewed, or empty when none was taken. ``range`` is the vendor's stated range, or a
    default for the part when ``range_measured`` is False."""

    COMMERCIAL: ClassVar[tuple[str, ...]] = ("free", "paid_license", "permission", "forbidden")
    VOCODER: ClassVar[tuple[str, ...]] = ("yes", "no", "unstated")
    RELIGIOUS: ClassVar[tuple[str, ...]] = ("allowed", "no_proselytizing", "banned", "unstated")
    OPEN: ClassVar[tuple[str, ...]] = ("allowed", "banned", "unstated")
    ID: ClassVar[re.Pattern[str]] = re.compile("[a-z][a-z0-9_]*")
    HASH: ClassVar[re.Pattern[str]] = re.compile("[0-9a-f]{64}")

    id: str
    name: str
    version: str
    developer: str
    homepage_url: str
    terms_url: str
    terms_retrieved: str
    terms_sha256: str
    commercial: str
    vocoder: str
    vocoder_output_commercial: str
    credit: str
    religious: str
    political: str
    explicit: str
    range: VoiceProfile
    range_measured: bool
    styles: tuple[str, ...]
    modes: tuple[str, ...]
    checkpoints: tuple[tuple[str, str], ...]
    evidence: tuple[str, ...]

    def __post_init__(self) -> None:
        """Refuse an entry that is incomplete or says something the registry cannot act on."""
        problem = self._problem()
        if problem:
            raise ValueError(f"voicebank {self.id!r}: {problem}")

    def _problem(self) -> str:
        text = (self.name, self.version, self.developer, self.vocoder)
        if (
            not isinstance(self.id, str)
            or not self.ID.fullmatch(self.id)
            or any(not isinstance(t, str) or not t.strip() for t in text)
        ):
            return "id is lower case letters, digits and underscores; name, version, developer and vocoder are text"
        urls = (self.homepage_url, self.terms_url, *self.evidence)
        if not self.evidence or any(not self._url(u) for u in urls):
            return "homepage_url, terms_url and evidence are http(s) links, with at least one evidence link"
        try:
            date.fromisoformat(self.terms_retrieved)
        except (TypeError, ValueError):
            return "terms_retrieved is written YYYY-MM-DD"
        if not isinstance(self.terms_sha256, str) or (
            self.terms_sha256 and not self.HASH.fullmatch(self.terms_sha256)
        ):
            return "terms_sha256 is 64 hex digits or empty"
        choices = (
            (self.commercial, self.COMMERCIAL, "commercial"),
            (self.vocoder_output_commercial, self.VOCODER, "vocoder_output_commercial"),
            (self.religious, self.RELIGIOUS, "religious"),
            (self.political, self.OPEN, "political"),
            (self.explicit, self.OPEN, "explicit"),
        )
        for value, allowed, name in choices:
            if value not in allowed:
                return f"{name} is one of {', '.join(allowed)}"
        if not isinstance(self.credit, str):
            return "credit is text, empty when no credit is required"
        if not isinstance(self.range, VoiceProfile) or not isinstance(self.range_measured, bool):
            return "range is a VoiceProfile and range_measured is True or False"
        for name, values in (("styles", self.styles), ("modes", self.modes)):
            if (
                not isinstance(values, tuple)
                or not values
                or len(set(values)) != len(values)
                or any(not isinstance(v, str) or not v.strip() for v in values)
            ):
                return f"{name} is a non-empty tuple of different text values"
        if any(not self.ID.fullmatch(m) for m in self.modes):
            return "modes are lower case letters, digits and underscores"
        if any(
            not isinstance(c, tuple)
            or len(c) != 2
            or not isinstance(c[0], str)
            or not c[0].strip()
            or not isinstance(c[1], str)
            or not self.HASH.fullmatch(c[1])
            for c in self.checkpoints
        ):
            return "each checkpoint is a file name with a sha256 of 64 hex digits"
        return ""

    @staticmethod
    def _url(text: object) -> bool:
        return isinstance(text, str) and text.startswith(("https://", "http://"))

    def voices(self) -> tuple[Voice, ...]:
        """One voice for each singing mode."""
        return tuple(Voice(self.id, mode) for mode in self.modes)
