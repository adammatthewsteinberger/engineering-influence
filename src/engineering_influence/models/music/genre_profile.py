# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""What a genre asks of a song: its form, length, tempo, harmony, melody habits and band."""

import re
from dataclasses import dataclass
from math import isfinite
from typing import ClassVar

from engineering_influence.models.music.interfaces.genre_profile_interface import (
    GenreProfileInterface,
)
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.time_signature import TimeSignature


@dataclass(frozen=True, slots=True)
class GenreProfile(GenreProfileInterface):
    """A genre as data. The style limits here turn the checks' defaults into warnings that fit the genre; the physics
    limits (a voice's hard range, a 1:30 to 6:00 song, loudness) are the same for every genre and are not here.

    ``step_inertia`` is how strongly the melody moves by step (0 free, 1 always); ``swing`` is 0 for straight eighths
    and 1 for full triplet swing; ``instrumentation`` is General MIDI program numbers."""

    HARMONY_STYLES: ClassVar[tuple[str, ...]] = ("functional", "loop", "modal")
    GROOVES: ClassVar[tuple[str, ...]] = (
        "backbeat",
        "shuffle",
        "four_on_floor",
        "gospel_backbeat",
        "pocket",
        "folk_pulse",
        "swing_brushes",
        "sparse",
        "half_time",
        "none",
    )
    NAME: ClassVar[re.Pattern[str]] = re.compile("[a-z][a-z0-9_]*")
    METER: ClassVar[re.Pattern[str]] = re.compile("([1-9][0-9]?)/([0-9]+)")

    name: str
    title: str
    forms: tuple[tuple[SectionLabel, ...], ...]
    min_seconds: int
    max_seconds: int
    first_chorus_min: int
    first_chorus_max: int
    tempo_min: int
    tempo_max: int
    meters: tuple[str, ...]
    harmony_style: str
    max_borrowed: int
    step_inertia: float
    max_mean_interval: float
    hook_low: int
    hook_high: int
    swing: float
    instrumentation: tuple[int, ...]
    drum_groove: str
    voice_styles: tuple[str, ...]
    singalong: bool

    def __post_init__(self) -> None:
        """Refuse a profile whose limits cannot be met or whose lists are empty."""
        problem = self._problem()
        if problem:
            raise ValueError(f"genre profile {self.name!r}: {problem}")

    def _problem(self) -> str:
        text = (self.name, self.title, self.drum_groove)
        if any(not isinstance(t, str) or not t.strip() for t in text) or not self.NAME.fullmatch(
            self.name
        ):
            return "name is lower case letters, digits and underscores, and title and drum_groove are text"
        if not self.forms or any(
            not form or any(not isinstance(s, SectionLabel) for s in form) for form in self.forms
        ):
            return "forms is a non-empty list of non-empty section orders"
        numbers = (
            self.min_seconds, self.max_seconds, self.first_chorus_min, self.first_chorus_max,
            self.tempo_min, self.tempo_max, self.max_borrowed, self.hook_low, self.hook_high,
            *self.instrumentation,
        )  # fmt: skip
        if any(isinstance(n, bool) or not isinstance(n, int) for n in numbers):
            return "seconds, tempo, borrowed, hook and instrument numbers are whole numbers"
        if not 90 <= self.min_seconds < self.max_seconds <= 360:
            return "min_seconds and max_seconds run within 90 to 360, with min_seconds below max_seconds"
        if not 0 <= self.first_chorus_min < self.first_chorus_max < self.max_seconds:
            return "first_chorus_min is below first_chorus_max, which is below max_seconds"
        if not 30 <= self.tempo_min <= self.tempo_max <= 300:
            return "tempo runs from 30 to 300 bpm with tempo_min at most tempo_max"
        if not 0 < self.hook_low <= self.hook_high <= 24 or not 0 <= self.max_borrowed <= 12:
            return (
                "the hook band is above 0 and within 24 semitones, and max_borrowed is from 0 to 12"
            )
        if (
            not self.meters
            or any(not self._meter(m) for m in self.meters)
            or len(set(self.meters)) != len(self.meters)
        ):
            return "meters is a non-empty list of different meters such as 4/4 or 6/8"
        if self.harmony_style not in self.HARMONY_STYLES:
            return f"harmony_style is one of {', '.join(self.HARMONY_STYLES)}"
        if self.drum_groove not in self.GROOVES:
            return f"drum_groove is one of {', '.join(self.GROOVES)}"
        if not self.instrumentation or any(not 0 <= n <= 127 for n in self.instrumentation):
            return "instrumentation is a non-empty list of General MIDI programs, 0 to 127"
        if len(self.instrumentation) > 15:
            return "instrumentation names at most 15 instruments, one MIDI channel each besides the drums"
        if (
            not self.voice_styles
            or any(not isinstance(v, str) or not v.strip() for v in self.voice_styles)
            or len(set(self.voice_styles)) != len(self.voice_styles)
        ):
            return "voice_styles is a non-empty list of different text values"
        unit = (self.step_inertia, self.swing)
        if any(
            isinstance(u, bool) or not isinstance(u, int | float) or not 0 <= u <= 1 for u in unit
        ):
            return "step_inertia and swing are from 0 to 1"
        interval = self.max_mean_interval
        if (
            isinstance(interval, bool)
            or not isinstance(interval, int | float)
            or not isfinite(interval)
            or interval <= 0
        ):
            return "max_mean_interval is a finite number above 0"
        if not isinstance(self.singalong, bool):
            return "singalong is true or false"
        return ""

    def summary(self) -> str:
        """The limits a tracklist is checked against, as text for a prompt: the numbered forms, tempo, meters and length."""
        forms = "\n".join(
            f"form {number}: {', '.join(section.value for section in form)}"
            for number, form in enumerate(self.forms)
        )
        return (
            f"{forms}\ntempo: {self.tempo_min} to {self.tempo_max} bpm\n"
            f"meters: {', '.join(self.meters)}\n"
            f"song length: {self.min_seconds} to {self.max_seconds} seconds"
        )

    @classmethod
    def _meter(cls, text: object) -> bool:
        found = cls.METER.fullmatch(text) if isinstance(text, str) else None
        if found is None:
            return False
        try:
            TimeSignature(int(found.group(1)), int(found.group(2)))
        except ValueError:
            return False
        return True
