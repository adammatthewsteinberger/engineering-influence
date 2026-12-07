# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Runs the analysis program the user names on a WAV and reads the measures it prints."""

import json
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any, ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.errors.typesetting.book_build_error import BookBuildError
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.infrastructure.typesetting.tool_environment import ToolEnvironment
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.interfaces.vocal_measurer_interface import VocalMeasurerInterface
from engineering_influence.models.music.pitch_track import PitchTrack
from engineering_influence.models.music.vocal_measure import VocalMeasure
from engineering_influence.models.tool_limits import ToolLimits


class CommandVocalMeasurer(VocalMeasurerInterface):
    """The pitch tracker, the speech recogniser and the speaker embedding run in an environment of their own, behind one
    program the user names in ``EI_VOCAL_QC``; this package never imports them. The program is run as ``<program> in.wav``
    in a scratch folder that is removed afterwards, and prints one JSON object on its standard output:
    ``{"step": <seconds between pitch frames>, "hertz": [<pitch of each frame, 0 for none>], "text": "<the words heard>",
    "voice": [<the speaker embedding>]}``. The tool gets an allow-listed environment and runs under limits.

    A run that fails, or prints something that is not that object, is an ApplicationError coded STAGE_OUTPUT_INVALID that
    quotes the log's tail; a program that is not set or not found is VOCAL_TOOL_NOT_FOUND, before anything runs."""

    LIMITS: ClassVar[ToolLimits] = ToolLimits(
        timeout_seconds=900.0, max_memory_bytes=8 * 2**30, max_disk_bytes=2**30
    )
    LOG_CHARACTERS: ClassVar[int] = 1_500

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
                message="the vocal checks program is not set up: set EI_VOCAL_QC to a program that measures a "
                "vocal (docs/ALBUMS.md says how it is called)",
                http_status=500,
            )
        return found

    def measure(self, wav: bytes) -> VocalMeasure:
        """What the WAV measures, or STAGE_OUTPUT_INVALID with the log's tail."""
        program = self.locate()
        with tempfile.TemporaryDirectory(prefix="measure-") as scratch:
            workdir = Path(scratch)
            (workdir / "in.wav").write_bytes(wav)
            try:
                status, stdout, stderr = self._runner.run(
                    [program, "in.wav"],
                    self._limits,
                    cwd=workdir,
                    env=ToolEnvironment(self._environ).build(),
                    watch=workdir,
                )
            except (BookBuildError, OSError) as error:
                status, stdout, stderr = 1, "", str(error)
        if status == 0:
            try:
                return self._parse(stdout)
            except (ValueError, KeyError, TypeError, OverflowError, RecursionError) as error:
                stderr += f"\n(the program's output is not the measures it should print: {error})"
        raise ApplicationError(
            code="STAGE_OUTPUT_INVALID",
            message=f"the vocal checks program failed (status {status}):\n{stderr[-self.LOG_CHARACTERS :]}",
            http_status=422,
        )

    @staticmethod
    def _parse(text: str) -> VocalMeasure:
        document: dict[str, Any] = json.loads(text)
        return VocalMeasure(
            PitchTrack(document["step"], tuple(document["hertz"])),
            document["text"],
            tuple(document["voice"]),
        )
