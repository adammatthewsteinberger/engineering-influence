# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Runs FluidSynth on a MIDI file and reads back the WAV it plays."""

import io
import os
import struct
import tempfile
import wave
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.infrastructure.typesetting.tool_environment import ToolEnvironment
from engineering_influence.interfaces.accompaniment_renderer_interface import (
    AccompanimentRendererInterface,
)
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.models.music.rendered_audio import RenderedAudio
from engineering_influence.models.tool_limits import ToolLimits


class FluidSynthRenderer(AccompanimentRendererInterface):
    """FluidSynth is an LGPL program, so it is only ever run as a subprocess, never imported.

    The MIDI file goes into a scratch folder that is removed afterwards, and FluidSynth renders it faster than real time
    to a 44.1 kHz WAV. The tool gets an allow-listed environment, never a copy of the parent's, and runs under limits, so
    a file that never finishes cannot hang the run. The package bundles no SoundFont: ``soundfont`` names one, or the
    first of the usual install paths that exists is used.

    A run that fails, or that leaves no sound (no file, a file that is not a WAV, a WAV with no frames), is returned
    with its status and the log's tail, not raised: the stage decides what a failure means. A missing FluidSynth or
    SoundFont is raised, before anything runs.
    """

    LIMITS: ClassVar[ToolLimits] = ToolLimits(
        timeout_seconds=300.0, max_memory_bytes=2 * 2**30, max_disk_bytes=2**30
    )
    SOUNDFONTS: ClassVar[tuple[str, ...]] = (
        "/usr/share/sounds/sf2/FluidR3_GM.sf2",
        "/usr/share/soundfonts/default.sf2",
        "/opt/homebrew/share/soundfonts/default.sf2",
        "/usr/local/share/soundfonts/default.sf2",
    )
    MIDI: ClassVar[str] = "part.mid"
    WAV: ClassVar[str] = "part.wav"
    SAMPLE_RATE: ClassVar[int] = 44_100
    GAIN: ClassVar[str] = "0.5"  # FluidSynth's own 0.2 leaves a stem too quiet to mix
    LOG_LINES: ClassVar[int] = 20
    SILENCE: ClassVar[int] = 16  # of 32767

    def __init__(
        self,
        runner: ProcessRunnerInterface,
        finder: ExecutableFinderInterface,
        soundfont: str | None = None,
        command: str = "fluidsynth",
        is_file: Callable[[str], bool] = os.path.isfile,
        limits: ToolLimits | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        """Remember the runner, the finder of `command`, the SoundFont (or None to look), the file test, the limits and the environment."""
        self._runner = runner
        self._finder = finder
        self._soundfont = soundfont
        self._command = command
        self._is_file = is_file
        self._limits = limits or self.LIMITS
        self._environ = environ

    def locate(self) -> str:
        """The path of FluidSynth, once the SoundFont is known to exist too, or RENDERER_NOT_FOUND."""
        return self._resolve()[0]

    def render(self, midi: bytes) -> RenderedAudio:
        """The file as a WAV and its length, or the failure with the log's tail."""
        executable, soundfont = self._resolve()
        with tempfile.TemporaryDirectory(prefix="render-") as scratch:
            workdir = Path(scratch)
            (workdir / self.MIDI).write_bytes(midi)
            # A fixed argument list and no shell; the MIDI file is in the scratch folder, never an argument's text.
            command = [
                executable, "-ni", "-q", "-g", self.GAIN, "-r", str(self.SAMPLE_RATE),
                "-T", "wav", "-F", self.WAV, soundfont, self.MIDI,
            ]  # fmt: skip
            status, stdout, stderr = self._runner.run(
                command,
                self._limits,
                cwd=workdir,
                env=ToolEnvironment(self._environ).build(),
                watch=workdir,
            )
            log = "\n".join((stdout + stderr).splitlines()[-self.LOG_LINES :])
            sound = workdir / self.WAV
            data = sound.read_bytes() if status == 0 and sound.exists() else b""
        seconds = self._seconds(data)
        if not seconds:
            return RenderedAudio(status or 1, b"", 0.0, log)
        return RenderedAudio(0, data, seconds, log)

    def _resolve(self) -> tuple[str, str]:
        found = self._finder.find(self._command)
        if found is None:
            raise ApplicationError(
                code="RENDERER_NOT_FOUND",
                message=f"FluidSynth ({self._command!r}) is not installed: install it (brew install fluid-synth, "
                "apt install fluidsynth) or set EI_FLUIDSYNTH to its path",
                http_status=500,
            )
        if self._soundfont is not None:
            if not self._is_file(self._soundfont):
                raise ApplicationError(
                    code="RENDERER_NOT_FOUND",
                    message=f"the SoundFont {self._soundfont!r} (EI_SOUNDFONT) is not a file",
                    http_status=500,
                )
            # FluidSynth runs in a scratch folder, so a relative path would point nowhere
            return found, os.path.abspath(self._soundfont)
        usual = next((path for path in self.SOUNDFONTS if self._is_file(path)), None)
        if usual is None:
            raise ApplicationError(
                code="RENDERER_NOT_FOUND",
                message="no SoundFont was found: set EI_SOUNDFONT to a General MIDI .sf2 file "
                "(apt install fluid-soundfont-gm puts one in /usr/share/sounds/sf2)",
                http_status=500,
            )
        return found, usual

    @classmethod
    def _silent(cls, frames: bytes) -> bool:
        """Whether no 16-bit little-endian sample is louder than a few steps of noise."""
        size = 1 << 16
        for at in range(0, len(frames), size):
            chunk = frames[at : at + size]
            values = struct.unpack(f"<{len(chunk) // 2}h", chunk[: len(chunk) // 2 * 2])
            if max(map(abs, values), default=0) >= cls.SILENCE:
                return False
        return True

    @classmethod
    def _seconds(cls, data: bytes) -> float:
        """The length of the WAV, or 0 when it is not one or holds no frames."""
        if not data:
            return 0.0
        try:
            with wave.open(io.BytesIO(data)) as sound:
                if sound.getsampwidth() == 2 and cls._silent(sound.readframes(sound.getnframes())):
                    return 0.0  # a SoundFont FluidSynth could not read plays nothing, and still exits 0
                return float(sound.getnframes() / sound.getframerate())
        except (wave.Error, EOFError, ZeroDivisionError):
            return 0.0
