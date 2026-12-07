# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The sing stage of an album: each stored score is sung, by the voice the cast stage gave the song."""

import asyncio
import json
import math
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.errors.spend_consent_needed_error import SpendConsentNeededError
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.singer_interface import SingerInterface
from engineering_influence.interfaces.stage_executor_interface import StageExecutorInterface
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.voice import Voice
from engineering_influence.models.stage_report import StageReport
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.diff_singer_script_interface import (
    DiffSingerScriptInterface,
)
from engineering_influence.services.interfaces.score_json_interface import ScoreJsonInterface
from engineering_influence.services.interfaces.tracklist_parser_interface import (
    TracklistParserInterface,
)


class AlbumSingStageExecutor(StageExecutorInterface):
    """Each song with no ``stems/song_NN/vocal.wav`` yet is written as a ``.ds`` script (stored as ``ds/song_NN.ds``),
    sung by its cast voice (DiffSinger first predicts the lengths and the pitch from the script), and stored as the WAV with ``qc/vocal_NN.json``, which records the voice and how long the
    singing ran against the score. The WAV is stored last, so it marks the song as done.

    Singing is the first stage of an album that can cost money. ``micro_usd_per_second`` (0 for a local engine) prices the
    seconds still to sing, and when they do not fit the run's budget the stage stops with SpendConsentNeededError, before
    the first song is sung, so the run waits for the maintainer's consent instead of spending past the cap. Every score and
    voice is read and every script written before anything is priced (and every voice's models are checked as installed), so a song that cannot be sung stops the stage at no cost.

    **A song the engine rejects stops the stage**, naming the song and quoting the log's tail; the songs already sung are kept.
    """

    STAGE: ClassVar[str] = AlbumRecipes.SING_STAGE
    LOG_CHARACTERS: ClassVar[int] = 1_500

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        tracklists: TracklistParserInterface,
        scores: ScoreJsonInterface,
        script: DiffSingerScriptInterface,
        singer: SingerInterface,
        micro_usd_per_second: int = 0,
    ) -> None:
        """Read the run's artifacts, write the scripts with `script`, sing with `singer` at the price per second."""
        self._artifacts = artifacts
        self._tracklists = tracklists
        self._scores = scores
        self._script = script
        self._singer = singer
        self._price = micro_usd_per_second

    async def execute(self, run: BookRun, attempt: int) -> StageReport:
        """Sing the songs whose vocal is not stored yet, or raise to stop the run."""
        if run.brief.album is None:
            raise ApplicationError(
                code="STAGE_KIND_UNSUPPORTED",
                message="the sing stage is for an album",
                http_status=422,
            )
        songs = self._tracklists.parse(
            (await self._read(run, "tracklist.md")).decode("utf-8")
        ).songs
        stored = set(await asyncio.to_thread(self._artifacts.names, run.run_id))
        pending = [p.number for p in songs if f"stems/song_{p.number:02d}/vocal.wav" not in stored]
        if not pending:
            return StageReport()
        cast = self._cast((await self._read(run, "cast.json")).decode("utf-8"))
        work: list[tuple[int, Score, Voice, str]] = []
        for number in pending:
            score = self._scores.loads(
                (await self._read(run, f"score/song_{number:02d}.json")).decode("utf-8")
            )
            work.append((number, score, self._voice(number, cast), self._write(number, score)))
        for _, _, voice, _ in work:
            self._singer.require(voice)
        cost = math.ceil(sum(score.seconds for _, score, _, _ in work) * self._price)
        remaining = run.budget.remaining()
        if cost > remaining:
            raise SpendConsentNeededError(cost - remaining)
        for number, score, voice, script in work:
            name = f"song_{number:02d}"
            if f"ds/{name}.ds" not in stored:
                await self._put(run, f"ds/{name}.ds", script.encode("utf-8"))
            result = await asyncio.to_thread(self._singer.sing, script, voice)
            if result.status != 0:
                raise ApplicationError(
                    code="STAGE_OUTPUT_INVALID",
                    message=f"the singer could not sing song {number} as {voice.id}:\n{result.log[-self.LOG_CHARACTERS :]}",
                    http_status=422,
                )
            check = {
                "song": number,
                "voice": voice.id,
                "score_seconds": round(score.seconds, 3),
                "sung_seconds": round(result.seconds, 3),
            }
            await self._put(
                run, f"qc/vocal_{number:02d}.json", json.dumps(check, indent=2).encode("utf-8")
            )
            await self._put(run, f"stems/{name}/vocal.wav", result.wav)
        return StageReport()

    def _write(self, number: int, score: Score) -> str:
        """The song's script, or a stop that names the song when a word cannot be sung."""
        try:
            return self._script.write(score)
        except ApplicationError as error:
            raise ApplicationError(
                code="SCORE_UNWRITABLE",
                message=f"song {number} cannot be sung: {error.message}",
                http_status=422,
            ) from error

    @staticmethod
    def _cast(text: str) -> dict[int, str]:
        """The voice of each song, or a stop when cast.json is not the cast stage's document."""
        try:
            return {int(e["song"]): str(e["voice"]) for e in json.loads(text)["voices"]}
        except (ValueError, KeyError, TypeError) as error:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message="stage 'sing' cannot read cast.json: it is not a list of songs and their voices",
                http_status=409,
            ) from error

    @staticmethod
    def _voice(number: int, cast: dict[int, str]) -> Voice:
        bank, _, mode = str(cast.get(number, "")).partition(":")
        if not bank or not mode:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage 'sing' needs a voice for song {number} in cast.json, which has none",
                http_status=409,
            )
        return Voice(bank, mode)

    async def _read(self, run: BookRun, name: str) -> bytes:
        data = await asyncio.to_thread(self._artifacts.get, run.run_id, name)
        if data is None:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {run.stage!r} needs {name}, which this run has not stored",
                http_status=409,
            )
        return data

    async def _put(self, run: BookRun, name: str, data: bytes) -> None:
        await asyncio.to_thread(self._artifacts.put, run.run_id, name, data)
