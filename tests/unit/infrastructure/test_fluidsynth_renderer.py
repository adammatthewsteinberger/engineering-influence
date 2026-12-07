"""FluidSynthRenderer: a MIDI file is rendered in a scratch folder, the WAV is read back, and a failure is returned with the log's tail."""

import io
import wave
from collections.abc import Mapping
from pathlib import Path

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.infrastructure.synthesis.fluidsynth_renderer import FluidSynthRenderer
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.models.music.rendered_audio import RenderedAudio
from engineering_influence.models.tool_limits import ToolLimits

SOUNDFONT = "/sf/gm.sf2"


def wav(frames: int = 44100, rate: int = 44100) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as sound:
        sound.setnchannels(2)
        sound.setsampwidth(2)
        sound.setframerate(rate)
        sound.writeframes(b"\x00\x10\x00\x10" * frames)
    return out.getvalue()


class Finder(ExecutableFinderInterface):
    def __init__(self, found: str | None = "/usr/bin/fluidsynth") -> None:
        self.found = found
        self.asked: list[str] = []

    def find(self, name: str) -> str | None:
        self.asked.append(name)
        return self.found


class Runner(ProcessRunnerInterface):
    """Pretends to be FluidSynth: it writes the WAV its ``-F`` argument names, unless told to fail."""

    def __init__(self, status: int = 0, sound: bytes | None = None, stderr: str = "") -> None:
        self.status = status
        self.sound = wav() if sound is None else sound
        self.stderr = stderr
        self.calls: list[list[str]] = []
        self.midi: list[bytes] = []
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
        assert cwd is not None
        self.calls.append(command)
        self.midi.append((cwd / "part.mid").read_bytes())
        self.environments.append(env)
        self.folders.append(cwd)
        if self.sound:
            (cwd / "part.wav").write_bytes(self.sound)
        return self.status, "", self.stderr


def renderer(
    runner: Runner,
    finder: Finder | None = None,
    soundfont: str | None = SOUNDFONT,
    files: tuple[str, ...] = (SOUNDFONT,),
) -> FluidSynthRenderer:
    return FluidSynthRenderer(
        runner,
        finder or Finder(),
        soundfont=soundfont,
        is_file=lambda path: path in files,
        environ={"PATH": "/bin", "SECRET": "x"},
    )


def test_a_finished_render_returns_the_wav_and_its_length() -> None:
    runner = Runner(sound=wav(88200))
    assert renderer(runner).render(b"MThd") == RenderedAudio(0, wav(88200), 2.0, "")
    assert runner.midi == [b"MThd"]


def test_fluidsynth_runs_once_in_fast_render_mode_with_the_soundfont_then_the_file() -> None:
    runner = Runner()
    renderer(runner).render(b"MThd")
    assert runner.calls == [
        [
            "/usr/bin/fluidsynth",
            "-ni",
            "-q",
            "-g",
            "0.5",
            "-r",
            "44100",
            "-T",
            "wav",
            "-F",
            "part.wav",
            SOUNDFONT,
            "part.mid",
        ]
    ]


def test_the_tool_gets_an_allow_listed_environment_and_a_scratch_folder_that_is_removed() -> None:
    runner = Runner()
    renderer(runner).render(b"MThd")
    assert runner.environments[0] is not None and "SECRET" not in runner.environments[0]
    assert not runner.folders[0].exists()


def test_the_command_name_is_looked_up_so_a_path_can_be_configured() -> None:
    finder = Finder("/opt/fs/bin/fluidsynth")
    FluidSynthRenderer(
        Runner(),
        finder,
        soundfont=SOUNDFONT,
        command="/opt/fs/bin/fluidsynth",
        is_file=lambda p: True,
    ).locate()
    assert finder.asked == ["/opt/fs/bin/fluidsynth"]


def test_locate_returns_the_path_of_fluidsynth() -> None:
    assert renderer(Runner()).locate() == "/usr/bin/fluidsynth"


def test_a_missing_fluidsynth_is_refused_before_anything_runs() -> None:
    runner = Runner()
    with pytest.raises(ApplicationError) as missing:
        renderer(runner, Finder(None)).render(b"MThd")
    assert missing.value.code == "RENDERER_NOT_FOUND" and missing.value.http_status == 500
    assert (
        "EI_FLUIDSYNTH" in missing.value.message
        and "brew install fluid-synth" in missing.value.message
    )
    assert runner.calls == []


def test_a_soundfont_that_is_not_a_file_is_refused_naming_it() -> None:
    with pytest.raises(ApplicationError) as missing:
        renderer(Runner(), files=()).locate()
    assert missing.value.code == "RENDERER_NOT_FOUND"
    assert SOUNDFONT in missing.value.message and "EI_SOUNDFONT" in missing.value.message


def test_with_no_soundfont_named_the_first_usual_path_that_exists_is_used() -> None:
    runner = Runner()
    found = "/usr/share/soundfonts/default.sf2"
    renderer(
        runner, soundfont=None, files=(found, "/opt/homebrew/share/soundfonts/default.sf2")
    ).render(b"MThd")
    assert runner.calls[0][-2] == found


def test_with_no_soundfont_anywhere_the_error_says_to_set_one() -> None:
    with pytest.raises(ApplicationError) as missing:
        renderer(Runner(), soundfont=None, files=()).locate()
    assert missing.value.code == "RENDERER_NOT_FOUND" and "no SoundFont" in missing.value.message
    assert "EI_SOUNDFONT" in missing.value.message


def test_a_failed_run_is_returned_with_its_status_and_the_log_tail() -> None:
    log = "\n".join(f"line {n}" for n in range(40))
    result = renderer(Runner(status=1, stderr=log)).render(b"MThd")
    assert result.status == 1 and result.wav == b"" and result.seconds == 0.0
    assert result.log.splitlines() == [f"line {n}" for n in range(20, 40)]


def silence() -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as sound:
        sound.setnchannels(2)
        sound.setsampwidth(2)
        sound.setframerate(44100)
        sound.writeframes(b"\x00\x00\x01\x00" * 44100)  # one step of noise
    return out.getvalue()


def silent_rate() -> bytes:
    data = bytearray(wav())
    data[24:28] = b"\x00\x00\x00\x00"  # the header says the sample rate is 0
    return bytes(data)


@pytest.mark.parametrize("sound", [b"", b"not a wav", wav(frames=0), silent_rate(), silence()])
def test_a_run_that_leaves_no_sound_is_a_failure_even_with_a_zero_status(sound: bytes) -> None:
    result = renderer(Runner(status=0, sound=sound)).render(b"MThd")
    assert result.status == 1 and result.wav == b""


def test_a_relative_soundfont_is_given_to_fluidsynth_as_an_absolute_path() -> None:
    runner = Runner()
    renderer(runner, soundfont="fonts/gm.sf2", files=("fonts/gm.sf2",)).render(b"MThd")
    assert Path(runner.calls[0][-2]).is_absolute()
    assert runner.calls[0][-2].endswith("fonts/gm.sf2")
