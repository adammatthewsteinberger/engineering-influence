"""CommandVocalPolish and CommandVocalMeasurer: the user's programs are run in a scratch folder and their results read back."""

import io
import json
import wave
from collections.abc import Callable, Mapping
from pathlib import Path

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.errors.typesetting.book_build_error import BookBuildError
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.infrastructure.singing.command_vocal_measurer import (
    CommandVocalMeasurer,
)
from engineering_influence.infrastructure.singing.command_vocal_polish import CommandVocalPolish
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.models.tool_limits import ToolLimits


def wav(frames: int = 22050) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(22050)
        sound.writeframes(b"\x00\x10" * frames)
    return out.getvalue()


class Finder(ExecutableFinderInterface):
    def __init__(self, found: bool = True) -> None:
        self.found = found

    def find(self, name: str) -> str | None:
        return f"/opt/bin/{name}" if self.found else None


class Failing(ProcessRunnerInterface):
    """A runner whose tool runs past a limit, or cannot be started."""

    def __init__(self, error: Exception) -> None:
        self.error = error

    def run(
        self,
        command: list[str],
        limits: ToolLimits,
        cwd: Path | None = None,
        env: Mapping[str, str] | None = None,
        watch: Path | None = None,
    ) -> tuple[int, str, str]:
        raise self.error


class Runner(ProcessRunnerInterface):
    """Pretends to be the user's program: ``act`` gets the scratch folder and returns the status and stdout."""

    def __init__(self, act: Callable[[Path], tuple[int, str]], stderr: str = "") -> None:
        self.act = act
        self.stderr = stderr
        self.calls: list[list[str]] = []
        self.cwds: list[Path | None] = []
        self.environments: list[Mapping[str, str] | None] = []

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
        self.cwds.append(cwd)
        self.environments.append(env)
        status, out = self.act(cwd)
        return status, out, self.stderr


def polisher(
    runner: Runner, command: str | None = "polish", found: bool = True
) -> CommandVocalPolish:
    return CommandVocalPolish(
        runner, Finder(found), command, environ={"PATH": "/bin", "SECRET": "x"}
    )


def measurer(
    runner: Runner, command: str | None = "qc", found: bool = True
) -> CommandVocalMeasurer:
    return CommandVocalMeasurer(
        runner, Finder(found), command, environ={"PATH": "/bin", "SECRET": "x"}
    )


def made(cwd: Path) -> tuple[int, str]:
    (cwd / "polished.wav").write_bytes(wav())
    return 0, ""


GOOD = json.dumps(
    {"step": 0.01, "hertz": [0, 220.0, 221.5], "text": "hello world", "voice": [0.1, 0.2]}
)


@pytest.mark.parametrize("make", [polisher, measurer])
@pytest.mark.parametrize(("command", "found"), [(None, True), ("", True), ("qc", False)])
def test_a_program_that_is_not_set_or_not_found_is_refused_before_anything_runs(
    make: Callable[..., object], command: str | None, found: bool
) -> None:
    runner = Runner(made)
    with pytest.raises(ApplicationError) as error:
        make(runner, command, found).locate()  # type: ignore[attr-defined]
    assert error.value.code == "VOCAL_TOOL_NOT_FOUND" and error.value.http_status == 500
    assert runner.calls == []


def test_locate_gives_the_programs_path() -> None:
    assert polisher(Runner(made)).locate() == "/opt/bin/polish"
    assert measurer(Runner(made)).locate() == "/opt/bin/qc"


def test_the_guide_the_words_the_style_and_the_seed_are_handed_over_in_a_scratch_folder() -> None:
    seen: dict[str, object] = {}

    def act(cwd: Path) -> tuple[int, str]:
        seen["guide"] = (cwd / "guide.wav").read_bytes()
        seen["lyrics"] = (cwd / "lyrics.txt").read_text(encoding="utf-8")
        seen["folder"] = cwd
        return made(cwd)

    runner = Runner(act)
    result = polisher(runner).polish(b"guide", "hello world", "Pop", 42)
    assert (result.status, result.seconds, result.wav) == (0, 1.0, wav())
    assert runner.calls == [
        ["/opt/bin/polish", "--guide", "guide.wav", "--out", "polished.wav", "--lyrics", "lyrics.txt",
         "--style", "Pop", "--seed", "42"]
    ]  # fmt: skip
    assert seen["guide"] == b"guide" and seen["lyrics"] == "hello world"
    assert not Path(str(seen["folder"])).exists()
    assert runner.environments[0] is not None and "SECRET" not in runner.environments[0]


