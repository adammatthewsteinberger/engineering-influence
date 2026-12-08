from collections.abc import Callable

from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.models.quality_issue import QualityIssue
from engineering_influence.services.range_checker import RangeChecker

BuildScore = Callable[..., Score]
checker = RangeChecker()
TENOR = VoiceProfile(
    VoicePart.TENOR, Pitch.parse("C3"), Pitch.parse("C5"), Pitch.parse("E3"), Pitch.parse("G4")
)  # hard 48-72, safe 52-67


def run(build: BuildScore, midis: list[int], **kwargs: object) -> dict[str, QualityIssue]:
    notes = [(m, n * 480, 480, n) for n, m in enumerate(midis)]
    return {i.code: i for i in checker.check(build(notes, **kwargs), TENOR)}


def test_a_melody_inside_the_safe_range_is_clean(build_score: BuildScore) -> None:
    assert run(build_score, [60, 62, 64, 62, 60]) == {}


def test_every_issue_names_the_range_stage(build_score: BuildScore) -> None:
    assert {i.stage for i in run(build_score, [80, 80]).values()} == {"range"}


def test_a_note_beyond_the_hard_range_blocks(build_score: BuildScore) -> None:
    found = run(build_score, [60, 80, 60])
    assert found["RANGE_HARD"].blocking
    assert "tenor voice can sing (C3 to C5), first G#5 in bar 1" in found["RANGE_HARD"].detail
    assert "RANGE_SAFE" not in found


def test_a_note_beyond_the_safe_range_only_warns(build_score: BuildScore) -> None:
    found = run(build_score, [60, 70, 60])
    assert not found["RANGE_SAFE"].blocking
    assert "RANGE_HARD" not in found


def test_a_tessitura_that_leaves_the_safe_range_warns(build_score: BuildScore) -> None:
    found = run(build_score, [67, 67, 67, 58])
    assert not found["RANGE_TESSITURA"].blocking
    assert "RANGE_SAFE" not in found


def chorus_form() -> list[tuple[SectionLabel, int]]:
    return [(SectionLabel.VERSE, 1), (SectionLabel.CHORUS, 1)]


def test_a_hook_spanning_more_than_seven_semitones_warns(build_score: BuildScore) -> None:
    notes = [(60, 0, 480, 0), (62, 1920, 480, 1), (62 + 9, 2400, 480, 2)]
    found = {i.code: i for i in checker.check(build_score(notes, form=chorus_form()), TENOR)}
    assert "spans 9 semitones" in found["RANGE_HOOK"].detail


def test_a_hook_spanning_five_to_seven_semitones_is_fine(build_score: BuildScore) -> None:
    notes = [(60, 0, 480, 0), (58, 1920, 480, 1), (64, 2400, 480, 2)]
    found = {i.code for i in checker.check(build_score(notes, form=chorus_form()), TENOR)}
    assert "RANGE_HOOK" not in found


def test_a_chorus_with_no_notes_has_no_hook_to_judge(build_score: BuildScore) -> None:
    notes = [(60, 0, 480, 0), (62, 480, 480, 1)]
    found = {i.code for i in checker.check(build_score(notes, form=chorus_form()), TENOR)}
    assert "RANGE_HOOK" not in found


def test_a_song_with_no_chorus_has_no_hook_to_judge(build_score: BuildScore) -> None:
    assert "RANGE_HOOK" not in run(build_score, [60, 62])


def test_a_melody_that_jumps_about_warns(build_score: BuildScore) -> None:
    found = run(build_score, [55, 65, 55, 65, 55, 65])
    assert "average interval is 10.0" in found["RANGE_MEAN_INTERVAL"].detail


def test_leaps_away_from_the_centre_warn_when_there_are_several(build_score: BuildScore) -> None:
    found = run(build_score, [60, 66, 60, 66, 60, 66, 60])
    assert "3 leaps" in found["RANGE_OUTWARD_LEAP"].detail


def test_a_few_outward_leaps_are_fine(build_score: BuildScore) -> None:
    assert "RANGE_OUTWARD_LEAP" not in run(build_score, [60, 66, 60, 66, 60, 60, 60])


def test_one_note_has_no_intervals(build_score: BuildScore) -> None:
    assert run(build_score, [60]) == {}
