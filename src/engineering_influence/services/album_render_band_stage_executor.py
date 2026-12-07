# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The render_band stage of an album: each part of the band becomes a WAV stem, so the mix can balance them."""

import asyncio
import re
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.accompaniment_renderer_interface import (
    AccompanimentRendererInterface,
)
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.stage_executor_interface import StageExecutorInterface
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.stage_report import StageReport
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.tracklist_parser_interface import (
    TracklistParserInterface,
)


class AlbumRenderBandStageExecutor(StageExecutorInterface):
    """Each part file the arrange stage stored, ``midi/song_NN_band_<part>.mid``, is rendered to
    ``stems/song_NN/<part>.wav``. Nothing is drafted and nothing is spent: FluidSynth is local CPU. It reads the part
    files, not the score: they are a pure function of the score and the genre, and a part list taken from the score would
    have to repeat the arranger's decisions.

    **A part the synthesizer rejects stops the stage**, naming the song and the part and quoting the log's tail; the
    stems already rendered are kept, and a resume renders only the rest. Every part is read before any is rendered, so a
    song that was not arranged stops the stage before FluidSynth runs at all.
    """

    STAGE: ClassVar[str] = AlbumRecipes.RENDER_BAND_STAGE
    PART: ClassVar[re.Pattern[str]] = re.compile(r"midi/song_(\d+)_band_([a-z0-9_]+)\.mid")
    LOG_CHARACTERS: ClassVar[int] = 1_500

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        tracklists: TracklistParserInterface,
        renderer: AccompanimentRendererInterface,
    ) -> None:
        """Read the run's artifacts and render the parts with `renderer`."""
        self._artifacts = artifacts
        self._tracklists = tracklists
        self._renderer = renderer

    async def execute(self, run: BookRun, attempt: int) -> StageReport:
        """Render the parts whose stem is not stored yet, or raise to stop the run."""
        if run.brief.album is None:
            raise ApplicationError(
                code="STAGE_KIND_UNSUPPORTED",
                message="the render_band stage is for an album",
                http_status=422,
            )
        songs = self._tracklists.parse(
            (await self._bytes(run, "tracklist.md")).decode("utf-8")
        ).songs
        stored = set(await asyncio.to_thread(self._artifacts.names, run.run_id))
        pending: list[tuple[int, str, bytes]] = []
        for plan in songs:
            await self._bytes(run, f"midi/song_{plan.number:02d}_band.mid")  # arranged, or stop
            for part in self._parts(stored, plan.number):
                if f"stems/song_{plan.number:02d}/{part}.wav" not in stored:
                    midi = await self._bytes(run, f"midi/song_{plan.number:02d}_band_{part}.mid")
                    pending.append((plan.number, part, midi))
        for number, part, midi in pending:
            result = await asyncio.to_thread(self._renderer.render, midi)
            if result.status != 0:
                raise ApplicationError(
                    code="STAGE_OUTPUT_INVALID",
                    message=f"FluidSynth could not render the {part} of song {number}:\n{result.log[-self.LOG_CHARACTERS :]}",
                    http_status=422,
                )
            await asyncio.to_thread(
                self._artifacts.put, run.run_id, f"stems/song_{number:02d}/{part}.wav", result.wav
            )
        return StageReport()

    def _parts(self, stored: set[str], number: int) -> list[str]:
        """The parts the arrange stage stored for the song, in name order."""
        found = (self.PART.fullmatch(name) for name in stored)
        return sorted(m[2] for m in found if m is not None and int(m[1]) == number)

    async def _bytes(self, run: BookRun, name: str) -> bytes:
        data = await asyncio.to_thread(self._artifacts.get, run.run_id, name)
        if data is None:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {run.stage!r} needs {name}, which this run has not stored",
                http_status=409,
            )
        return data
