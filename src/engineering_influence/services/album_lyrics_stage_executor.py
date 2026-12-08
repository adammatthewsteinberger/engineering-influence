# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The lyrics stage of an album: each song's words drafted, checked and kept. A stored song is not drafted again."""

import asyncio
from collections.abc import Callable
from dataclasses import replace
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
from engineering_influence.models.music.song_plan import SongPlan
from engineering_influence.models.stage_report import StageReport
from engineering_influence.services.interfaces.album_lyrics_check_interface import (
    AlbumLyricsCheckInterface,
)
from engineering_influence.services.interfaces.lyric_sheet_json_interface import (
    LyricSheetJsonInterface,
)
from engineering_influence.services.interfaces.lyric_sheet_parser_interface import (
    LyricSheetParserInterface,
)
from engineering_influence.services.interfaces.lyric_syllabifier_interface import (
    LyricSyllabifierInterface,
)
from engineering_influence.services.interfaces.model_song_lyrics_drafter_interface import (
    ModelSongLyricsDrafterInterface,
)
from engineering_influence.services.interfaces.spend_guard_interface import SpendGuardInterface
from engineering_influence.services.interfaces.tracklist_parser_interface import (
    TracklistParserInterface,
)


class AlbumLyricsStageExecutor(StageExecutorInterface):
    """Each song is drafted from the concept, the tracklist and the genre profile, read into a lyric sheet, has the words
    the lyricist left whole split into the syllables the dictionary gives them, and is checked.
    A song that fails is drafted again with its previous words and their problems quoted, up to three drafts; if the third fails too the stage
    stops and names the song. A song is stored as soon as it passes, so a stage that stops at song 7 keeps songs 1 to 6."""

    STAGE: ClassVar[str] = "lyrics"
    DRAFT_ATTEMPTS: ClassVar[int] = 3
    MAX_PROBLEMS_SHOWN: ClassVar[int] = 5
    MAX_ANSWER_SHOWN: ClassVar[int] = 8_000

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        tracklists: TracklistParserInterface,
        drafter: ModelSongLyricsDrafterInterface,
        sheets: LyricSheetParserInterface,
        syllables: LyricSyllabifierInterface,
        check: AlbumLyricsCheckInterface,
        writer: LyricSheetJsonInterface,
        genres: GenreProfileLibraryInterface,
        guards: Callable[[Budget], SpendGuardInterface],
    ) -> None:
        """Read the run's artifacts, draft with `drafter` under a guard from `guards`, split whole words with `syllables`,
        check, and store what `writer` writes."""
        self._artifacts = artifacts
        self._tracklists = tracklists
        self._drafter = drafter
        self._sheets = sheets
        self._syllables = syllables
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
                message="the lyrics stage is for an album",
                http_status=422,
            )
        profile = await asyncio.to_thread(self._genres.get, album.genre)
        concept = await self._read(run, "concept.md")
        text = await self._read(run, "tracklist.md")
        songs = self._tracklists.parse(text).songs
        guard = self._guards(
            run.budget
        )  # one guard for every song and repair, so the cap is shared
        stored = set(await asyncio.to_thread(self._artifacts.names, run.run_id))
        for plan in songs:
            name = f"lyrics/song_{plan.number:02d}.json"
            if name in stored:
                continue
            kept = await self._song(run, guard, album, plan, concept, text, profile)
            await asyncio.to_thread(self._artifacts.put, run.run_id, name, kept.encode("utf-8"))
        return StageReport()

    async def _song(
        self,
        run: BookRun,
        guard: SpendGuardInterface,
        album: AlbumSpec,
        plan: SongPlan,
        concept: str,
        tracklist: str,
        profile: GenreProfile,
    ) -> str:
        findings = shown = ""
        problems: tuple[str, ...]
        for number in range(1, self.DRAFT_ATTEMPTS + 1):
            answer = await asyncio.to_thread(
                self._drafter.draft,
                run,
                guard,
                album,
                plan,
                concept,
                tracklist,
                profile,
                number,
                findings,
            )
            try:
                sheet = self._syllables.split(self._sheets.parse(answer))
            except ApplicationError as error:
                problems = (error.message,)
            else:
                problems = self._check.problems(sheet, plan, profile)
                if not problems:
                    return self._writer.dumps(replace(sheet, title=plan.title))
            # Each redraft is shown the words it is fixing and why they failed. Told only the problems, a model
            # writes the song anew and breaks what had passed: run 12's third draft of song 3 fixed its title and
            # dropped a chorus the second draft had right.
            shown = "; ".join(problems[: self.MAX_PROBLEMS_SHOWN])
            findings = f"The previous words:\n{answer[: self.MAX_ANSWER_SHOWN]}\n\nWhy they failed: {shown}"
        raise ApplicationError(
            code="ALBUM_LYRICS_INVALID",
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
