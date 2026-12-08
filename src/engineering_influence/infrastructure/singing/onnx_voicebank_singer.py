# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Sings a ``.ds`` script with a voicebank's ONNX models, as OpenUtau banks ship them, and reads back the WAV."""

import io
import os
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
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.interfaces.singer_interface import SingerInterface
from engineering_influence.models.music.rendered_audio import RenderedAudio
from engineering_influence.models.music.voice import Voice
from engineering_influence.models.tool_limits import ToolLimits


class OnnxVoicebankSinger(SingerInterface):
    """The banks in the catalog ship as ONNX models for OpenUtau, which DiffSinger's ``infer.py`` cannot load. This
    singer runs the renderer the package ships (``assets/onnx_voicebank_render.py.txt``, never imported here) with an
    interpreter that has onnxruntime, numpy and pyyaml (``EI_SINGER_PYTHON``; the first ``python3`` on the path when
    none is named), as a subprocess, under limits, with an allow-listed environment, in a scratch folder that is removed
    afterwards.

    ``banks`` (``EI_VOICEBANKS``) holds each bank as its maker ships it, in a folder named by the bank's id
    (``<banks>/lem_ds25/dsconfig.yaml``). ``vocoders`` (``EI_VOCODERS``) holds the vocoders a bank names but does not
    bundle, such as the OpenVPI PC-NSF-HiFiGAN, as ``<name>.onnx`` or ``<name>/<name>.onnx``. The voice's mode is the
    bank's speaker. A render that fails, or leaves no WAV, is returned with its status and the log's tail, not raised; a
    missing folder, renderer, interpreter or bank is raised before anything runs."""

    RENDERER: ClassVar[Path] = Path(__file__).with_name("assets") / "onnx_voicebank_render.py.txt"
    LIMITS: ClassVar[ToolLimits] = ToolLimits(
        timeout_seconds=3_600.0, max_memory_bytes=8 * 2**30, max_disk_bytes=2**30
    )
    SCRIPT: ClassVar[str] = "song.ds"
    WAV: ClassVar[str] = "vocal.wav"
    LOG_LINES: ClassVar[int] = 30

    def __init__(
        self,
        runner: ProcessRunnerInterface,
        finder: ExecutableFinderInterface,
        banks: str | None,
        vocoders: str | None = None,
        python: str | None = None,
        renderer: Path | None = None,
        is_file: Callable[[str], bool] = os.path.isfile,
        is_dir: Callable[[str], bool] = os.path.isdir,
        limits: ToolLimits | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        """Remember the runner, the finder, the banks and vocoders folders, the interpreter, the renderer, the file and
        folder tests, the limits and the environment the renderer is allowed a part of."""
        self._runner = runner
        self._finder = finder
        self._banks = banks
        self._vocoders = vocoders
        self._python = python
        self._renderer = renderer or self.RENDERER
        self._is_file = is_file
        self._is_dir = is_dir
        self._limits = limits or self.LIMITS
        self._environ = environ

    def locate(self) -> str:
        """The interpreter's path, once the banks folder and the renderer are there, or SINGER_NOT_FOUND."""
        return self._resolve()[0]

    def require(self, voice: Voice) -> None:
        """Raise SINGER_NOT_FOUND unless the voice's bank is in the banks folder."""
        self._bank(voice)

    def sing(self, script: str, voice: Voice) -> RenderedAudio:
        """The song as a WAV and its length, or the failure with the log's tail."""
        python, bank = self._bank(voice)
        with tempfile.TemporaryDirectory(prefix="sing-") as scratch:
            workdir = Path(scratch)
            (workdir / self.SCRIPT).write_text(script, encoding="utf-8")
            out = workdir / self.WAV
            # Fixed argument lists and no shell; the voice's names were checked when the bank was loaded.
            command = [
                python, str(self._renderer), "--bank", bank, "--speaker", voice.mode,
                "--script", str(workdir / self.SCRIPT), "--out", str(out),
            ]  # fmt: skip
            if self._vocoders:
                command += ["--vocoders", os.path.abspath(os.path.expanduser(self._vocoders))]
            status, stdout, stderr = self._runner.run(
                command,
                self._limits,
                cwd=workdir,
                env=ToolEnvironment(self._environ).build(),
                watch=workdir,
            )
            log = "\n".join((stdout + stderr).splitlines()[-self.LOG_LINES :])
            data = out.read_bytes() if status == 0 and out.is_file() else b""
        seconds = self._seconds(data)
        if not seconds:
            if status == 0:
                log += "\n(the renderer exited 0 but left no readable 16-bit PCM WAV)"
            return RenderedAudio(status or 1, b"", 0.0, log)
        return RenderedAudio(0, data, seconds, log)

    def _bank(self, voice: Voice) -> tuple[str, str]:
        python, banks = self._resolve()
        bank = os.path.join(banks, voice.bank_id)
        if not self._is_file(os.path.join(bank, "dsconfig.yaml")):
            raise ApplicationError(
                code="SINGER_NOT_FOUND",
                message=f"the voicebank {voice.bank_id!r} is not installed: place the bank's folder, as its maker "
                f"ships it, at {bank} (ei voices show {voice.bank_id} says where to get it)",
                http_status=500,
            )
        return python, bank

    def _resolve(self) -> tuple[str, str]:
        # the renderer runs in a scratch folder, so a relative path would point nowhere from there
        banks = os.path.abspath(os.path.expanduser(self._banks)) if self._banks else ""
        if not banks or not self._is_dir(banks):
            raise ApplicationError(
                code="SINGER_NOT_FOUND",
                message="the ONNX singer has no voicebanks: set EI_VOICEBANKS to the folder that holds each bank, "
                "as its maker ships it, in a folder named by the bank's id",
                http_status=500,
            )
        if not self._is_file(str(self._renderer)):
            raise ApplicationError(
                code="SINGER_NOT_FOUND",
                message=f"this install has lost the ONNX renderer it ships ({self._renderer}): reinstall the package",
                http_status=500,
            )
        python = (
            os.path.abspath(os.path.expanduser(self._python))
            if self._python
            else self._finder.find("python3")
        )
        if python is None or (self._python is not None and not self._is_file(python)):
            raise ApplicationError(
                code="SINGER_NOT_FOUND",
                message="no Python was found to run the ONNX singer: set EI_SINGER_PYTHON to an interpreter that "
                "has onnxruntime, numpy and pyyaml installed",
                http_status=500,
            )
        return python, banks

    @staticmethod
    def _seconds(data: bytes) -> float:
        """The length of the WAV, or 0 when it is not one or holds no frames."""
        if not data:
            return 0.0
        try:
            with wave.open(io.BytesIO(data)) as sound:
                return float(sound.getnframes() / sound.getframerate())
        except (wave.Error, EOFError, ZeroDivisionError):
            return 0.0
