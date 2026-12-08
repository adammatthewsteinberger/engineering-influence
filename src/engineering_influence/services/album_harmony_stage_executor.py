# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The harmony stage of an album: each song's chords drafted, checked and kept. A stored song is not drafted again."""

import asyncio
from collections.abc import Callable
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.genre_profile_library_interface import (
    GenreProfileLibraryInterface,
)
from engineering_influence.interfaces.stage_executor_interface import StageExecutorInterface
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.song_plan import SongPlan
from engineering_influence.models.stage_report import StageReport
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.album_harmony_check_interface import (
    AlbumHarmonyCheckInterface,
)
from engineering_influence.services.interfaces.harmony_json_interface import (
    HarmonyJsonInterface,
)
from engineering_influence.services.interfaces.harmony_parser_interface import (
    HarmonyParserInterface,
)
from engineering_influence.services.interfaces.lyric_sheet_parser_interface import (
    LyricSheetParserInterface,
)
from engineering_influence.services.interfaces.model_song_harmony_drafter_interface import (
    ModelSongHarmonyDrafterInterface,
)
from engineering_influence.services.interfaces.spend_guard_interface import SpendGuardInterface
from engineering_influence.services.interfaces.tracklist_parser_interface import (
    TracklistParserInterface,
)


class AlbumHarmonyStageExecutor(StageExecutorInterface):
    """Each song's chords are drafted from the plan, the concept, the stored words and the genre profile, read into a
    harmony and checked. A song that fails is drafted again with its previous chords and their problems quoted, up to
    three drafts; if the third fails too the stage stops and names the song. A song is stored as soon as it passes, so
    a stage that stops at song 7 keeps songs 1 to 6."""

    STAGE: ClassVar[str] = AlbumRecipes.HARMONY_STAGE
    DRAFT_ATTEMPTS: ClassVar[int] = 3
    MAX_PROBLEMS_SHOWN: ClassVar[int] = 5
    MAX_ANSWER_SHOWN: ClassVar[int] = 8_000

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        tracklists: TracklistParserInterface,
        drafter: ModelSongHarmonyDrafterInterface,
        sheets: LyricSheetParserInterface,
        harmonies: HarmonyParserInterface,
        check: AlbumHarmonyCheckInterface,
        writer: HarmonyJsonInterface,
        genres: GenreProfileLibraryInterface,
        guards: Callable[[Budget], SpendGuardInterface],
    ) -> None:
        """Read the run's artifacts, draft with `drafter` under a guard from `guards`, check, and store what `writer` writes."""
        self._artifacts = artifacts
        self._tracklists = tracklists
        self._drafter = drafter
        self._sheets = sheets
        self._harmonies = harmonies
        self._check = check
        self._writer = writer
        self._genres = genres
        self._guards = guards

    async def execute(self, run: BookRun, attempt: int) -> StageReport:
        """Draft the songs that are not stored yet, or raise to stop the run."""
        album = run.brief.album
        if album is None:
            raise ApplicationError(
                code="STAGE_KIND_UNSUPPORTED",
                message="the harmony stage is for an album",
                http_status=422,
            )
        profile = await asyncio.to_thread(self._genres.get, album.genre)
        concept = await self._read(run, "concept.md")
        songs = self._tracklists.parse(await self._read(run, "tracklist.md")).songs
        guard = self._guards(
            run.budget
        )  # one guard for every song and repair, so the cap is shared
        stored = set(await asyncio.to_thread(self._artifacts.names, run.run_id))
        for plan in songs:
            name = f"harmony/song_{plan.number:02d}.json"
            if name in stored:
                continue
            sheet = self._sheets.parse(await self._read(run, f"lyrics/song_{plan.number:02d}.json"))
            kept = await self._song(run, guard, album, plan, concept, sheet, profile)
            await asyncio.to_thread(self._artifacts.put, run.run_id, name, kept.encode("utf-8"))
        return StageReport()

    async def _song(
        self,
        run: BookRun,
        guard: SpendGuardInterface,
        album: AlbumSpec,
        plan: SongPlan,
        concept: str,
        sheet: LyricSheet,
        profile: GenreProfile,
    ) -> str:
        findings = ""
        for number in range(1, self.DRAFT_ATTEMPTS + 1):
            answer = await asyncio.to_thread(
                self._drafter.draft,
                run,
                guard,
                album,
                plan,
                concept,
                sheet,
                profile,
                number,
                findings,
            )
            try:
                harmony = self._harmonies.parse(answer, plan.time)
            except ApplicationError as error:
                problems: tuple[str, ...] = (error.message,)
            else:
                problems = self._check.problems(harmony, sheet, plan, profile)
                if not problems:
                    return self._writer.dumps(harmony, plan.time)
            # Each redraft is shown the chords before it and why they failed, so it corrects them rather than starting
            # over: run 18's song 6, told only the bar count, went from 89 bars to 56 and then 71.
            shown = "; ".join(problems[: self.MAX_PROBLEMS_SHOWN])
            findings = f"The previous chords:\n{answer[: self.MAX_ANSWER_SHOWN]}\n\nWhy they failed: {shown}"
        raise ApplicationError(
            code="ALBUM_HARMONY_INVALID",
            message=f"song {plan.number}: {shown}",
            http_status=422,
        )

    async def _read(self, run: BookRun, name: str) -> str:
        data = await asyncio.to_thread(self._artifacts.get, run.run_id, name)
        if data is None:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {run.stage!r} needs {name}, which this run has not stored",
                http_status=409,
            )
        return data.decode("utf-8")