def test_a_failed_polish_run_is_returned_with_its_status_and_the_tail_of_the_log() -> None:
    log = "\n".join(f"line {n}" for n in range(100))
    result = polisher(Runner(lambda cwd: (3, ""), stderr=log)).polish(b"g", "w", "Pop", 1)
    assert (result.status, result.wav, result.seconds) == (3, b"", 0.0)
    assert result.log.splitlines() == [f"line {n}" for n in range(70, 100)]


@pytest.mark.parametrize("sound", [None, b"not a wav", wav(0)])
def test_a_polish_run_that_leaves_no_readable_wav_is_a_failure_even_with_status_zero(
    sound: bytes | None,
) -> None:
    def act(cwd: Path) -> tuple[int, str]:
        if sound is not None:
            (cwd / "polished.wav").write_bytes(sound)
        return 0, ""

    result = polisher(Runner(act)).polish(b"g", "w", "Pop", 1)
    assert result.status == 1 and result.wav == b"" and result.seconds == 0.0


def test_the_measures_the_program_prints_are_read() -> None:
    runner = Runner(lambda cwd: (0, GOOD))
    measure = measurer(runner).measure(b"audio")
    assert (measure.pitch.step_seconds, measure.pitch.hertz) == (0.01, (0, 220.0, 221.5))
    assert (measure.text, measure.voice) == ("hello world", (0.1, 0.2))
    assert runner.calls == [["/opt/bin/qc", "in.wav"]]
    assert runner.environments[0] is not None and "SECRET" not in runner.environments[0]


def test_the_wav_is_in_the_scratch_folder_and_the_folder_is_removed() -> None:
    seen: list[object] = []

    def act(cwd: Path) -> tuple[int, str]:
        seen.extend([(cwd / "in.wav").read_bytes(), cwd])
        return 0, GOOD

    measurer(Runner(act)).measure(b"audio")
    assert seen[0] == b"audio" and not Path(str(seen[1])).exists()


def test_a_failed_checks_run_is_an_error_quoting_the_end_of_the_log() -> None:
    runner = Runner(lambda cwd: (2, ""), stderr="x" * 3000 + "THE END")
    with pytest.raises(ApplicationError) as error:
        measurer(runner).measure(b"a")
    assert error.value.code == "STAGE_OUTPUT_INVALID" and error.value.http_status == 422
    assert "status 2" in error.value.message and error.value.message.endswith("THE END")
    assert len(error.value.message) < 1_700


@pytest.mark.parametrize(
    "output",
    [
        "not json",
        "[]",
        json.dumps({"step": 0.01}),
        json.dumps({"step": 0, "hertz": [1], "text": "t", "voice": [1]}),
        json.dumps({"step": 0.01, "hertz": [1], "text": "t", "voice": []}),
        json.dumps({"step": 0.01, "hertz": 5, "text": "t", "voice": [1]}),
    ],
)
def test_output_that_is_not_the_measures_is_an_error_even_with_status_zero(output: str) -> None:
    with pytest.raises(ApplicationError) as error:
        measurer(Runner(lambda cwd: (0, output))).measure(b"a")
    assert error.value.code == "STAGE_OUTPUT_INVALID"
    assert "not the measures it should print" in error.value.message


LIMIT_ERRORS = [BookBuildError("the tool passed its time limit"), OSError("exec format error")]


@pytest.mark.parametrize("error", LIMIT_ERRORS)
def test_a_polish_program_past_its_limits_or_not_runnable_is_a_failed_render_not_a_crash(
    error: Exception,
) -> None:
    result = polisher(Failing(error)).polish(b"g", "w", "Pop", 1)  # type: ignore[arg-type]
    assert result.status == 1 and result.wav == b"" and str(error) in result.log


@pytest.mark.parametrize("error", LIMIT_ERRORS)
def test_a_checks_program_past_its_limits_or_not_runnable_is_the_checks_error_not_a_crash(
    error: Exception,
) -> None:
    with pytest.raises(ApplicationError) as raised:
        measurer(Failing(error)).measure(b"a")  # type: ignore[arg-type]
    assert raised.value.code == "STAGE_OUTPUT_INVALID" and str(error) in raised.value.message


@pytest.mark.parametrize(
    "output",
    ['{"step": 0.01, "hertz": [1], "text": "t", "voice": [' + "9" * 400 + "]}", "[" * 5000],
)
def test_output_that_overflows_or_nests_too_deep_is_an_error_not_a_crash(output: str) -> None:
    with pytest.raises(ApplicationError) as raised:
        measurer(Runner(lambda cwd: (0, output))).measure(b"a")
    assert raised.value.code == "STAGE_OUTPUT_INVALID"
