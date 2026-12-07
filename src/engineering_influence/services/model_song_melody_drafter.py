# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Drafts the tune of one song of an album from its words, its chords and the voice that will sing it."""

from typing import ClassVar

from engineering_influence.models.book_run import BookRun
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.song_plan import SongPlan
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.services.form_checker import FormChecker
from engineering_influence.services.interfaces.metric_grid_interface import MetricGridInterface
from engineering_influence.services.interfaces.model_song_call_interface import (
    ModelSongCallInterface,
)
from engineering_influence.services.interfaces.model_song_melody_drafter_interface import (
    ModelSongMelodyDrafterInterface,
)
from engineering_influence.services.interfaces.song_chart_interface import SongChartInterface
from engineering_influence.services.interfaces.spend_guard_interface import SpendGuardInterface


class ModelSongMelodyDrafter(ModelSongMelodyDrafterInterface):
    """The title, the premise and the words go into the prompt as untrusted blanks. The words are numbered syllable by
    syllable with a primary stress in capitals, the chords are laid out bar by bar in beats, and the singer's safe and
    hard ranges are named, so the model has every figure the checks will use."""

    TEMPLATE: ClassVar[str] = "album_melody_song"
    STAGE: ClassVar[str] = "melody"
    MAX_OUTPUT_TOKENS: ClassVar[int] = 16_000
    STEPWISE: ClassVar[float] = 0.4

    def __init__(
        self, call: ModelSongCallInterface, chart: SongChartInterface, metric: MetricGridInterface
    ) -> None:
        """Ask through `call`, lay out the words and chords with `chart`, and name the strong beats with `metric`."""
        self._call = call
        self._chart = chart
        self._metric = metric

    def draft(
        self,
        run: BookRun,
        guard: SpendGuardInterface,
        album: AlbumSpec,
        plan: SongPlan,
        sheet: LyricSheet,
        harmony: Harmony,
        voice: VoiceProfile,
        profile: GenreProfile,
        try_number: int,
        findings: str = "",
    ) -> str:
        """The model's melody for the song."""
        syllables = sum(line.syllable_count for s in sheet.sections for line in s.lines)
        values = {
            "number": str(plan.number),
            "songs": str(album.songs),
            "title": plan.title,
            "premise": plan.premise,
            "genre": album.genre,
            "key": f"{plan.key.tonic} {plan.key.mode}",
            "bpm": str(plan.bpm),
            "meter": plan.meter,
            "beats_per_bar": f"{plan.time.ticks_per_bar / Duration.PPQ:g}",
            "strong_beats": self._strong(plan),
            "melody_profile": self._profile(profile),
            "lyrics": self._chart.lyrics(sheet),
            "harmony": self._chart.harmony(harmony, plan.time),
            "voice_part": voice.part.value,
            "safe_low": voice.safe_low.name,
            "safe_high": voice.safe_high.name,
            "hard_low": voice.hard_low.name,
            "hard_high": voice.hard_high.name,
            "last": str(syllables - 1),
            "entry_beats": f"{round(FormChecker.MAX_ENTRY * plan.bpm / 60, 1):g}",
        }
        return self._call.ask(run, guard, plan.number, values, try_number, findings)

    def _strong(self, plan: SongPlan) -> str:
        """The strong beats of a bar in quarter notes from its start, as the prosody check counts them."""
        time = plan.time
        ticks = range(0, time.ticks_per_bar, Duration.PPQ // 4)
        strong = [t / Duration.PPQ for t in ticks if self._metric.weight(time, t) == 2]
        return ", ".join(f"{beat:g}" for beat in strong)

    def _profile(self, profile: GenreProfile) -> str:
        habit = (
            "melodies that move mostly by step"
            if profile.step_inertia >= self.STEPWISE
            else "melodies that mix steps and leaps"
        )
        text = (
            f"{habit}; the average move between notes is at most {profile.max_mean_interval:g} "
            f"semitones; the hook of a chorus spans {profile.hook_low} to {profile.hook_high} semitones"
        )
        return f"{text}; easy for a crowd to sing along to" if profile.singalong else text
