# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The master stage of an album: each mix is set to streaming loudness and checked against the mastering gate."""

import asyncio
import json
from typing import Any, ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.audio_inspector_interface import AudioInspectorInterface
from engineering_influence.interfaces.loudness_meter_interface import LoudnessMeterInterface
from engineering_influence.interfaces.mix_master_interface import MixMasterInterface
from engineering_influence.interfaces.stage_executor_interface import StageExecutorInterface
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.music.audio_facts import AudioFacts
from engineering_influence.models.music.loudness_measurement import LoudnessMeasurement
from engineering_influence.models.quality_issue import QualityIssue
from engineering_influence.models.stage_report import StageReport
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.mastering_gate_interface import (
    MasteringGateInterface,
)
from engineering_influence.services.interfaces.tracklist_parser_interface import (
    TracklistParserInterface,
)


class AlbumMasterStageExecutor(StageExecutorInterface):
    """Each mix is measured, raised by the gain that takes its integrated loudness to the target, limited under the
    true-peak ceiling and measured again. If a limiter that bit left it more than 0.3 LU off, the missing gain is added
    once more. The result is a 24-bit 44.1 kHz ``masters/song_NN.wav`` with a ``qc/master_NN.json`` beside it.

    **A blocking issue stops the stage** and names the song and every problem; nothing of that song is stored, and the
    songs already mastered are kept. Warnings are recorded in the song's QC file and do not stop it. The master is stored
    last, so it marks the song done. When every song has a master, ``qc/master_album.json`` records how the loudness
    sits across the album.

    The master does not compress: it is a gain and a limiter that only touches peaks, so a mix that is already loud and
    dense comes out over-compressed, and the gate says so as a warning, not as a repair.
    """

    STAGE: ClassVar[str] = AlbumRecipes.MASTER_STAGE
    ALBUM: ClassVar[str] = "qc/master_album.json"
    GAIN_RANGE: ClassVar[tuple[float, float]] = (-30.0, 24.0)
    CLOSE_ENOUGH: ClassVar[float] = 0.3

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        tracklists: TracklistParserInterface,
        mixer: MixMasterInterface,
        meter: LoudnessMeterInterface,
        inspector: AudioInspectorInterface,
        gate: MasteringGateInterface,
    ) -> None:
        """Read the run's artifacts, master with `mixer`, measure with `meter` and `inspector`, and judge with `gate`."""
        self._artifacts = artifacts
        self._tracklists = tracklists
        self._mixer = mixer
        self._meter = meter
        self._inspector = inspector
        self._gate = gate

    async def execute(self, run: BookRun, attempt: int) -> StageReport:
        """Master the songs with no master yet, or raise to stop the run."""
        if run.brief.album is None:
            raise ApplicationError(
                code="STAGE_KIND_UNSUPPORTED",
                message="the master stage is for an album",
                http_status=422,
            )
        numbers = [
            p.number
            for p in self._tracklists.parse(
                (await self._bytes(run, "tracklist.md")).decode("utf-8")
            ).songs
        ]
        stored = set(await asyncio.to_thread(self._artifacts.names, run.run_id))
        pending = [n for n in numbers if f"masters/song_{n:02d}.wav" not in stored]
        if pending:
            await asyncio.to_thread(self._mixer.locate)
        for number in pending:
            mix = await self._bytes(run, f"mix/song_{number:02d}.wav")
            await asyncio.to_thread(self._master, run, number, mix, stored)
        if self.ALBUM not in stored:
            await self._album(run, numbers)
        return StageReport()

    def _master(self, run: BookRun, number: int, mix: bytes, stored: set[str]) -> None:
        """Master one song and store its record, then the master; raise when the gate blocks it."""
        before = self._inspect(number, mix)
        self._stop(number, self._gate.mix(before))
        heard = self._measure(number, mix)
        gain = self._clamp(self._gate.target_lufs() - heard.integrated)
        for _ in range(2):
            result = self._mixer.master(mix, gain, self._gate.true_peak_limit())
            if result.status != 0:
                raise ApplicationError(
                    code="STAGE_OUTPUT_INVALID",
                    message=f"ffmpeg could not master song {number}:\n{result.log[-1_500:]}",
                    http_status=422,
                )
            facts, loudness = self._inspect(number, result.wav), self._measure(number, result.wav)
            off = self._gate.target_lufs() - loudness.integrated
            if abs(off) <= self.CLOSE_ENOUGH:
                break
            gain = self._clamp(gain + off)
        issues = self._gate.master(facts, loudness)
        self._stop(number, issues)
        name = f"qc/master_{number:02d}.json"
        if name not in stored:
            self._artifacts.put(
                run.run_id, name, self._record(number, gain, facts, loudness, issues)
            )
        self._artifacts.put(run.run_id, f"masters/song_{number:02d}.wav", result.wav)

    async def _album(self, run: BookRun, numbers: list[int]) -> None:
        """Store how the loudness sits across the album, from the songs' own records."""
        integrated: list[float] = []
        for number in numbers:
            record = json.loads(await self._bytes(run, f"qc/master_{number:02d}.json"))
            integrated.append(float(record["integrated"]))
        issues = self._gate.album(integrated)
        document: dict[str, Any] = {
            "integrated": integrated,
            "spread": round(max(integrated) - min(integrated), 2),
            "warnings": [{"code": i.code, "detail": i.detail} for i in issues],
        }
        await asyncio.to_thread(
            self._artifacts.put,
            run.run_id,
            self.ALBUM,
            json.dumps(document, indent=2).encode("utf-8"),
        )

    def _inspect(self, number: int, wav: bytes) -> AudioFacts:
        try:
            return self._inspector.inspect(wav)
        except ApplicationError as error:
            raise ApplicationError(
                code="STAGE_OUTPUT_INVALID",
                message=f"song {number}: {error.message}",
                http_status=422,
            ) from error

    def _measure(self, number: int, wav: bytes) -> LoudnessMeasurement:
        try:
            return self._meter.measure(wav)
        except ApplicationError as error:
            raise ApplicationError(
                code="STAGE_OUTPUT_INVALID",
                message=f"song {number}: {error.message}",
                http_status=422,
            ) from error

    def _clamp(self, gain: float) -> float:
        low, high = self.GAIN_RANGE
        return min(high, max(low, gain))

    @staticmethod
    def _stop(number: int, issues: tuple[QualityIssue, ...]) -> None:
        blocking = [i for i in issues if i.blocking]
        if blocking:
            lines = "\n".join(f"- {i.code}: {i.detail}" for i in blocking)
            raise ApplicationError(
                code="STAGE_OUTPUT_INVALID",
                message=f"song {number} cannot be mastered:\n{lines}",
                http_status=422,
            )

    @staticmethod
    def _record(
        number: int,
        gain: float,
        facts: AudioFacts,
        loudness: LoudnessMeasurement,
        issues: tuple[QualityIssue, ...],
    ) -> bytes:
        document: dict[str, Any] = {
            "song": number,
            "gain_db": round(gain, 2),
            "seconds": round(facts.seconds, 3),
            "integrated": loudness.integrated,
            "true_peak": loudness.true_peak,
            "short_term_max": loudness.short_term_max,
            "warnings": [{"code": i.code, "detail": i.detail} for i in issues],
        }
        return json.dumps(document, indent=2).encode("utf-8")

    async def _bytes(self, run: BookRun, name: str) -> bytes:
        data = await asyncio.to_thread(self._artifacts.get, run.run_id, name)
        if data is None:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {run.stage!r} needs {name}, which this run has not stored",
                http_status=409,
            )
        return data
