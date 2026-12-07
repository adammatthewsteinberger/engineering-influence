"""FfmpegReleaseEncoder and ProcessAlbumToolVersions: the ffmpeg commands built, and failures said plainly."""

from collections.abc import Mapping
from pathlib import Path

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.errors.typesetting.book_build_error import BookBuildError
from engineering_influence.infrastructure.mastering.ffmpeg_release_encoder import (
    FfmpegReleaseEncoder,
)
from engineering_influence.infrastructure.mastering.process_album_tool_versions import (
    ProcessAlbumToolVersions,
)
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.models.tool_limits import ToolLimits


class Finder(ExecutableFinderInterface):
    def __init__(self, found: set[str] | None = None) -> None:
        self.found = {"ffmpeg", "lilypond", "fluidsynth"} if found is None else found

    def find(self, name: str) -> str | None:
        return f"/usr/bin/{name}" if name in self.found else None


class Runner(ProcessRunnerInterface):
    def __init__(
        self,
        status: int = 0,
        wrote: bytes | None = b"ENCODED",
        stdout: str = "",
        stderr: str = "",
        raises: Exception | None = None,
    ) -> None:
        self.status = status
        self.wrote = wrote
        self.stdout = stdout
        self.stderr = stderr
        self.raises = raises
        self.calls: list[list[str]] = []
        self.input = b""
        self.environments: list[Mapping[str, str] | None] = []
        self.folders: list[Path] = []

    def run(
        self,
        command: list[str],
        limits: ToolLimits,
        cwd: Path | None = None,
        env: Mapping[str, str] | None = None,
        watch: Path | None = None,
    ) -> tuple[int, str, str]:
        self.calls.append(command)
        self.environments.append(env)
        if cwd is not None:
            self.folders.append(cwd)
            if (cwd / "in.wav").exists():
                self.input = (cwd / "in.wav").read_bytes()
        if self.raises is not None:
            raise self.raises
        if cwd is not None and self.wrote is not None and self.status == 0:
            (cwd / command[-1]).write_bytes(self.wrote)
        return self.status, self.stdout, self.stderr


def encoder(runner: Runner, finder: Finder | None = None) -> FfmpegReleaseEncoder:
    return FfmpegReleaseEncoder(runner, finder or Finder(), environ={"PATH": "/bin", "SECRET": "x"})


TAGS = {"title": "Song = One", "track": "1/2"}


def test_flac_keeps_the_master_and_carries_only_the_tags_given() -> None:
    runner = Runner()
    assert encoder(runner).flac(b"master", TAGS) == b"ENCODED"
    command = runner.calls[0]
    assert command[0] == "/usr/bin/ffmpeg" and command[-1] == "out.flac"
    assert command[command.index("-c:a") + 1] == "flac"
    assert command[command.index("-f") + 1] == "wav" and runner.input == b"master"
    assert command[command.index("-map_metadata") + 1] == "-1"
    assert "title=Song = One" in command and "track=1/2" in command
    assert command[command.index("-fflags") + 1] == "+bitexact"


def test_the_sixteen_bit_wav_is_dithered_and_the_scratch_folder_is_gone() -> None:
    runner = Runner()
    encoder(runner).wav16(b"master")
    command = runner.calls[0]
    assert command[command.index("-af") + 1] == "aresample=osf=s16:dither_method=triangular_hp"
    assert command[command.index("-c:a") + 1] == "pcm_s16le" and command[-1] == "out.wav"
    assert not runner.folders[0].exists()
    assert runner.environments[0] is not None and "SECRET" not in runner.environments[0]


def test_the_preview_is_thirty_seconds_from_the_thirtieth_faded_in_and_out() -> None:
    runner = Runner()
    encoder(runner).preview(b"master", TAGS)
    command = runner.calls[0]
    assert "-ss" not in command and "-t" not in command  # they would trim after the fades
    assert command[command.index("-af") + 1] == (
        "atrim=start=30:duration=30,asetpts=PTS-STARTPTS,afade=t=in:d=1,afade=t=out:st=29:d=1"
    )
    assert command[command.index("-c:a") + 1] == "libmp3lame" and command[-1] == "out.mp3"


@pytest.mark.parametrize(
    "runner",
    [
        Runner(status=1, stderr="\n".join(f"line {n}" for n in range(60))),
        Runner(wrote=None),
        Runner(raises=BookBuildError("too slow")),
        Runner(raises=OSError("gone")),
    ],
)
def test_a_failed_encode_is_a_stage_error_with_the_logs_tail(runner: Runner) -> None:
    with pytest.raises(ApplicationError) as error:
        encoder(runner).flac(b"master", TAGS)
    assert (
        error.value.code == "STAGE_OUTPUT_INVALID"
        and "could not make the flac" in error.value.message
    )
    assert "line 59" in error.value.message or runner.status == 0
    assert "line 10" not in error.value.message


def test_a_missing_ffmpeg_is_raised_before_anything_runs() -> None:
    runner = Runner()
    with pytest.raises(ApplicationError) as error:
        encoder(runner, Finder(set())).wav16(b"master")
    assert error.value.code == "MASTERING_NOT_CONFIGURED" and runner.calls == []
    assert encoder(runner).locate() == "/usr/bin/ffmpeg"
    with pytest.raises(ApplicationError):
        encoder(runner, Finder(set())).locate()


def versions(runner: Runner, finder: Finder | None = None) -> dict[str, str]:
    commands = {"ffmpeg": ("ffmpeg", "-version"), "lilypond": ("lilypond", "--version")}
    return ProcessAlbumToolVersions(
        runner, finder or Finder(), commands, {"PATH": "/bin"}
    ).versions()


def test_a_tools_version_is_the_first_line_it_prints() -> None:
    runner = Runner(stdout="\n  ffmpeg version 7.1\nbuilt with gcc\n")
    assert versions(runner) == {"ffmpeg": "ffmpeg version 7.1", "lilypond": "ffmpeg version 7.1"}
    assert runner.calls == [["/usr/bin/ffmpeg", "-version"], ["/usr/bin/lilypond", "--version"]]


def test_a_version_printed_on_stderr_is_read_too() -> None:
    assert versions(Runner(stderr="GNU LilyPond 2.24"))["lilypond"] == "GNU LilyPond 2.24"


@pytest.mark.parametrize(
    "runner",
    [
        Runner(status=1, stdout="oops"),
        Runner(),
        Runner(stdout="  \n"),
        Runner(raises=OSError("gone")),
        Runner(raises=BookBuildError("slow")),
    ],
)
def test_a_tool_that_fails_or_says_nothing_is_unknown_and_never_guessed(runner: Runner) -> None:
    assert versions(runner) == {"ffmpeg": "unknown", "lilypond": "unknown"}


def test_a_tool_that_is_not_installed_is_unknown_and_is_not_run() -> None:
    runner = Runner(stdout="v1")
    assert versions(runner, Finder({"ffmpeg"})) == {"ffmpeg": "v1", "lilypond": "unknown"}
    assert len(runner.calls) == 1


def test_a_version_on_stderr_is_read_when_stdout_is_only_blank() -> None:
    assert versions(Runner(stdout="\n  \n", stderr="GNU LilyPond 2.24"))["lilypond"] == (
        "GNU LilyPond 2.24"
    )
