"""LilyPondEngraver: the source is engraved in a scratch folder, a PDF and a first-page SVG are read back, and a failure is returned with the log's tail."""

from collections.abc import Mapping
from pathlib import Path

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.engraving.lilypond_engraver import LilyPondEngraver
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.interfaces.pdf_inspector_interface import PdfInspectorInterface
from engineering_influence.models.music.sheet_engraving import SheetEngraving
from engineering_influence.models.publishing.pdf_document import PdfDocument
from engineering_influence.models.tool_limits import ToolLimits


class Finder(ExecutableFinderInterface):
    """Knows one command, at one path."""

    def __init__(self, found: str | None = "/usr/bin/lilypond") -> None:
        self.found = found
        self.asked: list[str] = []

    def find(self, name: str) -> str | None:
        self.asked.append(name)
        return self.found


class Inspector(PdfInspectorInterface):
    """Counts pages in the file, or reports the file missing as None."""

    def __init__(self, pages: int = 2) -> None:
        self.pages = pages

    def inspect(self, path: Path) -> PdfDocument:
        return PdfDocument(pages=(), has_outline=False)

    def page_count(self, path: Path) -> int | None:
        return self.pages if path.exists() else None


class Runner(ProcessRunnerInterface):
    """Pretends to be LilyPond: it writes the files its ``-o`` argument names, unless told to fail."""

    def __init__(
        self,
        statuses: tuple[int, int] = (0, 0),
        svg_name: str | None = "preview.svg",
        write_pdf: bool = True,
        stderr: str = "Success: compilation successfully completed",
    ) -> None:
        self.statuses = statuses
        self.svg_name = svg_name
        self.write_pdf = write_pdf
        self.stderr = stderr
        self.calls: list[list[str]] = []
        self.sources: list[str] = []
        self.environments: list[Mapping[str, str] | None] = []
        self.folders: list[Path | None] = []

    def run(
        self,
        command: list[str],
        limits: ToolLimits,
        cwd: Path | None = None,
        env: Mapping[str, str] | None = None,
        watch: Path | None = None,
    ) -> tuple[int, str, str]:
        assert cwd is not None
        self.calls.append(command)
        self.sources.append((cwd / "song.ly").read_text("utf-8"))
        self.environments.append(env)
        self.folders.append(cwd)
        svg = "-dbackend=svg" in command
        status = self.statuses[1 if svg else 0]
        if svg and self.svg_name:
            (cwd / self.svg_name).write_bytes(b"<svg>first</svg>")
            (cwd / "preview-2.svg").write_bytes(b"<svg>second</svg>")
        if not svg and self.write_pdf:
            (cwd / "song.pdf").write_bytes(b"%PDF-fake")
        return status, "", self.stderr


def engraver(
    runner: Runner,
    finder: Finder | None = None,
    inspector: Inspector | None = None,
    environ: Mapping[str, str] | None = None,
) -> LilyPondEngraver:
    return LilyPondEngraver(
        runner, finder or Finder(), inspector or Inspector(), environ=environ or {"PATH": "/bin"}
    )


def test_a_finished_engraving_returns_its_pdf_svg_and_pages() -> None:
    runner = Runner()
    result = engraver(runner).engrave("\\version")
    assert result == SheetEngraving(
        0, b"%PDF-fake", b"<svg>first</svg>", 2, "Success: compilation successfully completed"
    )
    assert runner.sources == ["\\version", "\\version"]


def test_lilypond_runs_once_for_the_pdf_and_once_for_the_svg_with_the_found_path() -> None:
    runner = Runner()
    engraver(runner).engrave("x")
    assert runner.calls == [
        ["/usr/bin/lilypond", "-dno-point-and-click", "-o", "song", "song.ly"],
        ["/usr/bin/lilypond", "-dno-point-and-click", "-dbackend=svg", "-o", "preview", "song.ly"],
    ]


def test_the_command_name_is_looked_up_so_a_path_can_be_configured() -> None:
    finder = Finder("/opt/ly/bin/lilypond")
    runner = Runner()
    LilyPondEngraver(
        runner, finder, Inspector(), command="/opt/ly/bin/lilypond", environ={"PATH": "/bin"}
    ).engrave("x")
    assert finder.asked == ["/opt/ly/bin/lilypond"]
    assert runner.calls[0][0] == "/opt/ly/bin/lilypond"


def test_the_svg_of_a_longer_song_is_its_first_page() -> None:
    runner = Runner(svg_name="preview-1.svg")
    assert engraver(runner).engrave("x").svg == b"<svg>first</svg>"


def test_lilypond_gets_no_secrets_from_the_parent_environment() -> None:
    runner = Runner()
    engraver(runner, environ={"PATH": "/bin", "ANTHROPIC_API_KEY": "secret", "HOME": "/h"}).engrave(
        "x"
    )
    seen = runner.environments[0]
    assert seen is not None
    assert "ANTHROPIC_API_KEY" not in seen
    assert seen["PATH"] == "/bin"
    assert seen["HOME"] == "/h"


def test_the_scratch_folder_is_removed_afterwards() -> None:
    runner = Runner()
    engraver(runner).engrave("x")
    assert runner.folders[0] is not None
    assert not runner.folders[0].exists()


def test_a_failed_run_is_returned_with_the_tail_of_its_log() -> None:
    log = "\n".join(f"line {number}" for number in range(40))
    result = engraver(Runner(statuses=(1, 0), stderr=log)).engrave("x")
    assert (result.status, result.pdf, result.svg, result.pages) == (1, b"", b"", 0)
    assert result.log.splitlines() == [f"line {number}" for number in range(20, 40)]


def test_a_run_that_leaves_no_pdf_is_a_failure_even_with_status_zero() -> None:
    result = engraver(Runner(write_pdf=False, stderr="no output")).engrave("x")
    assert (result.status, result.pages, result.log) == (1, 0, "no output")


def test_a_failed_svg_run_fails_the_engraving() -> None:
    result = engraver(Runner(statuses=(0, 2))).engrave("x")
    assert (result.status, result.pdf, result.svg) == (2, b"", b"")


def test_an_svg_run_that_leaves_no_svg_fails_the_engraving() -> None:
    result = engraver(Runner(svg_name=None)).engrave("x")
    assert (result.status, result.svg) == (1, b"")


def test_a_missing_engraver_is_a_clear_error_before_anything_runs() -> None:
    runner = Runner()
    with pytest.raises(ApplicationError) as caught:
        engraver(runner, Finder(None)).engrave("x")
    assert caught.value.code == "ENGRAVER_NOT_FOUND"
    assert "EI_LILYPOND" in caught.value.message
    assert runner.calls == []


def test_locate_returns_the_found_path() -> None:
    assert engraver(Runner()).locate() == "/usr/bin/lilypond"


def test_a_crash_that_leaves_an_unreadable_pdf_is_a_failure_not_an_inspector_error() -> None:
    class Strict(Inspector):
        def page_count(self, path: Path) -> int | None:
            raise AssertionError("a failed run's PDF is never inspected")

    result = engraver(Runner(statuses=(2, 0)), inspector=Strict()).engrave("x")
    assert (result.status, result.pdf) == (2, b"")
