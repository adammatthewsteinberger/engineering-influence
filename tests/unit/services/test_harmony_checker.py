from collections.abc import Callable

import pytest

from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.services.harmony_checker import HarmonyChecker
from engineering_influence.services.metric_grid import MetricGrid

BuildScore = Callable[..., Score]
checker = HarmonyChecker(MetricGrid())
BAR = 1920


def codes(score: Score) -> dict[str, str]:
    return {i.code: i.detail for i in checker.check(score)}


def strong_notes(build: BuildScore, midis: list[int], **kwargs: object) -> Score:
    """One note on the first beat of each bar."""
    return build([(m, n * BAR, 480, n) for n, m in enumerate(midis)], **kwargs)


def test_a_melody_on_chord_tones_is_clean(build_score: BuildScore) -> None:
    assert codes(strong_notes(build_score, [60, 64, 67, 60])) == {}


def test_every_issue_is_a_warning_in_the_harmony_stage(build_score: BuildScore) -> None:
    found = checker.check(strong_notes(build_score, [62, 65, 69, 71]))
    assert found
    assert {(i.stage, i.blocking) for i in found} == {("harmony", False)}


def test_strong_beats_off_the_chord_warn(build_score: BuildScore) -> None:
    found = codes(strong_notes(build_score, [62, 65, 69, 71]))
    assert "only 0 of 4 notes on strong beats" in found["HARMONY_CHORD_TONES"]


def test_weak_beat_notes_are_not_judged(build_score: BuildScore) -> None:
    notes = [(62, n * BAR + 480, 480, n) for n in range(5)]
    assert "HARMONY_CHORD_TONES" not in codes(build_score(notes))


def test_a_few_strong_notes_are_not_judged(build_score: BuildScore) -> None:
    assert "HARMONY_CHORD_TONES" not in codes(strong_notes(build_score, [62, 65, 69]))


def test_the_bass_note_of_a_slash_chord_is_a_chord_tone(build_score: BuildScore) -> None:
    chords = [("C/F", n * BAR, BAR) for n in range(4)]
    score = strong_notes(build_score, [65, 65, 65, 65], chords=chords)
    assert "HARMONY_CHORD_TONES" not in codes(score)


def test_a_note_with_no_chord_under_it_is_skipped(build_score: BuildScore) -> None:
    chords = [("C", 0, BAR)]
    score = strong_notes(
        build_score, [60, 62, 62, 62, 62], chords=chords, form=[(SectionLabel.VERSE, 5)]
    )
    assert "HARMONY_CHORD_TONES" not in codes(score)


def test_a_note_one_subdivision_early_is_judged_against_the_chord_it_anticipates(
    build_score: BuildScore,
) -> None:
    # bar 1 is C, bar 2 is F; the note at 1680 anticipates the F chord on 1920 and is an F chord tone
    chords = [("C", 0, BAR), ("F", BAR, BAR)]
    notes = [(60, 0, 240, 0), (69, BAR - 240, 240, 1)]
    anticipated = build_score(notes, chords=chords, form=[(SectionLabel.VERSE, 2)])
    assert "HARMONY_CHORD_TONES" not in codes(anticipated)


def chorus_score(build: BuildScore, last: int) -> Score:
    form = [(SectionLabel.VERSE, 1), (SectionLabel.CHORUS, 2)]
    notes = [(60, 0, 480, 0), (64, BAR, 480, 1), (last, 2 * BAR, 480, 2)]
    return build(notes, form=form)


def test_a_chorus_that_ends_off_the_tonic_warns(build_score: BuildScore) -> None:
    found = codes(chorus_score(build_score, 62))
    assert "1 chorus(es) end on a note other than the tonic C" in found["HARMONY_CHORUS_END"]


def test_a_chorus_that_ends_on_the_tonic_is_fine(build_score: BuildScore) -> None:
    assert "HARMONY_CHORUS_END" not in codes(chorus_score(build_score, 72))


def test_a_chorus_with_no_notes_is_not_judged(build_score: BuildScore) -> None:
    form = [(SectionLabel.VERSE, 1), (SectionLabel.CHORUS, 1)]
    assert "HARMONY_CHORUS_END" not in codes(build_score([(60, 0, 480, 0)], form=form))


def test_a_verse_may_end_off_the_tonic(build_score: BuildScore) -> None:
    assert "HARMONY_CHORUS_END" not in codes(build_score([(62, 0, 480, 0)]))


def borrowed(build: BuildScore, roots: list[str], key: tuple[str, str] = ("C", "major")) -> Score:
    chords = [(root, n * BAR, BAR) for n, root in enumerate(roots)]
    return build([(60, 0, 480, 0)], chords=chords, form=[(SectionLabel.VERSE, len(roots))], key=key)


def test_chords_outside_the_key_warn_when_there_are_many(build_score: BuildScore) -> None:
    found = codes(borrowed(build_score, ["C", "Eb", "Ab", "Bb"]))
    assert "3 chords leave the key of C major: Ab, Bb, Eb" in found["HARMONY_BORROWED"]


def test_a_couple_of_borrowed_chords_are_fine(build_score: BuildScore) -> None:
    assert "HARMONY_BORROWED" not in codes(borrowed(build_score, ["C", "Eb", "Ab", "G"]))


def test_a_minor_key_has_its_own_scale(build_score: BuildScore) -> None:
    minor = ("A", "minor")
    assert "HARMONY_BORROWED" not in codes(borrowed(build_score, ["Am", "C", "F", "G", "E"], minor))
    assert "HARMONY_BORROWED" in codes(borrowed(build_score, ["Am", "Eb", "Bb", "Db"], minor))


def test_every_chord_quality_has_its_tones() -> None:
    assert set(HarmonyChecker.TONES) == set(ChordSymbol.QUALITIES)


@pytest.mark.parametrize(
    "name, pitch_class", [("C", 0), ("F#", 6), ("Bb", 10), ("Cb", 11), ("B#", 0)]
)
def test_a_note_name_has_a_pitch_class(name: str, pitch_class: int) -> None:
    assert HarmonyChecker._pitch_class(name) == pitch_class
