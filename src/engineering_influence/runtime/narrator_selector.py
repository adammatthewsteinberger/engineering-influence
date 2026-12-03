# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Chooses the audiobook narrator from the environment, and says how to fix a setup that is not ready."""

import importlib
import shutil
from collections.abc import Callable, Mapping
from pathlib import Path
from types import ModuleType

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.narration.ffmpeg_audio_encoder import FfmpegAudioEncoder
from engineering_influence.infrastructure.narration.kokoro_mlx_narrator import KokoroMlxNarrator
from engineering_influence.infrastructure.narration.kokoro_onnx_narrator import KokoroOnnxNarrator
from engineering_influence.interfaces.narrator_interface import NarratorInterface
from engineering_influence.runtime.interfaces.narrator_selector_interface import (
    NarratorSelectorInterface,
)


class NarratorSelector(NarratorSelectorInterface):
    """``EI_NARRATOR`` picks the engine: unset, ``auto`` or ``kokoro-onnx`` is Kokoro-82M through ONNX Runtime (the
    ``audiobook`` extra, any platform); ``kokoro`` is the same model through mlx-audio (the ``audio`` extra, Apple
    Silicon); ``none`` switches narration off. Any other name is refused as a mistake in the setting.

    A narrator that is chosen but not ready (the package or a model file is missing) is not an error: the selection
    carries no narrator and a ``reason`` with the exact fix, and the book is made without audio. The model files are
    never fetched here; ``EI_NARRATOR_MODELS`` is the folder they are kept in.
    """

    OFF: tuple[str, ...] = ("none", "off", "false", "0", "no")
    AUTO: tuple[str, ...] = ("", "auto", "kokoro-onnx")

    def __init__(
        self,
        environment: Mapping[str, str],
        home: Path | None = None,
        importer: Callable[[str], ModuleType] = importlib.import_module,
        which: Callable[[str], str | None] = shutil.which,
    ) -> None:
        """Remember the environment, the home folder, and the importer and PATH lookup used to check the setup."""
        self._environment = environment
        self._home = home or Path.home()
        self._importer = importer
        self._which = which
        self._chosen: tuple[NarratorInterface | None, str, str] | None = None

    def models(self) -> Path:
        """The folder the Kokoro model files are kept in."""
        named = self._environment.get("EI_NARRATOR_MODELS", "").strip()
        if named:
            return Path(named).expanduser()
        return self._home / ".cache" / "engineering-influence" / "kokoro"

    def narrator(self) -> NarratorInterface | None:
        """The narrator the environment asks for, or None when there is none to use."""
        return self._decision()[0]

    def reason(self) -> str:
        """Why there is no narrator, with the exact fix; empty when there is one or narration is switched off."""
        return self._decision()[1]

    def _decision(self) -> tuple[NarratorInterface | None, str, str]:
        if self._chosen is None:
            self._chosen = self._choose()
        return self._chosen

    def _choose(self) -> tuple[NarratorInterface | None, str, str]:
        """The narrator, the reason it is not ready and a summary of what a run will use."""
        name = self._environment.get("EI_NARRATOR", "").strip().lower()
        if name in self.OFF:
            return None, "", "off"
        if name == "kokoro":
            voice = self._environment.get("EI_NARRATOR_VOICE", "").strip() or "af_heart"
            return KokoroMlxNarrator(voice), "", f"Kokoro (mlx-audio), voice {voice}"
        if name not in self.AUTO:
            raise ApplicationError(
                code="NARRATOR_UNAVAILABLE",
                message=(
                    f"the narrator {name!r} is not in this build: use kokoro-onnx (the default), kokoro or none; "
                    "see docs/adr/0014-audiobook-narration-uses-kokoro-via-mlx-audio.md"
                ),
                http_status=503,
            )
        return self._onnx()

    def _onnx(self) -> tuple[NarratorInterface | None, str, str]:
        voice = self._environment.get("EI_NARRATOR_VOICE", "").strip() or "am_michael"
        speed = self._speed()
        narrator = KokoroOnnxNarrator(self.models(), voice, speed, self._importer)
        problems = self._problems(narrator)
        if problems:
            return None, problems, f"not ready: {problems}"
        return narrator, "", f"Kokoro (ONNX), voice {voice}, models in {self.models()}"

    def _speed(self) -> float:
        value = self._environment.get("EI_NARRATOR_SPEED", "").strip()
        try:
            return float(value) if value else KokoroOnnxNarrator.DEFAULT_SPEED
        except ValueError as error:
            raise ApplicationError(
                code="NARRATOR_UNAVAILABLE",
                message=f"EI_NARRATOR_SPEED {value!r} is not a number",
                http_status=503,
            ) from error

    def _problems(self, narrator: KokoroOnnxNarrator) -> str:
        parts: list[str] = []
        try:
            self._importer("kokoro_onnx")
        except ModuleNotFoundError:
            parts.append(
                "the kokoro-onnx package is not installed (uv sync --extra audiobook, or "
                "pip install 'engineering-influence[audiobook]')"
            )
        absent = narrator.missing()
        if absent:
            parts.append(
                f"{' and '.join(absent)} {'is' if len(absent) == 1 else 'are'} missing from {self.models()}: "
                f"download {' and '.join(absent)} from {KokoroOnnxNarrator.DOWNLOAD} into that folder "
                "(or point EI_NARRATOR_MODELS at the folder that has them)"
            )
        if not parts:
            return ""
        return (
            "; ".join(parts)
            + ". Narrate the finished book later with: ei book create --mode audiobook --source DIR"
        )

    def status(self) -> str:
        """One line for the person starting a run: the narrator and the packaging, or why the audio will be skipped."""
        narrator, reason, summary = self._decision()
        if narrator is None:
            return f"skipped, {reason or 'narration is switched off (EI_NARRATOR)'}"
        problem = self.encoder_problem()
        packaging = f"; MP3 and M4B packaging will be skipped, {problem}" if problem else ""
        return summary + packaging

    def encoder_problem(self) -> str | None:
        """Why the audio cannot be encoded to MP3 and M4B, or None when ffmpeg is there."""
        return FfmpegAudioEncoder(importer=self._importer, which=self._which).problem()
