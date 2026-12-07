# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Asks the tools a release was made with which versions they are."""

from collections.abc import Mapping
from typing import ClassVar

from engineering_influence.errors.typesetting.book_build_error import BookBuildError
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.infrastructure.typesetting.tool_environment import ToolEnvironment
from engineering_influence.interfaces.album_tool_versions_interface import (
    AlbumToolVersionsInterface,
)
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.models.tool_limits import ToolLimits


class ProcessAlbumToolVersions(AlbumToolVersionsInterface):
    """Each tool is run once under limits with its version flag, and the first line it prints is kept. A tool that is not
    found, fails, or prints nothing is ``unknown``: the manifest says what it could not learn and never guesses.

    ``commands`` maps a tool's name to the program to run and the flag that makes it print its version.
    """

    LIMITS: ClassVar[ToolLimits] = ToolLimits(
        timeout_seconds=30.0, max_memory_bytes=2**30, max_disk_bytes=2**28
    )
    UNKNOWN: ClassVar[str] = "unknown"

    def __init__(
        self,
        runner: ProcessRunnerInterface,
        finder: ExecutableFinderInterface,
        commands: Mapping[str, tuple[str, str]],
        environ: Mapping[str, str] | None = None,
    ) -> None:
        """Remember the runner, the finder, the tools to ask and the environment they get."""
        self._runner = runner
        self._finder = finder
        self._commands = dict(commands)
        self._environ = environ

    def versions(self) -> dict[str, str]:
        """The first line each tool prints for its version, by name."""
        return {name: self._ask(program, flag) for name, (program, flag) in self._commands.items()}

    def _ask(self, program: str, flag: str) -> str:
        executable = self._finder.find(program)
        if executable is None:
            return self.UNKNOWN
        try:
            status, stdout, stderr = self._runner.run(
                [executable, flag], self.LIMITS, env=ToolEnvironment(self._environ).build()
            )
        except (BookBuildError, OSError, ValueError):
            return self.UNKNOWN
        if status != 0:
            return self.UNKNOWN
        lines = [
            line.strip()
            for line in (stdout if stdout.strip() else stderr).splitlines()
            if line.strip()
        ]
        return lines[0] if lines else self.UNKNOWN
