"""DiffSingerSinger: a script is sung in a scratch folder, the WAV is read back, and a failure is returned with the log's tail."""

import io
import os
import wave
from collections.abc import Mapping
from pathlib import Path

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.infrastructure.singing.diffsinger_singer import DiffSingerSinger
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.models.music.voice import Voice
from engineering_influence.models.tool_limits import ToolLimits

HOME = "/opt/diffsinger"
PYTHON = "/opt/venv/bin/python"
VOICE = Voice("lem_ds25", "civet")
INSTALLED = {
    f"{HOME}/scripts/infer.py",
    PYTHON,
}
FOLDERS = {f"{HOME}/checkpoints/lem_ds25", f"{HOME}/checkpoints/lem_ds25_variance"}


def wav(frames: int = 44100) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(44100)
        sound.writeframes(b"\x00\x10" * frames)
    return out.getvalue()


class Finder(ExecutableFinderInterface):
    def __init__(self, found: str | None = "/usr/bin/python3") -> None:
        self.found = found
        self.asked: list[str] = []

    def find(self, name: str) -> str | None:
        self.asked.append(name)
        return self.found


class Runner(ProcessRunnerInterface):
    """Pretends to be infer.py: ``variance`` writes the predicted script and ``acoustic`` the WAV into the folder
    ``--out`` names, unless the task is told to fail."""

    def __init__(
        self,
        status: int = 0,
        sound: bytes | None = None,
        stderr: str = "",
        variance: int = 0,
        predicted: bool = True,
    ) -> None:
        self.variance = variance
        self.predicted = predicted
        self.status = status
        self.sound = wav() if sound is None else sound
        self.stderr = stderr
        self.calls: list[list[str]] = []
        self.scripts: list[str] = []
        self.environments: list[Mapping[str, str] | None] = []
        self.folders: list[Path] = []
        self.cwds: list[Path | None] = []

    def run(
        self,
        command: list[str],
        limits: ToolLimits,
        cwd: Path | None = None,
        env: Mapping[str, str] | None = None,
        watch: Path | None = None,
    ) -> tuple[int, str, str]:
        out = Path(command[command.index("--out") + 1])
        self.calls.append(command)
        self.scripts.append(Path(command[3]).read_text(encoding="utf-8"))
        self.environments.append(env)
        self.folders.append(out)
        self.cwds.append(cwd)
        if command[2] == "variance":
            if self.predicted:
                (out / "song.ds").write_text("predicted " + self.scripts[0], encoding="utf-8")
            return self.variance, "", self.stderr
        if self.sound:
            (out / "vocal.wav").write_bytes(self.sound)
        return self.status, "", self.stderr


def singer(
    runner: Runner | None = None,
    finder: Finder | None = None,
    home: str | None = HOME,
    python: str | None = PYTHON,
    files: set[str] | None = None,
    folders: set[str] | None = None,
) -> DiffSingerSinger:
    present, there = (
        (INSTALLED if files is None else files),
        (FOLDERS if folders is None else folders),
    )
    return DiffSingerSinger(
        runner or Runner(),
        finder or Finder(),
        home,
        python,
        is_file=present.__contains__,
        is_dir=there.__contains__,
        environ={"PATH": "/bin", "SECRET": "x"},
    )


def refused(call: object) -> ApplicationError:
    with pytest.raises(ApplicationError) as error:
        call()  # type: ignore[operator]
    assert error.value.code == "SINGER_NOT_FOUND" and error.value.http_status == 500
    return error.value


def test_locate_gives_the_interpreter_once_the_checkout_has_infer_py() -> None:
    assert singer().locate() == PYTHON


def test_locate_falls_back_to_the_first_python3_on_the_path() -> None:
    finder = Finder()
    assert singer(finder=finder, python=None).locate() == "/usr/bin/python3"
    assert finder.asked == ["python3"]


@pytest.mark.parametrize("home", [None, "", "/elsewhere"])
def test_a_missing_checkout_is_refused_and_says_to_set_the_home(home: str | None) -> None:
    assert "EI_DIFFSINGER_HOME" in refused(singer(home=home).locate).message


@pytest.mark.parametrize("named", [PYTHON, None])
def test_a_missing_interpreter_is_refused_and_says_to_set_it(named: str | None) -> None:
    files = {f"{HOME}/scripts/infer.py"}
    found = Finder(None) if named is None else Finder()
    assert (
        "EI_DIFFSINGER_PYTHON"
        in refused(singer(finder=found, python=named, files=files).locate).message
    )


