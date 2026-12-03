# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Narrates a segment with Kokoro-82M through ONNX Runtime (the ``kokoro-onnx`` package), in this process."""

import importlib
from array import array
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any, ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.narrator_interface import NarratorInterface
from engineering_influence.models.narration import Narration


class KokoroOnnxNarrator(NarratorInterface):
    """One voice of Kokoro-82M (Apache-2.0 weights), read on the CPU or the GPU ONNX Runtime finds, at 24 kHz.

    Two model files are needed, ``kokoro-v1.0.onnx`` and ``voices-v1.0.bin``, in ``models``. They are not part of the
    package and are never fetched by it: ``missing()`` says which are absent, and ``DOWNLOAD`` says where a person
    gets them. The engine is loaded the first time a segment is narrated, so building the narrator costs nothing and
    a missing model file is reported as ``NARRATION_FAILED`` for that segment, not as a crash at start-up.

    ``importer`` loads the ``kokoro_onnx`` module; a test hands in a fake one.
    """

    MODEL: ClassVar[str] = "kokoro-v1.0.onnx"
    VOICES: ClassVar[str] = "voices-v1.0.bin"
    DOWNLOAD: ClassVar[str] = (
        "https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0"
    )
    LANGUAGE: ClassVar[str] = "en-us"
    DEFAULT_SPEED: ClassVar[float] = 0.97

    def __init__(
        self,
        models: Path,
        voice: str = "am_michael",
        speed: float = DEFAULT_SPEED,
        importer: Callable[[str], ModuleType] = importlib.import_module,
    ) -> None:
        """Remember the folder of model files, the voice, the speed and the importer; load nothing yet."""
        self._models = models
        self._voice = voice
        self._speed = speed
        self._importer = importer
        self._engine: Any = None

    def missing(self) -> tuple[str, ...]:
        """The model files that are not in the models folder."""
        return tuple(
            name for name in (self.MODEL, self.VOICES) if not (self._models / name).is_file()
        )

    def narrate(self, text: str) -> Narration:
        """Narrate the text and return it as float samples at the engine's sample rate."""
        samples, rate = self._load().create(
            text, voice=self._voice, speed=self._speed, lang=self.LANGUAGE
        )
        pcm = array("f")
        pcm.frombytes(samples.astype("float32").tobytes())
        return Narration(int(rate), pcm)

    def _load(self) -> Any:
        if self._engine is None:
            absent = self.missing()
            if absent:
                raise self._failed(
                    f"model files are missing from {self._models}: {', '.join(absent)}"
                )
            try:
                module = self._importer("kokoro_onnx")
            except ModuleNotFoundError as error:
                raise self._failed("the kokoro-onnx package is not installed") from error
            self._engine = module.Kokoro(
                str(self._models / self.MODEL), str(self._models / self.VOICES)
            )
        return self._engine

    @staticmethod
    def _failed(reason: str) -> ApplicationError:
        return ApplicationError(
            code="NARRATION_FAILED",
            message=f"the narrator could not read a segment: {reason}",
            http_status=502,
        )
