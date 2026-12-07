"""The mastering gate: what blocks a mix or a master, and what only warns."""

import pytest

from engineering_influence.models.music.audio_facts import AudioFacts
from engineering_influence.models.music.loudness_measurement import LoudnessMeasurement
from engineering_influence.services.mastering_gate import MasteringGate
from engineering_influence.services.mix_levels import MixLevels


def facts(**changes: object) -> AudioFacts:
    values: dict[str, object] = {
        "seconds": 180.0,
        "sample_rate": 44100,
        "channels": 2,
        "peak": 0.5,
        "clipped_samples": 0,
        "longest_silence_seconds": 0.0,
        "non_finite_samples": 0,
    }
    return AudioFacts(**{**values, **changes})  # type: ignore[arg-type]


def codes(issues: tuple[object, ...]) -> list[str]:
    return [i.code for i in issues]  # type: ignore[attr-defined]


GOOD = LoudnessMeasurement(-14.0, -2.0, -10.0)


def test_the_defaults_are_spotifys_reference() -> None:
    gate = MasteringGate()
    assert (gate.target_lufs(), gate.true_peak_limit()) == (-14.0, -1.0)


@pytest.mark.parametrize(
    ("lufs", "peak"),
    [
        (-31.0, -1.0),
        (-4.0, -1.0),
        (float("nan"), -1.0),
        (-14.0, 1.0),
        (-14.0, -7.0),
        (-14.0, float("inf")),
    ],
)
def test_a_target_outside_the_sane_range_is_refused(lufs: float, peak: float) -> None:
    with pytest.raises(ValueError, match="-"):
        MasteringGate(lufs, peak)


def test_a_good_mix_and_a_good_master_have_nothing_to_say() -> None:
    assert MasteringGate().mix(facts()) == ()
    assert MasteringGate().master(facts(), GOOD) == ()


def test_a_mix_with_bad_samples_or_long_silence_or_no_sound_is_blocked() -> None:
    gate = MasteringGate()
    assert codes(gate.mix(facts(non_finite_samples=2))) == ["NON_FINITE"]
    assert codes(gate.mix(facts(longest_silence_seconds=6.5))) == ["LONG_SILENCE"]
    assert codes(gate.mix(facts(longest_silence_seconds=6.0))) == []
    assert codes(gate.mix(facts(peak=0.0, longest_silence_seconds=0.0))) == ["MIX_SILENT"]
    assert all(i.blocking for i in gate.mix(facts(non_finite_samples=2, peak=0.0)))


def test_a_master_is_blocked_by_clipping_a_high_true_peak_bad_samples_and_silence() -> None:
    gate = MasteringGate()
    assert codes(gate.master(facts(clipped_samples=4), GOOD)) == ["CLIPPING"]
    loud = LoudnessMeasurement(-14.0, -0.5, -10.0)
    assert codes(gate.master(facts(), loud)) == ["TRUE_PEAK"]
    assert gate.master(facts(), LoudnessMeasurement(-14.0, -1.0, -10.0)) == ()
    assert codes(gate.master(facts(non_finite_samples=1), GOOD)) == ["NON_FINITE"]
    assert codes(gate.master(facts(longest_silence_seconds=9.0), GOOD)) == ["LONG_SILENCE"]
    assert all(i.blocking for i in gate.master(facts(clipped_samples=1), loud))


def test_loudness_off_the_target_and_an_over_compressed_master_only_warn() -> None:
    gate = MasteringGate()
    off = gate.master(facts(), LoudnessMeasurement(-12.5, -2.0, -10.0))
    assert codes(off) == ["LOUDNESS_OFF_TARGET"] and not off[0].blocking
    assert gate.master(facts(), LoudnessMeasurement(-14.9, -2.0, -10.0)) == ()
    squashed = gate.master(facts(), LoudnessMeasurement(-14.0, -2.0, -7.0))
    assert codes(squashed) == ["OVER_COMPRESSED"] and not squashed[0].blocking


def test_a_target_of_another_loudness_moves_the_band() -> None:
    gate = MasteringGate(-16.0, -2.0)
    assert gate.master(facts(), LoudnessMeasurement(-16.0, -2.5, -12.0)) == ()
    assert codes(gate.master(facts(), LoudnessMeasurement(-14.0, -2.5, -12.0))) == [
        "LOUDNESS_OFF_TARGET"
    ]
    assert codes(gate.master(facts(), LoudnessMeasurement(-16.0, -1.5, -12.0))) == ["TRUE_PEAK"]


def test_masters_more_than_one_and_a_half_lu_apart_warn() -> None:
    gate = MasteringGate()
    assert gate.album([-14.0, -14.4, -13.6]) == ()
    assert gate.album([]) == ()
    assert gate.album([-14.0]) == ()
    spread = gate.album([-14.0, -15.6])
    assert codes(spread) == ["ALBUM_LOUDNESS_SPREAD"] and not spread[0].blocking


def test_the_voice_sits_on_top_and_the_band_under_it() -> None:
    levels = MixLevels()
    assert [levels.gain_db(p) for p in ("vocal", "drums", "bass", "piano", "synth_pad")] == [
        0.0,
        -6.0,
        -6.0,
        -9.0,
        -9.0,
    ]
