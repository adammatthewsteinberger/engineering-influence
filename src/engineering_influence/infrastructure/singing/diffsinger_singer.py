# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Runs DiffSinger on a ``.ds`` file and reads back the WAV it sings."""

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


class DiffSingerSinger(SingerInterface):
    """DiffSinger (Apache-2.0) and its models run in a checkout and a Python environment of their own, as a subprocess,
    never imported here: ``home`` is the checkout (``EI_DIFFSINGER_HOME``) and ``python`` the environment's interpreter
    (``EI_DIFFSINGER_PYTHON``; the first ``python3`` on the path when none is named). A voicebank is installed by placing
    its acoustic experiment at ``<home>/checkpoints/<bank id>`` and its variance experiment (the model that predicts the
    phones' lengths and the pitch from the script) at ``<home>/checkpoints/<bank id>_variance``; the voice's mode is the
    speaker the acoustic model is asked to sing as. That layout is this package's own, not DiffSinger's.

    The script goes into a scratch folder that is removed afterwards. The tool gets an allow-listed environment and runs
    under limits. A run that fails, or leaves no WAV, is returned with its status and the log's tail, not raised; a missing
    checkout, interpreter or voicebank is raised before anything runs.

    Two runs make a song: ``infer.py variance song.ds --exp <bank>_variance --predict dur --predict pitch --out <folder>``
    writes the script with the lengths and the pitch filled in, and ``infer.py acoustic <that file> --exp <bank> --spk <mode>
    --out <folder> --title vocal`` sings it. Only ``infer.py <task> <file> --exp`` is confirmed by DiffSinger's own
    documentation; the other flags were not checked against ``infer.py --help``, so the first real run (the ``music``
    marker) settles them, and the failure log says which one a build rejects."""

    LIMITS: ClassVar[ToolLimits] = ToolLimits(
        timeout_seconds=3_600.0, max_memory_bytes=16 * 2**30, max_disk_bytes=4 * 2**30
    )
    SCRIPT: ClassVar[str] = "song.ds"
    INFER: ClassVar[str] = "scripts/infer.py"
    VARIANCE: ClassVar[str] = "_variance"
    LOG_LINES: ClassVar[int] = 30

    def __init__(
        self,
        runner: ProcessRunnerInterface,
        finder: ExecutableFinderInterface,
        home: str | None,
        python: str | None = None,
        is_file: Callable[[str], bool] = os.path.isfile,
        is_dir: Callable[[str], bool] = os.path.isdir,
        limits: ToolLimits | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        """Remember the runner, the finder, the checkout (or None), the interpreter (or None), the file and folder tests, the limits and the environment."""
        self._runner = runner
        self._finder = finder
        self._home = home
        self._python = python
        self._is_file = is_file
        self._is_dir = is_dir
        self._limits = limits or self.LIMITS
        self._environ = environ

    def locate(self) -> str:
        """The interpreter's path, once the checkout is known to hold ``scripts/infer.py``, or SINGER_NOT_FOUND."""
        return self._resolve()[0]

    def sing(self, script: str, voice: Voice) -> RenderedAudio:
        """The song as a WAV and its length, or the failure with the log's tail."""
        python, home = self._require(voice)
        infer = os.path.join(home, self.INFER)
        with tempfile.TemporaryDirectory(prefix="sing-") as scratch:
            workdir = Path(scratch)
            guide = workdir / "variance"
            guide.mkdir()
            (workdir / self.SCRIPT).write_text(script, encoding="utf-8")
            # Fixed argument lists and no shell; the voice's names were checked when the bank was loaded.
            variance = [
                python, infer, "variance", str(workdir / self.SCRIPT), "--exp", voice.bank_id + self.VARIANCE,
                "--predict", "dur", "--predict", "pitch", "--out", str(guide), "--title", "song",
            ]  # fmt: skip
            status, log = self._run(variance, home, workdir)
            predicted = sorted(guide.glob("*.ds"))
            if status != 0 or not predicted:
                return RenderedAudio(status or 1, b"", 0.0, log)
            acoustic = [
                python, infer, "acoustic", str(predicted[0]), "--exp", voice.bank_id,
                "--spk", voice.mode, "--out", str(workdir), "--title", "vocal",
            ]  # fmt: skip
            status, log = self._run(acoustic, home, workdir)
            sung = sorted(workdir.glob("*.wav"))
            data = sung[0].read_bytes() if status == 0 and sung else b""
        seconds = self._seconds(data)
        if not seconds:
            if status == 0:
                log += "\n(DiffSinger exited 0 but left no readable 16-bit PCM WAV)"
            return RenderedAudio(status or 1, b"", 0.0, log)
        return RenderedAudio(0, data, seconds, log)

    def require(self, voice: Voice) -> None:
        """Raise SINGER_NOT_FOUND unless the checkout, the interpreter and both of the voice's experiments are there."""
        self._require(voice)

    def _require(self, voice: Voice) -> tuple[str, str]:
        python, home = self._resolve()
        for experiment in (voice.bank_id, voice.bank_id + self.VARIANCE):
            folder = os.path.join(home, "checkpoints", experiment)
            if not self._is_dir(folder):
                raise ApplicationError(
                    code="SINGER_NOT_FOUND",
                    message=f"the voicebank {voice.bank_id!r} is not installed: place its DiffSinger experiment at "
                    f"{folder} (ei voices show {voice.bank_id} says where to get it)",
                    http_status=500,
                )
        return python, home

    def _run(self, command: list[str], home: str, workdir: Path) -> tuple[int, str]:
        """The status and the log's tail of one run of the tool from the checkout."""
        status, stdout, stderr = self._runner.run(
            command,
            self._limits,
            cwd=Path(home),
            env=ToolEnvironment(self._environ).build(),
            watch=workdir,
        )
        return status, "\n".join((stdout + stderr).splitlines()[-self.LOG_LINES :])

    def _resolve(self) -> tuple[str, str]:
        # infer.py runs from the checkout, so a relative path would point nowhere from there
        home = os.path.abspath(self._home) if self._home else ""
        if not home or not self._is_file(os.path.join(home, self.INFER)):
            raise ApplicationError(
                code="SINGER_NOT_FOUND",
                message="DiffSinger is not set up: set EI_DIFFSINGER_HOME to a checkout of it "
                "(github.com/openvpi/DiffSinger) that holds scripts/infer.py",
                http_status=500,
            )
        # the tool runs from the checkout, so a relative interpreter would be looked up there
        python = (
            os.path.abspath(os.path.expanduser(self._python))
            if self._python
            else self._finder.find("python3")
        )
        if python is None or (self._python is not None and not self._is_file(python)):
            raise ApplicationError(
                code="SINGER_NOT_FOUND",
                message="no Python was found to run DiffSinger: set EI_DIFFSINGER_PYTHON to the interpreter "
                "of the environment DiffSinger was installed in",
                http_status=500,
            )
        return python, home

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
