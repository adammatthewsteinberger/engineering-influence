# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Sums stems into a mix and sets its level for streaming, with ffmpeg."""

import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.errors.typesetting.book_build_error import BookBuildError
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.infrastructure.typesetting.tool_environment import ToolEnvironment
from engineering_influence.interfaces.audio_inspector_interface import AudioInspectorInterface
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.interfaces.mix_master_interface import MixMasterInterface
from engineering_influence.models.music.mix_stem import MixStem
from engineering_influence.models.music.rendered_audio import RenderedAudio
from engineering_influence.models.tool_limits import ToolLimits


class FfmpegMixMaster(MixMasterInterface):
    """ffmpeg is run as a subprocess, never imported. A mix puts every stem at 44.1 kHz stereo (a mono voice is placed in
    the centre), applies its gain, cuts it to the song's length (a shorter one is padded with silence, so the mix is never shorter than the song), sums them without the normalising ``amix`` does by default
    (``normalize=0``, which needs ffmpeg 4.4 or newer) and fades the last quarter second out. It is kept as 32-bit
    floating point, because the sum of stems may pass full scale and must not be clipped before the level is set.

    Mastering raises the mix by a gain the stage chose and runs a look-ahead limiter set ``HEADROOM`` dB under the true-peak
    ceiling, at four times the sample rate, because a limiter bounds the samples it sees, and a true peak between two
    samples can sit above both. It writes a
    24-bit 44.1 kHz stereo WAV. A gentle limiter, not a compressor: the dynamics of the song are left as they are.

    A run that fails, or leaves no readable WAV, is returned with its status and the log's tail, not raised: the stage
    decides what a failure means. A missing ffmpeg is raised, before anything runs.
    """

    LIMITS: ClassVar[ToolLimits] = ToolLimits(
        timeout_seconds=1800.0, max_memory_bytes=4 * 2**30, max_disk_bytes=4 * 2**30
    )
    SAMPLE_RATE: ClassVar[int] = 44_100
    OVERSAMPLE: ClassVar[int] = 4
    FADE_SECONDS: ClassVar[float] = 0.25
    HEADROOM: ClassVar[float] = 1.5
    LOG_LINES: ClassVar[int] = 20

    def __init__(
        self,
        runner: ProcessRunnerInterface,
        finder: ExecutableFinderInterface,
        inspector: AudioInspectorInterface,
        command: str = "ffmpeg",
        limits: ToolLimits | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        """Remember the runner, the finder of `command`, the inspector that reads a result's length, the limits and the environment."""
        self._runner = runner
        self._finder = finder
        self._inspector = inspector
        self._command = command
        self._limits = limits or self.LIMITS
        self._environ = environ

    def locate(self) -> str:
        """The path of ffmpeg, or MASTERING_NOT_CONFIGURED."""
        found = self._finder.find(self._command)
        if found is None:
            raise ApplicationError(
                code="MASTERING_NOT_CONFIGURED",
                message=f"ffmpeg ({self._command!r}) is not installed: install it (brew install ffmpeg, apt install ffmpeg), "
                "pip install 'engineering-influence[audiobook]' for a bundled one, or set EI_FFMPEG to its path",
                http_status=500,
            )
        return found

    def mix(self, stems: Sequence[MixStem], seconds: float) -> RenderedAudio:
        """The stems summed and cut to ``seconds``, or the failure with the log's tail."""
        if not stems or not seconds > 0:
            raise ValueError("a mix needs stems and a length above zero")
        fade = min(self.FADE_SECONDS, seconds / 2)
        parts = [
            f"[{n}:a]aresample={self.SAMPLE_RATE},aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"volume={stem.gain_db:.3f}dB,apad=whole_dur={seconds:.6f},atrim=end={seconds:.6f},asetpts=PTS-STARTPTS[a{n}]"
            for n, stem in enumerate(stems)
        ]
        joined = "".join(f"[a{n}]" for n in range(len(stems)))
        parts.append(
            f"{joined}amix=inputs={len(stems)}:normalize=0:duration=longest,"
            f"afade=t=out:st={seconds - fade:.6f}:d={fade:.6f},atrim=end={seconds:.6f}[mix]"
        )
        arguments = ["-filter_complex", ";".join(parts), "-map", "[mix]", "-c:a", "pcm_f32le"]
        return self._run({f"s{n}.wav": stem.wav for n, stem in enumerate(stems)}, arguments)

    def master(self, wav: bytes, gain_db: float, true_peak_limit: float) -> RenderedAudio:
        """The recording at ``gain_db`` more, limited to ``true_peak_limit`` dBTP, or the failure."""
        ceiling = min(1.0, max(0.0625, 10 ** ((true_peak_limit - self.HEADROOM) / 20)))
        # limited at four times the rate, where a peak between two samples is a sample the limiter can see
        chain = (
            f"volume={gain_db:.4f}dB,aresample={self.SAMPLE_RATE * self.OVERSAMPLE},"
            f"alimiter=limit={ceiling:.6f}:attack=5:release=50:level=0,aresample={self.SAMPLE_RATE}"
        )
        arguments = ["-af", chain, "-ar", str(self.SAMPLE_RATE), "-ac", "2", "-c:a", "pcm_s24le"]
        return self._run({"s0.wav": wav}, arguments)

    def _run(self, files: Mapping[str, bytes], arguments: list[str]) -> RenderedAudio:
        executable = self.locate()
        with tempfile.TemporaryDirectory(prefix="mix-") as scratch:
            workdir = Path(scratch)
            for name, data in files.items():
                (workdir / name).write_bytes(data)
            # A fixed argument list and no shell; every file is in the scratch folder and named by this class.
            command = [executable, "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]
            for name in files:
                command += [
                    "-f",
                    "wav",
                    "-i",
                    name,
                ]  # a WAV is read as one, whatever else the bytes look like
            # no tag of a stem (a polish program may write any) is carried into the mix or the master
            command += [*arguments, "-map_metadata", "-1", "-fflags", "+bitexact", "out.wav"]
            try:
                status, stdout, stderr = self._runner.run(
                    command,
                    self._limits,
                    cwd=workdir,
                    env=ToolEnvironment(self._environ).build(),
                    watch=workdir,
                )
            except (BookBuildError, OSError) as error:
                status, stdout, stderr = 1, "", str(error)
            log = "\n".join((stdout + stderr).splitlines()[-self.LOG_LINES :])
            out = workdir / "out.wav"
            data = out.read_bytes() if status == 0 and out.exists() else b""
        if not data:
            return RenderedAudio(status or 1, b"", 0.0, log)
        try:
            seconds = self._inspector.inspect(data).seconds
        except ApplicationError as error:
            return RenderedAudio(1, b"", 0.0, f"{log}\n{error.message}")
        return RenderedAudio(0, data, seconds, log)
