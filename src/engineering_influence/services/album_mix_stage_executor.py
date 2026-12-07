# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The mix stage of an album: the voice and the parts of the band become one recording of each song."""

import asyncio
import json
import re
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.mix_master_interface import MixMasterInterface
from engineering_influence.interfaces.stage_executor_interface import StageExecutorInterface
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.music.mix_stem import MixStem
from engineering_influence.models.stage_report import StageReport
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.mix_levels_interface import MixLevelsInterface
from engineering_influence.services.interfaces.score_json_interface import ScoreJsonInterface
from engineering_influence.services.interfaces.tracklist_parser_interface import (
    TracklistParserInterface,
)


class AlbumMixStageExecutor(StageExecutorInterface):
    """Each song's voice and band stems are summed into ``mix/song_NN.wav``, stored last, which marks the song done.
    Nothing is drafted and nothing is spent: ffmpeg is local CPU.

    **The voice is the polished take only when the record says so.** ``qc/polish_NN.json`` decides, not the existence of
    ``vocal_polished.wav``: a take that failed its checks can still be in the store, and the guide is the vocal then.

    **Every stem is cut to the score's length.** FluidSynth plays on until every voice has died away (a 10.7 s song gave
    a 17.9 s stem), so the sound after the last bar is dropped and the mix ends with a quarter-second fade.
    """

    STAGE: ClassVar[str] = AlbumRecipes.MIX_STAGE
    STEM: ClassVar[re.Pattern[str]] = re.compile(r"stems/song_(\d+)/([a-z0-9_]+)\.wav")
    VOCAL: ClassVar[str] = "vocal"
    POLISHED: ClassVar[str] = "vocal_polished"
    LOG_CHARACTERS: ClassVar[int] = 1_500

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        tracklists: TracklistParserInterface,
        scores: ScoreJsonInterface,
        levels: MixLevelsInterface,
        mixer: MixMasterInterface,
    ) -> None:
        """Read the run's artifacts and mix them with `mixer` at the `levels`."""
        self._artifacts = artifacts
        self._tracklists = tracklists
        self._scores = scores
        self._levels = levels
        self._mixer = mixer

    async def execute(self, run: BookRun, attempt: int) -> StageReport:
        """Mix the songs with no mix yet, or raise to stop the run."""
        if run.brief.album is None:
            raise ApplicationError(
                code="STAGE_KIND_UNSUPPORTED",
                message="the mix stage is for an album",
                http_status=422,
            )
        songs = self._tracklists.parse(
            (await self._bytes(run, "tracklist.md")).decode("utf-8")
        ).songs
        stored = set(await asyncio.to_thread(self._artifacts.names, run.run_id))
        pending = [p.number for p in songs if f"mix/song_{p.number:02d}.wav" not in stored]
        if pending:
            await asyncio.to_thread(self._mixer.locate)
        for number in pending:
            seconds = self._scores.loads(
                (await self._bytes(run, f"score/song_{number:02d}.json")).decode("utf-8")
            ).seconds
            stems = await self._stems(run, stored, number)
            result = await asyncio.to_thread(self._mixer.mix, stems, seconds)
            if result.status != 0:
                raise ApplicationError(
                    code="STAGE_OUTPUT_INVALID",
                    message=f"ffmpeg could not mix song {number}:\n{result.log[-self.LOG_CHARACTERS :]}",
                    http_status=422,
                )
            await asyncio.to_thread(
                self._artifacts.put, run.run_id, f"mix/song_{number:02d}.wav", result.wav
            )
        return StageReport()

    async def _stems(self, run: BookRun, stored: set[str], number: int) -> list[MixStem]:
        """The vocal the polish record chose, then the band's parts in name order, each with its level."""
        record = await self._bytes(run, f"qc/polish_{number:02d}.json")
        try:
            polished = json.loads(record)["polished"] is True
        except (ValueError, KeyError, TypeError) as error:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {run.stage!r} cannot read qc/polish_{number:02d}.json: {error}",
                http_status=409,
            ) from error
        vocal = self.POLISHED if polished else self.VOCAL
        parts = sorted(
            m[2]
            for m in (self.STEM.fullmatch(name) for name in stored)
            if m is not None and int(m[1]) == number and m[2] not in (self.VOCAL, self.POLISHED)
        )
        if not parts:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {run.stage!r} needs the band's stems of song {number}, which this run has not stored",
                http_status=409,
            )
        stems = [
            MixStem(
                self.VOCAL, await self._stem(run, number, vocal), self._levels.gain_db(self.VOCAL)
            )
        ]
        for part in parts:
            stems.append(
                MixStem(part, await self._stem(run, number, part), self._levels.gain_db(part))
            )
        return stems

    async def _stem(self, run: BookRun, number: int, part: str) -> bytes:
        return await self._bytes(run, f"stems/song_{number:02d}/{part}.wav")

    async def _bytes(self, run: BookRun, name: str) -> bytes:
        data = await asyncio.to_thread(self._artifacts.get, run.run_id, name)
        if data is None:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {run.stage!r} needs {name}, which this run has not stored",
                http_status=409,
            )
        return data
