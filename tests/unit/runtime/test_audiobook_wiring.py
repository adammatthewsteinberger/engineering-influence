# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).

"""The audiobook settings reach the stage executors: the status line, the author's respellings and the file grouping."""

from datetime import date
from pathlib import Path
from types import ModuleType

import pytest
from smoke_rehearsal import NoSecrets

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.infrastructure.in_memory_journal import InMemoryJournal
from engineering_influence.runtime.stage_executor_runtime import StageExecutorRuntime


def runtime(environment: dict[str, str]) -> StageExecutorRuntime:
    return StageExecutorRuntime(environment, NoSecrets(), date(2026, 12, 3))


def test_the_status_line_comes_from_the_environment() -> None:
    assert runtime({"EI_NARRATOR": "none"}).audiobook_status() == (
        "skipped, narration is switched off (EI_NARRATOR)"
    )


def test_a_narrator_that_is_not_set_up_does_not_stop_the_stage_executors_being_built(
    tmp_path: Path,
) -> None:
    rt = runtime({"EI_NARRATOR_MODELS": str(tmp_path / "nothing-here")})
    rt.build(InMemoryArtifactStore(), InMemoryJournal())
    assert "audiobook" not in rt.audiobook_status() or rt.audiobook_status().startswith("skipped")
    rt.close()


def test_the_authors_respellings_are_read_from_the_file_named(tmp_path: Path) -> None:
    path = tmp_path / "say.toml"
    path.write_text('[pronunciations]\nKokoro = "ko ko ro"\n', encoding="utf-8")
    speech = runtime({"EI_NARRATOR_PRONUNCIATIONS": str(path)})._speech()
    assert speech.sentence("Kokoro reads") == "ko ko ro reads"
    assert runtime({})._speech().sentence("Kokoro reads") == "Kokoro reads"


def test_a_pronunciation_file_that_is_missing_stops_the_build_with_its_name(tmp_path: Path) -> None:
    rt = runtime({"EI_NARRATOR_PRONUNCIATIONS": str(tmp_path / "nope.toml")})
    with pytest.raises(ApplicationError) as error:
        rt.build(InMemoryArtifactStore(), InMemoryJournal())
    assert error.value.code == "PRONUNCIATIONS_INVALID"


@pytest.mark.parametrize(
    ("value", "minutes"), [("", 0.0), ("90", 90.0), ("-5", 0.0), (" 45.5 ", 45.5)]
)
def test_the_grouping_limit_is_minutes_and_never_negative(value: str, minutes: float) -> None:
    assert runtime({"EI_AUDIOBOOK_GROUP_MINUTES": value})._group_minutes() == minutes


def test_a_grouping_limit_that_is_not_a_number_is_a_mistake_in_the_setting() -> None:
    with pytest.raises(ApplicationError) as error:
        runtime({"EI_AUDIOBOOK_GROUP_MINUTES": "soon"})._group_minutes()
    assert "EI_AUDIOBOOK_GROUP_MINUTES" in error.value.message


@pytest.mark.parametrize(("value", "price"), [("", 0), ("0", 0), (" 25000 ", 25000)])
def test_the_singing_price_is_whole_micro_dollars_and_free_by_default(
    value: str, price: int
) -> None:
    assert runtime({"EI_RENDER_MICRO_USD_PER_SECOND": value})._render_price() == price


@pytest.mark.parametrize("value", ["cheap", "-1", "1.5", "²"])
def test_a_singing_price_that_is_not_a_whole_number_is_a_mistake_in_the_setting(value: str) -> None:
    with pytest.raises(ApplicationError) as error:
        runtime({"EI_RENDER_MICRO_USD_PER_SECOND": value})._render_price()
    assert "EI_RENDER_MICRO_USD_PER_SECOND" in error.value.message


def test_no_polish_program_means_no_polish_and_no_checks() -> None:
    assert runtime({})._vocal_polish() == (None, None)
    assert runtime({"EI_VOCAL_POLISH": "  "})._vocal_polish() == (None, None)


