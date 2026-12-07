# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Runs LilyPond on a lead sheet's source and reads back its PDF and a first-page SVG."""

import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.infrastructure.typesetting.tool_environment import ToolEnvironment
from engineering_influence.interfaces.engraver_interface import EngraverInterface
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.interfaces.pdf_inspector_interface import PdfInspectorInterface
from engineering_influence.models.music.sheet_engraving import SheetEngraving
from engineering_influence.models.tool_limits import ToolLimits


class LilyPondEngraver(EngraverInterface):
    """LilyPond is a GPL program, so it is only ever run as a subprocess, never imported.

    One run cannot write both formats (``-dbackend=svg`` ignores the PDF format), so the source is engraved twice in a
    scratch folder that is removed afterwards: once for the PDF, once for the SVG. A long song's SVG is one file for each
    page and the first is kept; the PDF holds every page. The tool gets an allow-listed environment, never a copy of the
    parent's, and runs under limits, so a source that never finishes cannot hang the run.

    A source LilyPond rejects (a non-zero exit, or no file written) is returned with its status and the log's tail, not
    raised: the stage decides what a failure means. A missing LilyPond is raised, before anything runs.
    """

    LIMITS: ClassVar[ToolLimits] = ToolLimits(
        timeout_seconds=300.0, max_memory_bytes=4 * 2**30, max_disk_bytes=2**30
    )
    SOURCE: ClassVar[str] = "song.ly"
    PDF: ClassVar[str] = "song.pdf"
    SVG_NAMES: ClassVar[tuple[str, ...]] = ("preview.svg", "preview-1.svg", "preview-page1.svg")
    LOG_LINES: ClassVar[int] = 20

    def __init__(
        self,
        runner: ProcessRunnerInterface,
        finder: ExecutableFinderInterface,
        inspector: PdfInspectorInterface,
        command: str = "lilypond",
        limits: ToolLimits | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        """Remember the runner, the finder of `command`, the PDF inspector, the limits and the parent environment."""
        self._runner = runner
        self._finder = finder
        self._inspector = inspector
        self._command = command
        self._limits = limits or self.LIMITS
        self._environ = environ

    def locate(self) -> str:
        """The path of LilyPond, or ENGRAVER_NOT_FOUND."""
        found = self._finder.find(self._command)
        if found is None:
            raise ApplicationError(
                code="ENGRAVER_NOT_FOUND",
                message=f"LilyPond ({self._command!r}) is not installed: install it (brew install lilypond, "
                "apt install lilypond) or set EI_LILYPOND to its path",
                http_status=500,
            )
        return found

    def engrave(self, source: str) -> SheetEngraving:
        """The PDF and the first-page SVG, or the failure with the log's tail."""
        executable = self.locate()
        with tempfile.TemporaryDirectory(prefix="engrave-") as scratch:
            workdir = Path(scratch)
            (workdir / self.SOURCE).write_text(source, encoding="utf-8")
            status, log = self._run(executable, workdir, ["-o", "song"])
            pdf = workdir / self.PDF
            if status != 0:  # a crash can leave a truncated PDF the inspector cannot read
                return self._failed(status, log)
            pages = self._inspector.page_count(pdf)
            if not pages:
                return self._failed(status, log)
            status, log = self._run(executable, workdir, ["-dbackend=svg", "-o", "preview"])
            svg = next((workdir / n for n in self.SVG_NAMES if (workdir / n).exists()), None)
            if status != 0 or svg is None:
                return self._failed(status, log)
            return SheetEngraving(0, pdf.read_bytes(), svg.read_bytes(), pages, log)

    def _run(self, executable: str, workdir: Path, options: list[str]) -> tuple[int, str]:
        """One LilyPond run in the folder; its exit status and the tail of what it said."""
        # A fixed argument list and no shell; the source is a file in the scratch folder, never an argument.
        command = [executable, "-dno-point-and-click", *options, self.SOURCE]
        status, stdout, stderr = self._runner.run(
            command,
            self._limits,
            cwd=workdir,
            env=ToolEnvironment(self._environ).build(),
            watch=workdir,
        )
        return status, "\n".join((stdout + stderr).splitlines()[-self.LOG_LINES :])

    @staticmethod
    def _failed(status: int, log: str) -> SheetEngraving:
        return SheetEngraving(status or 1, b"", b"", 0, log)