def test_the_lengths_and_pitch_are_predicted_first_and_the_prediction_is_what_is_sung() -> None:
    runner = Runner()
    result = singer(runner).sing('[{"ph_seq": "SP"}]', VOICE)
    assert (result.status, result.seconds, result.wav) == (0, 1.0, wav())
    first, second = runner.calls
    assert first[:3] == [PYTHON, f"{HOME}/scripts/infer.py", "variance"]
    assert first[first.index("--exp") + 1] == "lem_ds25_variance"
    assert first[first.index("--predict") + 1 :][:3] == ["dur", "--predict", "pitch"]
    assert second[2] == "acoustic"
    assert second[second.index("--exp") + 1] == "lem_ds25"
    assert second[second.index("--spk") + 1] == "civet"
    assert runner.scripts == ['[{"ph_seq": "SP"}]', 'predicted [{"ph_seq": "SP"}]']
    assert runner.cwds == [Path(HOME)] * 2


def test_the_tool_gets_an_allow_listed_environment_and_the_scratch_folder_is_removed() -> None:
    runner = Runner()
    singer(runner).sing("[]", VOICE)
    assert runner.environments[0] is not None and "SECRET" not in runner.environments[0]
    assert not runner.folders[0].exists()


def test_a_relative_checkout_is_made_absolute_for_the_run() -> None:
    relative = "ds"
    runner = Runner()
    here = os.path.abspath(relative)
    files = {os.path.join(here, "scripts", "infer.py"), PYTHON}
    folders = {os.path.join(here, "checkpoints", n) for n in ("lem_ds25", "lem_ds25_variance")}
    singer(runner, home=relative, files=files, folders=folders).sing("[]", VOICE)
    assert runner.calls[0][1] == runner.calls[1][1] == os.path.join(here, "scripts", "infer.py")
    assert runner.cwds == [Path(here)] * 2


def test_a_voice_that_is_not_installed_is_refused_before_anything_runs() -> None:
    runner = Runner()
    error = refused(lambda: singer(runner, folders=set()).sing("[]", VOICE))
    assert "lem_ds25" in error.message and "checkpoints" in error.message
    assert runner.calls == []


def test_a_voice_with_no_variance_model_is_refused_naming_where_it_goes() -> None:
    runner = Runner()
    only = {f"{HOME}/checkpoints/lem_ds25"}
    error = refused(lambda: singer(runner, folders=only).sing("[]", VOICE))
    assert error.message.count("lem_ds25_variance") == 1 and runner.calls == []


def test_a_failed_run_is_returned_with_its_status_and_the_tail_of_the_log() -> None:
    log = "\n".join(f"line {n}" for n in range(100))
    result = singer(Runner(status=3, sound=b"", stderr=log)).sing("[]", VOICE)
    assert (result.status, result.wav, result.seconds) == (3, b"", 0.0)
    assert result.log.splitlines() == [f"line {n}" for n in range(70, 100)]


def test_a_failed_prediction_is_returned_and_nothing_is_sung() -> None:
    runner = Runner(variance=2, stderr="no such flag: --predict")
    result = singer(runner).sing("[]", VOICE)
    assert (result.status, result.wav, result.log) == (2, b"", "no such flag: --predict")
    assert len(runner.calls) == 1


def test_a_prediction_that_leaves_no_script_is_a_failure_even_with_status_zero() -> None:
    runner = Runner(predicted=False)
    result = singer(runner).sing("[]", VOICE)
    assert result.status == 1 and len(runner.calls) == 1


@pytest.mark.parametrize("sound", [b"", b"not a wav", wav(0)])
def test_a_run_that_leaves_no_usable_wav_is_a_failure_even_with_status_zero(sound: bytes) -> None:
    result = singer(Runner(sound=sound)).sing("[]", VOICE)
    assert result.status == 1 and result.wav == b"" and result.seconds == 0.0
    assert "no readable 16-bit PCM WAV" in result.log


def test_require_checks_both_experiments_without_running_anything() -> None:
    runner = Runner()
    assert singer(runner).require(VOICE) is None
    only = {f"{HOME}/checkpoints/lem_ds25_variance"}
    assert "lem_ds25" in refused(lambda: singer(runner, folders=only).require(VOICE)).message
    assert runner.calls == []


def test_a_relative_or_home_based_interpreter_is_made_absolute() -> None:
    here = os.path.abspath("venv/bin/python")
    files = {f"{HOME}/scripts/infer.py", here, os.path.expanduser("~/ds/bin/python")}
    assert singer(python="venv/bin/python", files=files).locate() == here
    assert singer(python="~/ds/bin/python", files=files).locate() == os.path.expanduser(
        "~/ds/bin/python"
    )
