# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The polish_vocals stage of an album: each sung guide is re-rendered for polish, and kept only if it passes the checks."""

import asyncio
import json
import math
from hashlib import sha256
from typing import Any, ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.errors.spend_consent_needed_error import SpendConsentNeededError
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.genre_profile_library_interface import (
    GenreProfileLibraryInterface,
)
from engineering_influence.interfaces.stage_executor_interface import StageExecutorInterface
from engineering_influence.interfaces.vocal_measurer_interface import VocalMeasurerInterface
from engineering_influence.interfaces.vocal_polish_interface import VocalPolishInterface
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.music.score import Score
from engineering_influence.models.stage_report import StageReport
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.score_json_interface import ScoreJsonInterface
from engineering_influence.services.interfaces.tracklist_parser_interface import (
    TracklistParserInterface,
)
from engineering_influence.services.interfaces.vocal_gate_interface import VocalGateInterface


class AlbumPolishVocalsStageExecutor(StageExecutorInterface):
    """Each song gets ``qc/polish_NN.json``, stored last, which marks it done and says whether the polished take replaced the
    guide and, when it did not, why. A take that passes the checks is stored as ``stems/song_NN/vocal_polished.wav``;
    otherwise the guide, ``vocal.wav``, is the vocal the mix uses (the record, not the file, says which: a run that stopped after storing a take and before the record judges that take again on a resume). **Losing the polish costs realism, not correctness**, so
    a polish engine that fails, or checks that cannot run, keep the guide and say so in the record; they do not stop the run.

    Without a polish engine (``polisher`` is None) every song keeps its guide and nothing is spent. With one, the tools are
    located first, so a missing one stops the stage before anything is read or priced, and the seconds still to polish are
    priced; if they do not fit the run's budget the stage stops with SpendConsentNeededError before the first song, as
    the sing stage does. Every guide and score is read before anything is priced.
    """

    STAGE: ClassVar[str] = AlbumRecipes.POLISH_VOCALS_STAGE
    LOG_CHARACTERS: ClassVar[int] = 500

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        tracklists: TracklistParserInterface,
        scores: ScoreJsonInterface,
        genres: GenreProfileLibraryInterface,
        gate: VocalGateInterface,
        polisher: VocalPolishInterface | None,
        measurer: VocalMeasurerInterface | None,
        micro_usd_per_second: int = 0,
    ) -> None:
        """Read the run's artifacts, judge takes with `gate`, polish with `polisher` and measure with `measurer`, at the price per second."""
        self._artifacts = artifacts
        self._tracklists = tracklists
        self._scores = scores
        self._genres = genres
        self._gate = gate
        self._polisher = polisher
        self._measurer = measurer
        self._price = micro_usd_per_second

    async def execute(self, run: BookRun, attempt: int) -> StageReport:
        """Polish the songs with no record yet, or raise to stop the run."""
        album = run.brief.album
        if album is None:
            raise ApplicationError(
                code="STAGE_KIND_UNSUPPORTED",
                message="the polish_vocals stage is for an album",
                http_status=422,
            )
        songs = self._tracklists.parse(
            (await self._read(run, "tracklist.md")).decode("utf-8")
        ).songs
        stored = set(await asyncio.to_thread(self._artifacts.names, run.run_id))
        pending = [p.number for p in songs if f"qc/polish_{p.number:02d}.json" not in stored]
        if self._polisher is None or self._measurer is None:
            for number in pending:
                reason = "polishing is not set up (EI_VOCAL_POLISH), so the guide is the vocal"
                await self._record(run, number, {"polished": False, "reasons": [reason]})
            return StageReport()
        if not pending:
            return StageReport()
        await asyncio.to_thread(self._polisher.locate)
        await asyncio.to_thread(self._measurer.locate)
        style = self._genres.get(album.genre).title
        work: list[tuple[int, Score, bytes]] = []
        for number in pending:
            guide = await self._read(run, f"stems/song_{number:02d}/vocal.wav")
            text = (await self._read(run, f"score/song_{number:02d}.json")).decode("utf-8")
            work.append((number, self._scores.loads(text), guide))
        cost = math.ceil(sum(score.seconds for _, score, _ in work) * self._price)
        remaining = run.budget.remaining()
        if cost > remaining:
            raise SpendConsentNeededError(cost - remaining)
        for number, score, guide in work:
            await self._polish(run, (number, score, guide), style, (self._polisher, self._measurer))
        return StageReport()

    async def _polish(
        self,
        run: BookRun,
        song: tuple[int, Score, bytes],
        style: str,
        tools: tuple[VocalPolishInterface, VocalMeasurerInterface],
    ) -> None:
        """Polish one song and store the take if it passes, then the record."""
        number, score, guide = song
        polisher, measurer = tools
        seed = int.from_bytes(sha256(f"{run.run_id}:{number}:polish".encode()).digest()[:4], "big")
        name = f"stems/song_{number:02d}/vocal_polished.wav"
        # a run that stopped after storing the take and before the record is judged on the take it stored, not polished again
        kept = await asyncio.to_thread(self._artifacts.get, run.run_id, name)
        wav = kept
        if wav is None:
            lyric = self._gate.lyric(score)
            take = await asyncio.to_thread(polisher.polish, guide, lyric, style, seed)
            if take.status != 0:
                log = take.log[-self.LOG_CHARACTERS :]
                await self._record(
                    run,
                    number,
                    {"polished": False, "reasons": [f"the polish engine failed: {log}"]},
                )
                return
            wav = take.wav
        try:
            before = await asyncio.to_thread(measurer.measure, guide)
            after = await asyncio.to_thread(measurer.measure, wav)
        except ApplicationError as error:
            reason = f"the checks could not run, so the guide is kept: {error.message[-self.LOG_CHARACTERS :]}"
            await self._record(run, number, {"polished": False, "reasons": [reason]})
            return
        verdict = self._gate.judge(score, before, after)
        if verdict.passed and kept is None:
            await self._put(run, name, wav)
        await self._record(
            run,
            number,
            {
                "polished": verdict.passed,
                "reasons": list(verdict.reasons),
                "within_cents": verdict.within_cents,
                "word_error_rate": verdict.word_error_rate,
                "voice_drift": verdict.voice_drift,
                "seed": seed,
            },
        )

    async def _record(self, run: BookRun, number: int, fields: dict[str, Any]) -> None:
        document = {"song": number, **fields}
        await self._put(
            run, f"qc/polish_{number:02d}.json", json.dumps(document, indent=2).encode("utf-8")
        )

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
