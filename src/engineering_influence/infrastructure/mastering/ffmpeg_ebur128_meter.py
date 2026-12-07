# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Measures a recording's loudness with ffmpeg's ebur128 filter."""

import re
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.errors.typesetting.book_build_error import BookBuildError
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.infrastructure.typesetting.tool_environment import ToolEnvironment
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.interfaces.loudness_meter_interface import LoudnessMeterInterface
from engineering_influence.models.music.loudness_measurement import LoudnessMeasurement
from engineering_influence.models.tool_limits import ToolLimits


class FfmpegEbur128Meter(LoudnessMeterInterface):
    """ffmpeg is run as a subprocess, never imported. ``ebur128=peak=true`` measures integrated loudness (ITU-R BS.1770,
    gated) and the true peak, and logs the short-term loudness every tenth of a second; the highest of those is the
    short-term maximum. The numbers are read from the log, so a ffmpeg whose log reads differently is a failed
    measurement, never a made-up one.

    A recording under the meter's gate has no loudness (ffmpeg prints ``-70.0`` for the integrated loudness, and ``-inf`` for the peak of digital silence): that is a failed measurement too, and the message says so.
    """

    LIMITS: ClassVar[ToolLimits] = ToolLimits(
        timeout_seconds=600.0, max_memory_bytes=2 * 2**30, max_disk_bytes=2**30
    )
    LOG_CHARACTERS: ClassVar[int] = 1_500
    INTEGRATED: ClassVar[re.Pattern[str]] = re.compile(r"^\s*I:\s*(\S+)\s+LUFS", re.MULTILINE)
    PEAK: ClassVar[re.Pattern[str]] = re.compile(r"^\s*Peak:\s*(\S+)\s+dBFS", re.MULTILINE)
    FLOOR: ClassVar[float] = -70.0  # what ffmpeg prints when every block is under its absolute gate
    SHORT_TERM: ClassVar[re.Pattern[str]] = re.compile(r"\bS:\s*(\S+)")

    def __init__(
        self,
        runner: ProcessRunnerInterface,
        finder: ExecutableFinderInterface,
        command: str = "ffmpeg",
        limits: ToolLimits | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        """Remember the runner, the finder of `command`, the limits and the environment the tool gets."""
        self._runner = runner
        self._finder = finder
        self._command = command
        self._limits = limits or self.LIMITS
        self._environ = environ

    def measure(self, wav: bytes) -> LoudnessMeasurement:
        """The loudness of the WAV, or STAGE_OUTPUT_INVALID quoting ffmpeg's log."""
        executable = self._finder.find(self._command)
        if executable is None:
            raise ApplicationError(
                code="MASTERING_NOT_CONFIGURED",
                message=f"ffmpeg ({self._command!r}) is not installed: install it (brew install ffmpeg, apt install ffmpeg), "
                "pip install 'engineering-influence[audiobook]' for a bundled one, or set EI_FFMPEG to its path",
                http_status=500,
            )
        with tempfile.TemporaryDirectory(prefix="meter-") as scratch:
            workdir = Path(scratch)
            (workdir / "in.wav").write_bytes(wav)
            command = [
                executable, "-nostdin", "-hide_banner", "-nostats", "-f", "wav", "-i", "in.wav",
                "-af", "ebur128=peak=true", "-f", "null", "-",
            ]  # fmt: skip
            try:
                status, stdout, stderr = self._runner.run(
                    command,
                    self._limits,
                    cwd=workdir,
                    env=ToolEnvironment(self._environ).build(),
                    watch=workdir,
                )
            except (
                BookBuildError,
                OSError,
                ValueError,
            ) as error:  # ValueError: output that is not UTF-8
                status, stdout, stderr = 1, "", str(error)
        log = stdout + stderr
        if status == 0:
            try:
                return self._read(log)
            except ValueError as error:
                log += f"\n({error})"
        raise ApplicationError(
            code="STAGE_OUTPUT_INVALID",
            message=f"ffmpeg could not measure the loudness (status {status}):\n{log[-self.LOG_CHARACTERS :]}",
            http_status=422,
        )

    @classmethod
    def _read(cls, log: str) -> LoudnessMeasurement:
        frames, found, summary = log.partition("Summary:")
        integrated, peak = cls.INTEGRATED.search(summary), cls.PEAK.search(summary)
        if not found or integrated is None or peak is None:
            raise ValueError("the log has no summary of loudness and peak")
        shorts = [float(v) for v in cls.SHORT_TERM.findall(frames) if v not in ("nan", "-nan")]
        finite = [s for s in shorts if abs(s) != float("inf")]
        if not finite:
            raise ValueError("the log has no short-term loudness")
        try:
            if float(integrated[1]) <= cls.FLOOR:
                raise ValueError("the integrated loudness is at the meter's floor")
            return LoudnessMeasurement(float(integrated[1]), float(peak[1]), max(finite))
        except ValueError as error:
            raise ValueError("the recording is silent, so it has no loudness") from error
