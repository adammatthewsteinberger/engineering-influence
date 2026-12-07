"""AudioFacts, LoudnessMeasurement and MixStem refuse readings and settings that cannot be true."""

from math import inf, nan

import pytest

from engineering_influence.models.music.audio_facts import AudioFacts
from engineering_influence.models.music.loudness_measurement import LoudnessMeasurement
from engineering_influence.models.music.mix_stem import MixStem


def facts(**changes: object) -> AudioFacts:
    values: dict[str, object] = {
        "seconds": 10.0,
        "sample_rate": 44100,
        "channels": 2,
        "peak": 0.5,
        "clipped_samples": 0,
        "longest_silence_seconds": 0.0,
        "non_finite_samples": 0,
    }
    return AudioFacts(**{**values, **changes})  # type: ignore[arg-type]


def test_facts_of_a_real_file_are_kept() -> None:
    assert facts(peak=1.2, clipped_samples=3).peak == 1.2


@pytest.mark.parametrize(
    "changes",
    [
        {"seconds": 0.0},
        {"seconds": nan},
        {"seconds": inf},
        {"sample_rate": 0},
        {"channels": 0},
        {"peak": -0.1},
        {"peak": nan},
        {"clipped_samples": -1},
        {"non_finite_samples": -1},
        {"longest_silence_seconds": -1.0},
        {"longest_silence_seconds": 11.0},
        {"sample_rate": 44100.0},
        {"channels": True},
        {"seconds": "ten"},
    ],
)
def test_facts_that_cannot_be_true_are_refused(changes: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="audio facts"):
        facts(**changes)


def test_a_loudness_measurement_is_finite_numbers() -> None:
    assert LoudnessMeasurement(-14.0, -1.2, -9.0).integrated == -14.0


@pytest.mark.parametrize("bad", [nan, inf, -inf, True, "loud"])
def test_a_loudness_that_is_not_a_finite_number_is_refused(bad: object) -> None:
    for position in range(3):
        values: list[object] = [-14.0, -1.0, -9.0]
        values[position] = bad
        with pytest.raises(ValueError, match="finite numbers"):
            LoudnessMeasurement(*values)  # type: ignore[arg-type]


def test_a_stem_has_a_name_sound_and_a_sane_gain() -> None:
    assert MixStem("drums", b"x", -6.0).gain_db == -6.0
    assert MixStem("vocal", b"x", 24).gain_db == 24


@pytest.mark.parametrize(
    "args",
    [(" ", b"x", 0.0), ("drums", b"", 0.0), (3, b"x", 0.0)],
)
def test_an_unnamed_or_empty_stem_is_refused(args: tuple[object, bytes, float]) -> None:
    with pytest.raises(ValueError, match="name and sound"):
        MixStem(*args)  # type: ignore[arg-type]


@pytest.mark.parametrize("gain", [25.0, -61.0, nan, inf, True, "loud"])
def test_a_gain_outside_the_range_is_refused(gain: object) -> None:
    with pytest.raises(ValueError, match="gain"):
        MixStem("drums", b"x", gain)  # type: ignore[arg-type]
