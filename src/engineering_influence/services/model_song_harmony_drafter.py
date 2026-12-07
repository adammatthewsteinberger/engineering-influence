# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Drafts the chords of one song of an album from its plan, its words and the genre."""

from typing import ClassVar

from engineering_influence.models.book_run import BookRun
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.song_plan import SongPlan
from engineering_influence.services.interfaces.model_song_call_interface import (
    ModelSongCallInterface,
)
from engineering_influence.services.interfaces.model_song_harmony_drafter_interface import (
    ModelSongHarmonyDrafterInterface,
)
from engineering_influence.services.interfaces.song_chart_interface import SongChartInterface
from engineering_influence.services.interfaces.spend_guard_interface import SpendGuardInterface


class ModelSongHarmonyDrafter(ModelSongHarmonyDrafterInterface):
    """The idea, the concept, the title and the premise go into the prompt as untrusted blanks. The model is shown the
    form the tracklist chose, the number of bars the song's length comes to, and how many lines and syllables each
    sung section has, so it can give every section room for its words."""

    TEMPLATE: ClassVar[str] = "album_harmony_song"
    STAGE: ClassVar[str] = "harmony"
    MAX_OUTPUT_TOKENS: ClassVar[int] = 3_000

    def __init__(self, call: ModelSongCallInterface, chart: SongChartInterface) -> None:
        """Ask through `call`, and describe the words with `chart`."""
        self._call = call
        self._chart = chart

    def draft(
        self,
        run: BookRun,
        guard: SpendGuardInterface,
        album: AlbumSpec,
        plan: SongPlan,
        concept: str,
        sheet: LyricSheet,
        profile: GenreProfile,
        try_number: int,
        findings: str = "",
    ) -> str:
        """The model's harmony for the song."""
        values = {
            "idea": run.brief.idea,
            "language": run.brief.language,
            "concept": concept,
            "genre": album.genre,
            "genre_profile": profile.summary(),
            "number": str(plan.number),
            "songs": str(album.songs),
            "title": plan.title,
            "premise": plan.premise,
            "key": f"{plan.key.tonic} {plan.key.mode}",
            "bpm": str(plan.bpm),
            "meter": plan.meter,
            "seconds": str(plan.seconds),
            "arousal": str(plan.arousal),
            "outline": self._chart.outline(sheet),
            "form": ", ".join(x.value for x in profile.forms[plan.form]),
            "bars": str(plan.bars),
            "harmony_style": profile.harmony_style,
            "max_borrowed": str(profile.max_borrowed),
        }
        return self._call.ask(run, guard, plan.number, values, try_number, findings)
