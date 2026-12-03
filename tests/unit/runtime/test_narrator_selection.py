# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).

"""The narrator for the audiobook: Kokoro through ONNX by default, mlx on request, off on request, and a setup that is
not ready is a reason with the exact fix, not an error."""

from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.narration.kokoro_mlx_narrator import KokoroMlxNarrator
from engineering_influence.infrastructure.narration.kokoro_onnx_narrator import KokoroOnnxNarrator
from engineering_influence.interfaces.narrator_interface import NarratorInterface
from engineering_influence.runtime.narrator_selector import NarratorSelector


def present(name: str) -> ModuleType:
    return ModuleType(name)


def absent(name: str) -> ModuleType:
    raise ModuleNotFoundError(name=name)


def only_kokoro(name: str) -> ModuleType:
    if name == "kokoro_onnx":
        return ModuleType(name)
    raise ModuleNotFoundError(name=name)


def with_ffmpeg(name: str) -> ModuleType:
    module = ModuleType(name)
    module.get_ffmpeg_exe = lambda: "/bundled/ffmpeg"  # type: ignore[attr-defined]
    return module


def models_in(folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "kokoro-v1.0.onnx").write_bytes(b"m")
    (folder / "voices-v1.0.bin").write_bytes(b"v")
    return folder


@dataclass
class Chosen:
    narrator: NarratorInterface | None
    reason: str
    summary: str


class Probe(NarratorSelector):
    def select_all(self) -> Chosen:
        return Chosen(*self._decision())


def selector(
    environment: dict[str, str], tmp_path: Path, importer=present, which=lambda name: None
) -> Probe:  # type: ignore[no-untyped-def]
    return Probe(environment, tmp_path, importer, which)


def test_models_default_to_a_folder_in_the_cache_and_can_be_named(tmp_path: Path) -> None:
    assert (
        selector({}, tmp_path).models() == tmp_path / ".cache" / "engineering-influence" / "kokoro"
    )
    named = {"EI_NARRATOR_MODELS": "~/somewhere"}
    assert selector(named, tmp_path).models() == Path("~/somewhere").expanduser()


@pytest.mark.parametrize("name", ["", "auto", "kokoro-onnx", " Kokoro-ONNX "])
def test_by_default_the_onnx_narrator_is_chosen_when_it_is_ready(name: str, tmp_path: Path) -> None:
    models = models_in(tmp_path / "m")
    chosen = selector(
        {"EI_NARRATOR": name, "EI_NARRATOR_MODELS": str(models)}, tmp_path
    ).select_all()
    assert isinstance(chosen.narrator, KokoroOnnxNarrator)
    assert chosen.reason == ""
    assert "am_michael" in chosen.summary and str(models) in chosen.summary
    assert chosen.narrator._speed == KokoroOnnxNarrator.DEFAULT_SPEED


def test_the_voice_and_speed_come_from_the_environment(tmp_path: Path) -> None:
    models = models_in(tmp_path / "m")
    settings = {
        "EI_NARRATOR_MODELS": str(models),
        "EI_NARRATOR_VOICE": "af_sky",
        "EI_NARRATOR_SPEED": "1.1",
    }
    chosen = selector(settings, tmp_path).select_all()
    assert isinstance(chosen.narrator, KokoroOnnxNarrator)
    assert chosen.narrator._voice == "af_sky" and chosen.narrator._speed == 1.1


def test_a_speed_that_is_not_a_number_is_a_mistake_in_the_setting(tmp_path: Path) -> None:
    with pytest.raises(ApplicationError) as error:
        selector({"EI_NARRATOR_SPEED": "fast"}, tmp_path).select_all()
    assert error.value.code == "NARRATOR_UNAVAILABLE" and "EI_NARRATOR_SPEED" in error.value.message


def test_a_missing_package_and_missing_models_are_one_reason_with_both_fixes(
    tmp_path: Path,
) -> None:
    chosen = selector({"EI_NARRATOR_MODELS": str(tmp_path / "none")}, tmp_path, absent).select_all()
    assert chosen.narrator is None
    assert "uv sync --extra audiobook" in chosen.reason
    assert "kokoro-v1.0.onnx and voices-v1.0.bin are missing" in chosen.reason
    assert KokoroOnnxNarrator.DOWNLOAD in chosen.reason
    assert "ei book create --mode audiobook --source DIR" in chosen.reason
    assert chosen.summary.startswith("not ready")


def test_one_missing_model_file_is_named_alone(tmp_path: Path) -> None:
    models = models_in(tmp_path / "m")
    (models / "voices-v1.0.bin").unlink()
    chosen = selector({"EI_NARRATOR_MODELS": str(models)}, tmp_path).select_all()
    assert chosen.narrator is None
    assert (
        "voices-v1.0.bin is missing" in chosen.reason and "kokoro-onnx package" not in chosen.reason
    )


@pytest.mark.parametrize("name", ["none", "off", "False", "0", "no"])
def test_narration_can_be_switched_off(name: str, tmp_path: Path) -> None:
    chosen = selector({"EI_NARRATOR": name}, tmp_path).select_all()
    assert chosen.narrator is None and chosen.reason == "" and chosen.summary == "off"


def test_kokoro_is_the_mlx_narrator_with_its_voice(tmp_path: Path) -> None:
    named = selector(
        {"EI_NARRATOR": "kokoro", "EI_NARRATOR_VOICE": "bf_emma"}, tmp_path
    ).select_all()
    assert isinstance(named.narrator, KokoroMlxNarrator) and named.narrator._voice == "bf_emma"
    default = selector({"EI_NARRATOR": "kokoro"}, tmp_path).select_all()
    assert isinstance(default.narrator, KokoroMlxNarrator) and default.narrator._voice == "af_heart"


def test_any_other_narrator_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ApplicationError) as error:
        selector({"EI_NARRATOR": "piper"}, tmp_path).select_all()
    assert error.value.code == "NARRATOR_UNAVAILABLE"
    assert "kokoro-onnx" in error.value.message


def test_the_encoder_problem_is_ffmpeg_missing(tmp_path: Path) -> None:
    assert selector({}, tmp_path, with_ffmpeg).encoder_problem() is None
    problem = selector({}, tmp_path, absent).encoder_problem()
    assert problem is not None and "ffmpeg" in problem
    assert selector({}, tmp_path, absent, lambda name: "/bin/ffmpeg").encoder_problem() is None


def test_the_status_line_says_what_the_audiobook_phase_will_do(tmp_path: Path) -> None:
    models = models_in(tmp_path / "m")
    ready = {"EI_NARRATOR_MODELS": str(models)}
    assert (
        selector(ready, tmp_path, with_ffmpeg)
        .status()
        .startswith("Kokoro (ONNX), voice am_michael")
    )
    assert (
        "; MP3 and M4B packaging will be skipped, no ffmpeg"
        in selector(ready, tmp_path, only_kokoro).status()
    )
    off = selector({"EI_NARRATOR": "none"}, tmp_path).status()
    assert off == "skipped, narration is switched off (EI_NARRATOR)"
    broken = selector({"EI_NARRATOR_MODELS": str(tmp_path / "x")}, tmp_path, absent).status()
    assert broken.startswith("skipped, the kokoro-onnx package is not installed")


def test_the_selector_answers_the_same_question_the_same_way_each_time(tmp_path: Path) -> None:
    chosen = selector({"EI_NARRATOR": "kokoro"}, tmp_path)
    assert chosen.narrator() is chosen.narrator() and chosen.reason() == ""
