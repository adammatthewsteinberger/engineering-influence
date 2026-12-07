# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The engrave stage of an album: each stored score becomes a lead sheet, and the sheets are bound into a songbook."""

import asyncio
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.engraver_interface import EngraverInterface
from engineering_influence.interfaces.songbook_binder_interface import SongbookBinderInterface
from engineering_influence.interfaces.stage_executor_interface import StageExecutorInterface
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.music.score import Score
from engineering_influence.models.stage_report import StageReport
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.lily_pond_source_interface import (
    LilyPondSourceInterface,
)
from engineering_influence.services.interfaces.score_json_interface import ScoreJsonInterface
from engineering_influence.services.interfaces.tracklist_parser_interface import (
    TracklistParserInterface,
)


class AlbumEngraveStageExecutor(StageExecutorInterface):
    """Each song's stored score is written as LilyPond source, engraved, and kept as ``sheets/song_NN.ly``, ``.svg`` (a
    preview of the first page) and ``.pdf``; then the PDFs are bound, in tracklist order, into ``sheets/songbook.pdf``.
    Nothing is drafted and nothing is spent: it reads only ``score/song_NN.json``, as every stage after the melody does.

    **A song LilyPond rejects stops the stage**, naming the song and quoting the log's tail, and stores nothing for it.
    A song whose PDF is stored is not engraved again; the PDF is stored last, so it marks a song as done, and a run that
    stopped between the puts keeps what it wrote. Every score is read before any song is engraved, so a missing one stops
    the stage before LilyPond runs at all.
    """

    STAGE: ClassVar[str] = AlbumRecipes.ENGRAVE_STAGE
    SONGBOOK: ClassVar[str] = "sheets/songbook.pdf"
    LOG_CHARACTERS: ClassVar[int] = 1_500

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        tracklists: TracklistParserInterface,
        scores: ScoreJsonInterface,
        source: LilyPondSourceInterface,
        engraver: EngraverInterface,
        binder: SongbookBinderInterface,
    ) -> None:
        """Read the run's artifacts, write sources with `source`, engrave them with `engraver` and bind with `binder`."""
        self._artifacts = artifacts
        self._tracklists = tracklists
        self._scores = scores
        self._source = source
        self._engraver = engraver
        self._binder = binder

    async def execute(self, run: BookRun, attempt: int) -> StageReport:
        """Engrave the songs that are not stored yet and bind the songbook, or raise to stop the run."""
        if run.brief.album is None:
            raise ApplicationError(
                code="STAGE_KIND_UNSUPPORTED",
                message="the engrave stage is for an album",
                http_status=422,
            )
        songs = self._tracklists.parse(await self._read(run, "tracklist.md")).songs
        stored = set(await asyncio.to_thread(self._artifacts.names, run.run_id))
        pending: dict[int, Score] = {}
        for plan in songs:
            if f"sheets/song_{plan.number:02d}.pdf" not in stored:
                text = await self._read(run, f"score/song_{plan.number:02d}.json")
                pending[plan.number] = self._scores.loads(text)
        for plan in songs:
            if plan.number in pending:
                await self._engrave(run, plan.number, pending[plan.number], stored)
        if self.SONGBOOK not in stored:
            book = [
                (plan.title, await self._bytes(run, f"sheets/song_{plan.number:02d}.pdf"))
                for plan in songs
            ]
            await self._put(run, self.SONGBOOK, await asyncio.to_thread(self._binder.bind, book))
        return StageReport()

    async def _engrave(self, run: BookRun, number: int, score: Score, stored: set[str]) -> None:
        """One song's source, preview and PDF, the PDF last, each kept unless an earlier run stored it."""
        name = f"sheets/song_{number:02d}"
        source = self._source.write(score)
        result = await asyncio.to_thread(self._engraver.engrave, source)
        if result.status != 0:
            raise ApplicationError(
                code="STAGE_OUTPUT_INVALID",
                message=f"LilyPond could not engrave song {number}:\n{result.log[-self.LOG_CHARACTERS :]}",
                http_status=422,
            )
        for suffix, data in (
            (".ly", source.encode("utf-8")),
            (".svg", result.svg),
            (".pdf", result.pdf),
        ):
            if name + suffix not in stored:
                await self._put(run, name + suffix, data)

    async def _bytes(self, run: BookRun, name: str) -> bytes:
        data = await asyncio.to_thread(self._artifacts.get, run.run_id, name)
        if data is None:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {run.stage!r} needs {name}, which this run has not stored",
                http_status=409,
            )
        return data

    async def _read(self, run: BookRun, name: str) -> str:
        return (await self._bytes(run, name)).decode("utf-8")

    async def _put(self, run: BookRun, name: str, data: bytes) -> None:
        await asyncio.to_thread(self._artifacts.put, run.run_id, name, data)
