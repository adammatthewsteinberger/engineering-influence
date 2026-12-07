# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Encodes a master as FLAC, as a dithered 16-bit WAV and as an MP3 preview, with ffmpeg."""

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
from engineering_influence.interfaces.release_encoder_interface import ReleaseEncoderInterface
from engineering_influence.models.tool_limits import ToolLimits


class FfmpegReleaseEncoder(ReleaseEncoderInterface):
    """ffmpeg is run as a subprocess, never imported. FLAC keeps the master's 24 bits. The 16-bit WAV is dithered with
    high-passed triangular noise, so the quiet end of a fade is not left as the harsh distortion plain truncation makes.
    The preview is thirty seconds from the thirtieth, a second faded in and out, at 192 kbps. Tags are the ones the
    caller gives, and nothing else of the source is carried over.

    A run that fails is raised as ``STAGE_OUTPUT_INVALID`` with the log's tail: the stage that asked knows the song.
    """

    LIMITS: ClassVar[ToolLimits] = ToolLimits(
        timeout_seconds=900.0, max_memory_bytes=2 * 2**30, max_disk_bytes=2**30
    )
    LOG_LINES: ClassVar[int] = 20
    PREVIEW_START: ClassVar[int] = 30
    PREVIEW_SECONDS: ClassVar[int] = 30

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

    def flac(self, wav: bytes, tags: Mapping[str, str]) -> bytes:
        """The master as FLAC."""
        return self._encode(wav, ["-c:a", "flac", *self._tags(tags)], "flac")

    def wav16(self, wav: bytes) -> bytes:
        """The master as a 16-bit WAV, dithered."""
        arguments = ["-af", "aresample=osf=s16:dither_method=triangular_hp", "-c:a", "pcm_s16le"]
        return self._encode(wav, arguments, "wav")

    def preview(self, wav: bytes, tags: Mapping[str, str]) -> bytes:
        """Thirty seconds of the master as an MP3."""
        # The cut is part of the filter chain: -ss and -t after -i trim after the filters, so the fade-out would
        # land at second 29 of the song and silence everything the trim then keeps.
        chain = (
            f"atrim=start={self.PREVIEW_START}:duration={self.PREVIEW_SECONDS},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d=1,afade=t=out:st={self.PREVIEW_SECONDS - 1}:d=1"
        )
        arguments = ["-af", chain, "-c:a", "libmp3lame", "-b:a", "192k", *self._tags(tags)]
        return self._encode(wav, arguments, "mp3")

    @staticmethod
    def _tags(tags: Mapping[str, str]) -> list[str]:
        out: list[str] = []
        for name, value in tags.items():
            out += ["-metadata", f"{name}={value}"]
        return out

    def _encode(self, wav: bytes, arguments: list[str], suffix: str) -> bytes:
        executable = self.locate()
        with tempfile.TemporaryDirectory(prefix="release-") as scratch:
            workdir = Path(scratch)
            (workdir / "in.wav").write_bytes(wav)
            target = f"out.{suffix}"
            # A fixed argument list and no shell; the tag values are arguments of -metadata, never a command.
            command = [executable, "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]
            command += ["-f", "wav", "-i", "in.wav", "-map_metadata", "-1", *arguments]
            command += ["-fflags", "+bitexact", target]
            try:
                status, stdout, stderr = self._runner.run(
                    command,
                    self._limits,
                    cwd=workdir,
                    env=ToolEnvironment(self._environ).build(),
                    watch=workdir,
                )
            except (BookBuildError, OSError, ValueError) as error:
                status, stdout, stderr = 1, "", str(error)
            log = "\n".join((stdout + stderr).splitlines()[-self.LOG_LINES :])
            out = workdir / target
            data = out.read_bytes() if status == 0 and out.exists() else b""
        if not data:
            raise ApplicationError(
                code="STAGE_OUTPUT_INVALID",
                message=f"ffmpeg could not make the {suffix} (status {status or 1}):\n{log}",
                http_status=422,
            )
        return data