def test_a_polish_program_brings_the_checks_program_even_when_that_is_not_set() -> None:
    polisher, measurer = runtime({"EI_VOCAL_POLISH": "polish", "EI_VOCAL_QC": "qc"})._vocal_polish()
    assert polisher is not None and measurer is not None
    unchecked = runtime({"EI_VOCAL_POLISH": "polish"})._vocal_polish()[1]
    assert unchecked is not None
    with pytest.raises(ApplicationError) as error:
        unchecked.locate()
    assert error.value.code == "VOCAL_TOOL_NOT_FOUND" and "EI_VOCAL_QC" in error.value.message


class Bundled(ModuleType):
    def get_ffmpeg_exe(self) -> str:
        return "/bundled/ffmpeg"


class Unbundled(ModuleType):
    def get_ffmpeg_exe(self) -> str:
        raise RuntimeError("no binary for this platform")


def with_importer(environment: dict[str, str], found: ModuleType | None) -> StageExecutorRuntime:
    def importer(name: str) -> ModuleType:
        if found is None:
            raise ModuleNotFoundError(name)
        return found

    return StageExecutorRuntime(environment, NoSecrets(), date(2026, 12, 3), importer=importer)


def test_ffmpeg_is_the_one_named_else_the_name_the_finder_resolves() -> None:
    assert with_importer({"EI_FFMPEG": " /opt/ffmpeg "}, None)._ffmpeg() == "/opt/ffmpeg"
    assert with_importer({}, None)._ffmpeg() == "ffmpeg"


def test_ffmpeg_is_not_looked_up_when_the_stage_executors_are_built() -> None:
    asked: list[str] = []

    def importer(name: str) -> ModuleType:
        asked.append(name)
        raise AssertionError("nothing is imported at build time")

    rt = StageExecutorRuntime({}, NoSecrets(), date(2026, 12, 3), importer=importer)
    rt.mix_master()
    rt.loudness_meter()
    assert asked == []
    assert rt._ffmpeg_finder().find("ffmpeg-that-is-not-installed") is None


def test_the_mastering_tools_are_built_without_running_anything() -> None:
    rt = runtime({"EI_FFMPEG": "ffmpeg"})
    assert rt.mix_master() is not None and rt.loudness_meter() is not None
    assert rt.audio_inspector() is not None


@pytest.mark.parametrize(
    ("environment", "lufs", "peak"),
    [({}, -14.0, -1.0), ({"EI_MASTER_LUFS": " -16 ", "EI_MASTER_TRUE_PEAK": "-2.0"}, -16.0, -2.0)],
)
def test_the_mastering_targets_come_from_the_environment(
    environment: dict[str, str], lufs: float, peak: float
) -> None:
    gate = runtime(environment)._mastering_gate()
    assert (gate.target_lufs(), gate.true_peak_limit()) == (lufs, peak)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("EI_MASTER_LUFS", "loud"),
        ("EI_MASTER_TRUE_PEAK", "high"),
        ("EI_MASTER_LUFS", "-40"),
        ("EI_MASTER_TRUE_PEAK", "3"),
    ],
)
def test_a_mastering_target_that_is_not_a_sane_number_is_a_mistake_in_the_setting(
    name: str, value: str
) -> None:
    with pytest.raises(ApplicationError) as error:
        runtime({name: value})._mastering_gate()
    assert error.value.code == "MASTERING_NOT_CONFIGURED" and name in error.value.message


def test_the_release_encoder_and_the_tool_versions_are_built_without_running_anything() -> None:
    rt = runtime(
        {"EI_FFMPEG": "ffmpeg", "EI_LILYPOND": "/opt/lilypond", "EI_FLUIDSYNTH": "/opt/fluid"}
    )
    assert rt.release_encoder() is not None
    assert rt.album_tool_versions() is not None
