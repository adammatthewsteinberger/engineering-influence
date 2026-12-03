# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).

"""KokoroOnnxNarrator: the engine is loaded on first use from two model files, and a missing file or package is a clear
failure of the segment, not a crash at start-up."""

from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.narration.kokoro_onnx_narrator import KokoroOnnxNarrator


class Engine:
    def __init__(self, model: str, voices: str) -> None:
        self.paths = (model, voices)
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def create(self, text: str, **options: Any) -> tuple[Any, int]:
        self.calls.append((text, options))
        return np.array([0.0, 0.5, -0.5], dtype="float64"), 24_000


def fake_package(name: str) -> ModuleType:
    module = ModuleType(name)
    module.Kokoro = Engine  # type: ignore[attr-defined]
    return module


def models(folder: Path, *names: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        (folder / name).write_bytes(b"x")
    return folder


BOTH = (KokoroOnnxNarrator.MODEL, KokoroOnnxNarrator.VOICES)


def test_missing_names_the_model_files_that_are_not_there(tmp_path: Path) -> None:
    narrator = KokoroOnnxNarrator(models(tmp_path / "m", KokoroOnnxNarrator.MODEL))
    assert narrator.missing() == (KokoroOnnxNarrator.VOICES,)
    assert KokoroOnnxNarrator(models(tmp_path / "all", *BOTH)).missing() == ()


def test_a_segment_is_read_as_float_samples_and_the_engine_is_loaded_once(tmp_path: Path) -> None:
    folder = models(tmp_path / "m", *BOTH)
    narrator = KokoroOnnxNarrator(folder, "af_sky", 1.1, fake_package)
    first = narrator.narrate("Hello there.")
    second = narrator.narrate("Again.")
    assert first.sample_rate == 24_000 and list(first.samples) == [0.0, 0.5, -0.5]
    assert second.sample_rate == 24_000
    engine = narrator._engine
    assert engine.paths == (str(folder / BOTH[0]), str(folder / BOTH[1]))
    assert [call[0] for call in engine.calls] == ["Hello there.", "Again."]
    assert engine.calls[0][1] == {"voice": "af_sky", "speed": 1.1, "lang": "en-us"}


def test_a_missing_model_file_fails_the_segment_with_the_files_named(tmp_path: Path) -> None:
    narrator = KokoroOnnxNarrator(tmp_path / "empty", importer=fake_package)
    with pytest.raises(ApplicationError) as error:
        narrator.narrate("Hello.")
    assert error.value.code == "NARRATION_FAILED"
    assert BOTH[0] in error.value.message and BOTH[1] in error.value.message


def test_a_missing_package_fails_the_segment_and_says_so(tmp_path: Path) -> None:
    def absent(name: str) -> ModuleType:
        raise ModuleNotFoundError(name=name)

    narrator = KokoroOnnxNarrator(models(tmp_path / "m", *BOTH), importer=absent)
    with pytest.raises(ApplicationError) as error:
        narrator.narrate("Hello.")
    assert error.value.code == "NARRATION_FAILED" and "kokoro-onnx" in error.value.message
