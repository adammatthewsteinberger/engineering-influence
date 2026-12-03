# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).

"""FfmpegAudioEncoder: the right ffmpeg command for a retail MP3 and a chaptered M4B, with the bundled ffmpeg
preferred, and every way it can fail is one ApplicationError."""

from pathlib import Path
from types import ModuleType

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.narration.ffmpeg_audio_encoder import FfmpegAudioEncoder
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.models.tool_limits import ToolLimits


class Runner(ProcessRunnerInterface):
    def __init__(
        self, status: int = 0, write: bool = True, raises: Exception | None = None
    ) -> None:
        self.status, self.write, self.raises = status, write, raises
        self.commands: list[list[str]] = []

    def run(
        self,
        command: list[str],
        limits: ToolLimits,
        cwd: Path | None = None,
        env: object = None,
        watch: Path | None = None,
    ) -> tuple[int, str, str]:
        self.commands.append(command)
        if self.raises is not None:
            raise self.raises
        if self.write:
            Path(command[-1]).write_bytes(b"audio")
        return self.status, "", "boom " * 200


def bundled(name: str) -> ModuleType:
    module = ModuleType(name)
    module.get_ffmpeg_exe = lambda: "/bundled/ffmpeg"  # type: ignore[attr-defined]
    return module


def missing(name: str) -> ModuleType:
    raise ModuleNotFoundError(name=name)


def encoder(runner: Runner, importer=bundled, which=lambda name: None) -> FfmpegAudioEncoder:  # type: ignore[no-untyped-def]
    return FfmpegAudioEncoder(runner, importer, which)


def test_the_bundled_ffmpeg_is_preferred_and_the_path_one_is_the_fallback() -> None:
    assert encoder(Runner()).problem() is None
    assert encoder(Runner(), missing, lambda name: "/usr/bin/ffmpeg").problem() is None
    problem = encoder(Runner(), missing).problem()
    assert problem is not None and "brew install ffmpeg" in problem


def test_a_bundled_ffmpeg_that_cannot_start_falls_back_to_the_path() -> None:
    def broken(name: str) -> ModuleType:
        module = ModuleType(name)

        def exe() -> str:
            raise RuntimeError("no binary for this platform")

        module.get_ffmpeg_exe = exe  # type: ignore[attr-defined]
        return module

    assert encoder(Runner(), broken, lambda name: "/usr/bin/ffmpeg").problem() is None


def test_one_wav_becomes_a_retail_mp3_with_tags_and_the_cover(tmp_path: Path) -> None:
    runner = Runner()
    wav, cover, target = tmp_path / "a.wav", tmp_path / "c.jpg", tmp_path / "out.mp3"
    encoder(runner).mp3([wav], target, {"title": "One"}, cover)
    command = runner.commands[0]
    assert command[:3] == ["/bundled/ffmpeg", "-y", "-i"] and str(wav) in command
    assert "loudnorm=I=-20:TP=-3.5:LRA=9" in command and "libmp3lame" in command
    assert "attached_pic" in command and "title=One" in command and command[-1] == str(target)


def test_several_wavs_are_joined_with_a_concat_list_and_no_cover_means_no_picture(
    tmp_path: Path,
) -> None:
    runner = Runner()
    a, b, target = tmp_path / "a.wav", tmp_path / "b.wav", tmp_path / "out.mp3"
    encoder(runner).mp3([a, b], target, {}, None)
    command = runner.commands[0]
    assert "concat" in command and "attached_pic" not in command
    listing = (tmp_path / "out.txt").read_text(encoding="utf-8")
    assert listing.count("file '") == 2


def test_a_chaptered_m4b_has_a_mark_for_each_title(tmp_path: Path) -> None:
    runner = Runner()
    a, b, target = tmp_path / "a.wav", tmp_path / "b.wav", tmp_path / "book.m4b"
    cover = tmp_path / "c.jpg"
    encoder(runner).m4b([a, b], [("One", 1.5), ("Two", 2.0)], target, {"album": "Book"}, cover)
    marks = (tmp_path / "book.ffmetadata").read_text(encoding="utf-8")
    assert "START=0\nEND=1500\ntitle=One" in marks and "START=1500\nEND=3500\ntitle=Two" in marks
    assert "album=Book" in marks
    command = runner.commands[0]
    assert "aac" in command and "+faststart" in command and "attached_pic" in command
    encoder(runner).m4b([a], [("One", 1.0)], target, {}, None)
    assert "attached_pic" not in runner.commands[1]


@pytest.mark.parametrize(
    "runner",
    [Runner(status=1), Runner(write=False), Runner(raises=RuntimeError("memory limit"))],
)
def test_a_failed_encode_is_an_application_error_naming_the_file(
    runner: Runner, tmp_path: Path
) -> None:
    with pytest.raises(ApplicationError) as error:
        encoder(runner).mp3([tmp_path / "a.wav"], tmp_path / "x.mp3", {}, None)
    assert error.value.code == "AUDIOBOOK_ENCODE_FAILED" and "x.mp3" in error.value.message


def test_without_any_ffmpeg_encoding_says_how_to_get_one(tmp_path: Path) -> None:
    with pytest.raises(ApplicationError) as error:
        encoder(Runner(), missing).mp3([tmp_path / "a.wav"], tmp_path / "x.mp3", {}, None)
    assert error.value.code == "AUDIOBOOK_ENCODE_FAILED" and "install ffmpeg" in error.value.message
