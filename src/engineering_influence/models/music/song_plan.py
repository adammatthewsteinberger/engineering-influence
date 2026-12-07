# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""One song of the tracklist: what it is about and how it is built, before any lyrics or notes exist."""

import re
from dataclasses import dataclass
from typing import ClassVar

from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.interfaces.song_plan_interface import SongPlanInterface
from engineering_influence.models.music.key_signature import KeySignature
from engineering_influence.models.music.tempo import Tempo
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.models.music.voice_request import VoiceRequest


@dataclass(frozen=True, slots=True)
class SongPlan(SongPlanInterface):
    """``number`` counts from 1; ``form`` is an index into the genre profile's forms; ``seconds`` is the length the song
    aims at (1:30 to 6:00); ``arousal`` runs from 1 (calm) to 5 (driving); ``request`` is the voice the song asks for."""

    METER: ClassVar[re.Pattern[str]] = re.compile("[1-9][0-9]?/[0-9]+")

    number: int
    title: str
    premise: str
    form: int
    key: KeySignature
    bpm: int
    meter: str
    seconds: int
    arousal: int
    request: VoiceRequest

    def __post_init__(self) -> None:
        """Refuse a song that cannot be built."""
        whole = (self.number, self.form, self.bpm, self.seconds, self.arousal)
        if any(type(n) is not int for n in whole):
            raise ValueError("a song's number, form, bpm, seconds and arousal are whole numbers")
        if self.number < 1 or self.form < 0:
            raise ValueError("a song's number is from 1 and its form from 0")
        if any(not isinstance(t, str) or not t.strip() for t in (self.title, self.premise)):
            raise ValueError("a song has a title and a premise")
        if not 30 <= self.bpm <= 300:
            raise ValueError("a song's tempo is from 30 to 300 bpm")
        if not isinstance(self.meter, str) or self.METER.fullmatch(self.meter) is None:
            raise ValueError("a song's meter is written like 4/4 or 6/8")
        if not 90 <= self.seconds <= 360:
            raise ValueError("a song runs from 90 to 360 seconds")
        if not 1 <= self.arousal <= 5:
            raise ValueError("a song's arousal is from 1 to 5")

    @property
    def time(self) -> TimeSignature:
        """The meter as a time signature."""
        numerator, denominator = self.meter.split("/")
        return TimeSignature(int(numerator), int(denominator))

    @property
    def tempo(self) -> Tempo:
        """The tempo as a ``Tempo``."""
        return Tempo(self.bpm)

    @property
    def bars(self) -> int:
        """About how many bars the song's length comes to at its tempo and meter."""
        return max(1, round(self.seconds * self.bpm / 60 * Duration.PPQ / self.time.ticks_per_bar))
