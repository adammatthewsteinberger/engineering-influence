import pytest

from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.models.music.voice_profile import VoiceProfile


def baritone(**changes: Pitch) -> VoiceProfile:
    fields = {
        "hard_low": Pitch.parse("A2"),
        "hard_high": Pitch.parse("G4"),
        "safe_low": Pitch.parse("C3"),
        "safe_high": Pitch.parse("E4"),
    }
    fields.update(changes)
    return VoiceProfile(VoicePart.BARITONE, **fields)


def test_membership_in_the_hard_and_safe_ranges_includes_the_edges() -> None:
    voice = baritone()
    assert voice.contains_hard(Pitch.parse("A2")) and voice.contains_hard(Pitch.parse("G4"))
    assert not voice.contains_hard(Pitch.parse("G#4")) and not voice.contains_hard(
        Pitch.parse("G#2")
    )
    assert voice.contains_safe(Pitch.parse("C3")) and voice.contains_safe(Pitch.parse("E4"))
    assert not voice.contains_safe(Pitch.parse("F4"))


def test_a_hard_range_upside_down_is_refused_for_that_reason() -> None:
    with pytest.raises(ValueError, match="hard range's low note"):
        baritone(hard_low=Pitch.parse("A5"))


def test_a_safe_range_upside_down_is_refused_for_that_reason() -> None:
    with pytest.raises(ValueError, match="safe range's low note"):
        baritone(safe_low=Pitch.parse("F4"), safe_high=Pitch.parse("E4"))


def test_the_safe_range_must_sit_inside_the_hard_range() -> None:
    with pytest.raises(ValueError, match="sits inside"):
        baritone(safe_high=Pitch.parse("A4"))
    with pytest.raises(ValueError, match="sits inside"):
        baritone(safe_low=Pitch.parse("G2"))
