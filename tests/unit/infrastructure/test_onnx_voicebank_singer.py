"""OnnxVoicebankSinger: the shipped renderer sings a script with a bank's ONNX models in a scratch folder, the WAV is read
back, and a missing bank, renderer or interpreter is refused before anything runs."""

import io
import wave
from collections.abc import Mapping
from pathlib import Path

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.infrastructure.singing.onnx_voicebank_singer import OnnxVoicebankSinger
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.models.music.voice import Voice
from engineering_influence.models.tool_limits import ToolLimits

BANKS = "/voices/banks"
VOCODERS = "/voices/vocoders"
PYTHON = "/opt/onnx/bin/python"
RENDERER = "/pkg/onnx_voicebank_render.py.txt"
VOICE = Voice("lem_ds25", "civet")
FILES = {PYTHON, RENDERER, f"{BANKS}/lem_ds25/dsconfig.yaml"}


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

    def find(self, name: str) -> str | None:
        assert name == "python3"
        return self.found


class Runner(ProcessRunnerInterface):
    """Pretends to be the renderer: writes ``sound`` to the file ``--out`` names and exits with ``status``."""

    def __init__(self, status: int = 0, sound: bytes | None = None, stderr: str = "") -> None:
        self.status = status
        self.sound = wav() if sound is None else sound
        self.stderr = stderr
        self.calls: list[list[str]] = []
        self.scripts: list[str] = []
        self.environments: list[Mapping[str, str] | None] = []
        self.cwds: list[Path | None] = []

    def run(
        self,
        command: list[str],
        limits: ToolLimits,
        cwd: Path | None = None,
        env: Mapping[str, str] | None = None,
        watch: Path | None = None,
    ) -> tuple[int, str, str]:
        self.calls.append(command)
        self.scripts.append(
            Path(command[command.index("--script") + 1]).read_text(encoding="utf-8")
        )
        self.environments.append(env)
        self.cwds.append(cwd)
        if self.sound:
            Path(command[command.index("--out") + 1]).write_bytes(self.sound)
        return self.status, '{"seconds": 1.0}\n', self.stderr


def singer(
    runner: Runner | None = None,
    finder: Finder | None = None,
    banks: str | None = BANKS,
    python: str | None = PYTHON,
    vocoders: str | None = VOCODERS,
    files: set[str] | None = None,
) -> OnnxVoicebankSinger:
    present = FILES if files is None else files
    return OnnxVoicebankSinger(
        runner or Runner(),
        finder or Finder(),
        banks,
        vocoders,
        python,
        renderer=Path(RENDERER),
        is_file=present.__contains__,
        is_dir={BANKS}.__contains__,
        environ={"PATH": "/bin", "EI_OPENROUTER_API_KEY": "secret"},
    )


def refused(call: object) -> ApplicationError:
    with pytest.raises(ApplicationError) as error:
        call()  # type: ignore[operator]
    assert error.value.code == "SINGER_NOT_FOUND" and error.value.http_status == 500
    return error.value


def test_locate_gives_the_interpreter_once_the_banks_folder_and_the_renderer_are_there() -> None:
    assert singer().locate() == PYTHON


def test_locate_falls_back_to_the_first_python3_on_the_path() -> None:
    assert singer(python=None).locate() == "/usr/bin/python3"


@pytest.mark.parametrize("banks", [None, "", "/not/there"])
def test_a_missing_banks_folder_is_refused_and_says_to_set_it(banks: str | None) -> None:
    assert "EI_VOICEBANKS" in refused(singer(banks=banks).locate).message


@pytest.mark.parametrize(("python", "finder"), [("/no/python", Finder()), (None, Finder(None))])
def test_a_missing_interpreter_is_refused_and_names_what_it_needs(
    python: str | None, finder: Finder
) -> None:
    message = refused(singer(python=python, finder=finder).locate).message
    assert "EI_SINGER_PYTHON" in message and "onnxruntime" in message


def test_a_package_without_its_renderer_is_refused() -> None:
    assert "renderer" in refused(singer(files={PYTHON}).locate).message


def test_a_voice_whose_bank_is_not_installed_is_refused_naming_the_folder_and_where_to_get_it() -> (
    None
):
    runner = Runner()
    message = refused(lambda: singer(runner, files={PYTHON, RENDERER}).sing("[]", VOICE)).message
    assert f"{BANKS}/lem_ds25" in message and "ei voices show lem_ds25" in message
    assert runner.calls == []
    refused(lambda: singer(files={PYTHON, RENDERER}).require(VOICE))
    singer().require(VOICE)


def test_the_script_is_sung_by_the_renderer_with_the_bank_the_speaker_and_the_vocoders() -> None:
    runner = Runner()
    sung = singer(runner).sing('[{"offset": 0}]', VOICE)
    assert (sung.status, sung.seconds) == (0, 1.0) and sung.wav == wav()
    command = runner.calls[0]
    assert command[:2] == [PYTHON, RENDERER]
    assert command[command.index("--bank") + 1] == f"{BANKS}/lem_ds25"
    assert command[command.index("--speaker") + 1] == "civet"
    assert command[command.index("--vocoders") + 1] == VOCODERS
    assert runner.scripts == ['[{"offset": 0}]']


def test_without_a_vocoders_folder_the_bank_is_left_to_find_its_own() -> None:
    runner = Runner()
    singer(runner, vocoders=None).sing("[]", VOICE)
    assert "--vocoders" not in runner.calls[0]


def test_the_renderer_gets_an_allow_listed_environment_and_runs_in_the_removed_scratch_folder() -> (
    None
):
    runner = Runner()
    singer(runner).sing("[]", VOICE)
    assert runner.environments[0] == {"PATH": "/bin", "shell_escape": "f"}
    folder = runner.cwds[0]
    assert folder is not None and not folder.exists()


def test_a_relative_banks_folder_and_interpreter_are_made_absolute() -> None:
    runner = Runner()
    banks, python = str(Path("rel/banks").absolute()), str(Path("rel/python").absolute())
    present = {RENDERER, python, f"{banks}/lem_ds25/dsconfig.yaml"}
    made = OnnxVoicebankSinger(
        runner, Finder(), "rel/banks", "rel/vocoders", "rel/python", renderer=Path(RENDERER),
        is_file=present.__contains__, is_dir={banks}.__contains__,
    )  # fmt: skip
    made.sing("[]", VOICE)
    command = runner.calls[0]
    assert command[0] == python and command[command.index("--bank") + 1] == f"{banks}/lem_ds25"
    assert command[command.index("--vocoders") + 1] == str(Path("rel/vocoders").absolute())


def test_a_failed_render_is_returned_with_its_status_and_the_tail_of_the_log() -> None:
    log = "\n".join(f"line {n}" for n in range(50))
    sung = singer(Runner(status=2, sound=b"", stderr=log)).sing("[]", VOICE)
    assert (sung.status, sung.wav, sung.seconds) == (2, b"", 0.0)
    assert sung.log.endswith("line 49") and "line 5\n" not in sung.log


@pytest.mark.parametrize("sound", [b"", b"not a wav", wav(0)])
def test_a_render_that_leaves_no_usable_wav_is_a_failure_even_with_status_zero(
    sound: bytes,
) -> None:
    sung = singer(Runner(sound=sound)).sing("[]", VOICE)
    assert sung.status == 1 and sung.wav == b"" and "no readable" in sung.log


def test_the_shipped_renderer_is_found_in_the_package() -> None:
    assert OnnxVoicebankSinger.RENDERER.is_file()
    assert OnnxVoicebankSinger.RENDERER.name == "onnx_voicebank_render.py.txt"
