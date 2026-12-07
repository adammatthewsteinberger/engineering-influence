from collections.abc import Callable

from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.quality_issue import QualityIssue
from engineering_influence.services.form_checker import FormChecker

BuildScore = Callable[..., Score]
checker = FormChecker()


def song(build: BuildScore, bars: int, **kwargs: object) -> Score:
    """A song of ``bars`` 4/4 bars at 120 bpm (two seconds a bar) with one note at the start."""
    return build([(60, 0, 480, 0)], form=[(SectionLabel.VERSE, bars)], **kwargs)


def run(score: Score) -> dict[str, QualityIssue]:
    return {i.code: i for i in checker.check(score)}


def test_a_song_of_the_right_length_is_clean(build_score: BuildScore) -> None:
    assert run(song(build_score, 90)) == {}


def test_every_issue_names_the_form_stage(build_score: BuildScore) -> None:
    assert {i.stage for i in run(song(build_score, 10)).values()} == {"form"}


def test_a_song_under_ninety_seconds_blocks(build_score: BuildScore) -> None:
    found = run(song(build_score, 40))["FORM_TOO_SHORT"]
    assert found.blocking
    assert "1:20" in found.detail


def test_a_song_over_six_minutes_blocks(build_score: BuildScore) -> None:
    found = run(song(build_score, 200))["FORM_TOO_LONG"]
    assert found.blocking
    assert "6:40" in found.detail


def test_a_song_outside_the_pop_band_only_warns(build_score: BuildScore) -> None:
    found = run(song(build_score, 60))["FORM_LENGTH"]
    assert not found.blocking
    assert "2:00" in found.detail


def chorus_at(build: BuildScore, verse_bars: int) -> Score:
    form = [(SectionLabel.VERSE, verse_bars), (SectionLabel.CHORUS, 90 - verse_bars)]
    return build([(60, 0, 480, 0)], form=form)


def test_a_chorus_that_comes_too_early_warns(build_score: BuildScore) -> None:
    found = run(chorus_at(build_score, 8))["FORM_FIRST_CHORUS"]
    assert not found.blocking
    assert "0:16" in found.detail


def test_a_chorus_that_comes_too_late_warns(build_score: BuildScore) -> None:
    assert "0:52" in run(chorus_at(build_score, 26))["FORM_FIRST_CHORUS"].detail


def test_a_chorus_between_thirty_and_fifty_seconds_is_fine(build_score: BuildScore) -> None:
    assert "FORM_FIRST_CHORUS" not in run(chorus_at(build_score, 20))


def test_a_late_vocal_entry_warns(build_score: BuildScore) -> None:
    late = build_score([(60, 5760, 480, 0)], form=[(SectionLabel.VERSE, 90)])
    found = run(late)["FORM_LATE_ENTRY"]
    assert not found.blocking
    assert "0:06" in found.detail


def test_a_vocal_entry_within_five_seconds_is_fine(build_score: BuildScore) -> None:
    assert "FORM_LATE_ENTRY" not in run(song(build_score, 90))
