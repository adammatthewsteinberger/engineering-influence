# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Runs the polish program the user names on a guide take and reads back the WAV it makes."""

import io
import tempfile
import wave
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
from engineering_influence.interfaces.vocal_polish_interface import VocalPolishInterface
from engineering_influence.models.music.rendered_audio import RenderedAudio
from engineering_influence.models.tool_limits import ToolLimits


class CommandVocalPolish(VocalPolishInterface):
    """The engine (ACE-Step's cover mode, or any other) runs in an environment of its own, behind a program the user names
    in ``EI_VOCAL_POLISH``; this package never imports it. The program is run as ``<program> --guide guide.wav --out
    polished.wav --lyrics lyrics.txt --style <text> --seed <number>`` in a scratch folder that is removed afterwards, and
    must write ``polished.wav``. The tool gets an allow-listed environment and runs under limits.

    A run that fails, or leaves no readable WAV, is returned with its status and the log's tail, not raised; a program that is
    not set or not found is raised before anything runs. No such program ships yet: the contract is the package's own, and the
    spike that measures the engine writes the first one."""

    LIMITS: ClassVar[ToolLimits] = ToolLimits(
        timeout_seconds=1_800.0, max_memory_bytes=16 * 2**30, max_disk_bytes=4 * 2**30
    )
    LOG_LINES: ClassVar[int] = 30

    def __init__(
        self,
        runner: ProcessRunnerInterface,
        finder: ExecutableFinderInterface,
        command: str | None,
        limits: ToolLimits | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        """Remember the runner, the finder, the program (or None), the limits and the environment."""
        self._runner = runner
        self._finder = finder
        self._command = command
        self._limits = limits or self.LIMITS
        self._environ = environ

    def locate(self) -> str:
        """The program's path, or VOCAL_TOOL_NOT_FOUND."""
        found = self._finder.find(self._command) if self._command else None
        if found is None:
            raise ApplicationError(
                code="VOCAL_TOOL_NOT_FOUND",
                message="the vocal polish program is not set up: set EI_VOCAL_POLISH to a program that re-renders "
                "a vocal (docs/ALBUMS.md says how it is called)",
                http_status=500,
            )
        return found

    def polish(self, guide: bytes, lyrics: str, style: str, seed: int) -> RenderedAudio:
        """The re-rendered take and its length, or the failure with the log's tail."""
        program = self.locate()
        with tempfile.TemporaryDirectory(prefix="polish-") as scratch:
            workdir = Path(scratch)
            (workdir / "guide.wav").write_bytes(guide)
            (workdir / "lyrics.txt").write_text(lyrics, encoding="utf-8")
            # A fixed argument list and no shell; the style and the seed are plain values.
            command = [
                program, "--guide", "guide.wav", "--out", "polished.wav", "--lyrics", "lyrics.txt",
                "--style", style, "--seed", str(seed),
            ]  # fmt: skip
            try:
                status, stdout, stderr = self._runner.run(
                    command,
                    self._limits,
                    cwd=workdir,
                    env=ToolEnvironment(self._environ).build(),
                    watch=workdir,
                )
            except (BookBuildError, OSError) as error:  # past a limit, or not runnable
                status, stdout, stderr = 1, "", str(error)
            log = "\n".join((stdout + stderr).splitlines()[-self.LOG_LINES :])
            made = workdir / "polished.wav"
            data = made.read_bytes() if status == 0 and made.exists() else b""
        seconds = self._seconds(data)
        if not seconds:
            return RenderedAudio(status or 1, b"", 0.0, log)
        return RenderedAudio(0, data, seconds, log)

    @staticmethod
    def _seconds(data: bytes) -> float:
        """The length of the WAV, or 0 when it is not one or holds no frames."""
        if not data:
            return 0.0
        try:
            with wave.open(io.BytesIO(data)) as sound:
                return float(sound.getnframes() / sound.getframerate())
        except (wave.Error, EOFError, ZeroDivisionError):
            return 0.0
