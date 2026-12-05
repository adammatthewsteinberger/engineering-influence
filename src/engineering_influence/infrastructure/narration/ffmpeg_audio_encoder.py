# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Encodes narrated WAV files into retail MP3s and a chaptered M4B with ffmpeg."""

import importlib
import shutil
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from types import ModuleType
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.infrastructure.process.process_runner import ProcessRunner
from engineering_influence.interfaces.audio_encoder_interface import (
    AudioEncoderInterface,
)
from engineering_influence.models.tool_limits import ToolLimits


class FfmpegAudioEncoder(AudioEncoderInterface):
    """The ffmpeg bundled by ``imageio-ffmpeg`` (the ``audiobook`` extra) is preferred; an ``ffmpeg`` on the PATH is the
    fallback. The retail MP3 is 44.1 kHz, 192 kbps constant bitrate, mono, levelled to about -20 LUFS with true peaks
    under -3.5 dB; the M4B is mono AAC at 64 kbps with a chapter mark for each title and the cover attached.

    ``importer`` loads ``imageio_ffmpeg`` and ``which`` finds a PATH tool; a test hands in fakes of both.
    """

    LIMITS: ClassVar[ToolLimits] = ToolLimits(
        timeout_seconds=4 * 3600.0, max_memory_bytes=4 * 2**30, max_disk_bytes=64 * 2**30
    )
    RETAIL: ClassVar[tuple[str, ...]] = (
        "-af",
        "loudnorm=I=-20:TP=-3.5:LRA=9",
        "-ar",
        "44100",
        "-ac",
        "1",
        "-c:a",
        "libmp3lame",
        "-b:a",
        "192k",
    )
    FIX: ClassVar[str] = (
        "install ffmpeg: pip install 'engineering-influence[audiobook]' (it brings a bundled ffmpeg), or put an "
        "ffmpeg on the PATH (brew install ffmpeg)"
    )

    def __init__(
        self,
        runner: ProcessRunnerInterface | None = None,
        importer: Callable[[str], ModuleType] = importlib.import_module,
        which: Callable[[str], str | None] = shutil.which,
    ) -> None:
        """Remember the process runner, the importer and the PATH lookup."""
        self._runner = runner or ProcessRunner()
        self._importer = importer
        self._which = which

    def problem(self) -> str | None:
        """Why there is no ffmpeg to run, with the fix, or None when there is one."""
        return None if self._executable() else f"no ffmpeg was found: {self.FIX}"

    def mp3(
        self, sources: Sequence[Path], target: Path, tags: Mapping[str, str], cover: Path | None
    ) -> None:
        """One retail MP3 from the WAV files, joined in order."""
        command = [*self._input(sources, target), *self._cover(cover)]
        command += [*self.RETAIL, *self._tags(tags), str(target)]
        self._run(command, target)

    def m4b(
        self,
        sources: Sequence[Path],
        chapters: Sequence[tuple[str, float]],
        target: Path,
        tags: Mapping[str, str],
        cover: Path | None,
    ) -> None:
        """One chaptered M4B from the WAV files, joined in order."""
        marks = target.with_suffix(".ffmetadata")
        marks.write_text(self._marks(chapters, tags), encoding="utf-8")
        command = [*self._input(sources, target), "-i", str(marks)]
        if cover is not None:
            command += ["-i", str(cover)]
        command += ["-map", "0:a", "-map_metadata", "1", "-map_chapters", "1"]
        if cover is not None:
            command += ["-map", "2:v", "-c:v", "mjpeg", "-disposition:v", "attached_pic"]
        command += [
            "-c:a",
            "aac",
            "-b:a",
            "64k",
            "-ac",
            "1",
            "-movflags",
            "+faststart",
            str(target),
        ]
        self._run(command, target)

    def _executable(self) -> str | None:
        try:
            bundled: str = self._importer("imageio_ffmpeg").get_ffmpeg_exe()
        except (ModuleNotFoundError, RuntimeError):
            return self._which("ffmpeg")
        return bundled

    @staticmethod
    def _input(sources: Sequence[Path], target: Path) -> list[str]:
        if len(sources) == 1:
            return ["-i", str(sources[0])]
        listing = target.with_suffix(".txt")
        listing.write_text(
            "".join(f"file '{source.resolve()}'\n" for source in sources), encoding="utf-8"
        )
        return ["-f", "concat", "-safe", "0", "-i", str(listing)]

    @staticmethod
    def _cover(cover: Path | None) -> list[str]:
        if cover is None:
            return []
        return [
            "-i",
            str(cover),
            "-map",
            "0:a",
            "-map",
            "1:v",
            "-c:v",
            "mjpeg",
            "-id3v2_version",
            "3",
            "-metadata:s:v",
            "title=Cover",
            "-disposition:v",
            "attached_pic",
        ]

    @staticmethod
    def _tags(tags: Mapping[str, str]) -> list[str]:
        return [item for key, value in tags.items() for item in ("-metadata", f"{key}={value}")]

    @staticmethod
    def _marks(chapters: Sequence[tuple[str, float]], tags: Mapping[str, str]) -> str:
        lines = [";FFMETADATA1", *(f"{key}={value}" for key, value in tags.items())]
        start = 0.0
        for title, seconds in chapters:
            end = start + seconds
            lines += [
                "[CHAPTER]",
                "TIMEBASE=1/1000",
                f"START={int(start * 1000)}",
                f"END={int(end * 1000)}",
                f"title={title}",
            ]
            start = end
        return "\n".join(lines) + "\n"

    def _run(self, arguments: list[str], target: Path) -> None:
        executable = self._executable()
        if executable is None:
            raise self._failed(target, f"no ffmpeg was found: {self.FIX}")
        try:
            status, _, stderr = self._runner.run(
                [executable, "-y", *arguments], self.LIMITS, watch=target.parent
            )
        except RuntimeError as error:
            raise self._failed(target, f"ffmpeg was stopped: {error}") from error
        if status != 0 or not target.is_file():
            raise self._failed(
                target, f"ffmpeg exited with status {status}: {stderr.strip()[-400:]}"
            )

    @staticmethod
    def _failed(target: Path, reason: str) -> ApplicationError:
        return ApplicationError(
            code="AUDIOBOOK_ENCODE_FAILED",
            message=f"{target.name} could not be encoded: {reason}",
            http_status=502,
        )
