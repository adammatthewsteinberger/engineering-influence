from collections.abc import Callable

import pytest

from engineering_influence.models.music.score import Score
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.quality_issue import QualityIssue
from engineering_influence.services.metric_grid import MetricGrid
from engineering_influence.services.prosody_checker import ProsodyChecker

BuildScore = Callable[..., Score]
checker = ProsodyChecker(MetricGrid())
BAR = 1920


def syl(
    text: str = "la", stress: int = 1, *, start: bool = True, end: bool = False, fn: bool = False
) -> Syllable:
    return Syllable(text, stress, fn, start, end)


def issue(issues: tuple[QualityIssue, ...], code: str) -> QualityIssue | None:
    found = [i for i in issues if i.code == code]
    return found[0] if found else None


def words(*pairs: tuple[bool, int]) -> list[tuple[Syllable, tuple[int, int]]]:
    """Two-syllable words ``(wrong, bar)``: a word with its stress on a strong beat, or inverted."""
    out: list[tuple[Syllable, tuple[int, int]]] = []
    for wrong, bar in pairs:
        stressed_at = bar * BAR + (480 if wrong else 0)
        unstressed_at = bar * BAR + (960 if wrong else 480)
        out.append((syl("wa", 1), (stressed_at, 480)))
        out.append((syl("ter", 0, start=False, end=True), (unstressed_at, 960 if wrong else 1440)))
    return out


def score_of(build: BuildScore, spec: list[tuple[Syllable, tuple[int, int]]]) -> Score:
    notes = [(60, at, ticks, index) for index, (_, (at, ticks)) in enumerate(spec)]
    return build(notes, [s for s, _ in spec])


def test_a_word_with_its_stress_on_the_strong_beat_is_clean(build_score: BuildScore) -> None:
    assert checker.check(score_of(build_score, words((False, 0), (False, 1)))) == ()


def test_every_issue_names_the_prosody_stage(build_score: BuildScore) -> None:
    found = checker.check(score_of(build_score, words((True, 0))))
    assert found
    assert {i.stage for i in found} == {"prosody"}


def test_one_inverted_word_is_only_a_warning(build_score: BuildScore) -> None:
    found = issue(
        checker.check(score_of(build_score, words((True, 0)))), "PROSODY_STRESS_INVERSION"
    )
    assert found is not None
    assert not found.blocking
    assert "1 of 1" in found.detail
    assert "'wa-ter' in bar 1" in found.detail


def test_two_inverted_words_block(build_score: BuildScore) -> None:
    found = issue(
        checker.check(score_of(build_score, words((True, 0), (True, 1)))),
        "PROSODY_STRESS_INVERSION",
    )
    assert found is not None
    assert found.blocking


def test_a_few_inversions_among_many_good_words_only_warn(build_score: BuildScore) -> None:
    spec = words(*[(n < 2, n) for n in range(12)])
    found = issue(checker.check(score_of(build_score, spec)), "PROSODY_STRESS_INVERSION")
    assert found is not None
    assert not found.blocking
    assert "2 of 12" in found.detail


def test_stress_that_lands_on_a_weak_beat_across_words_warns_when_it_is_common(
    build_score: BuildScore,
) -> None:
    spec: list[tuple[Syllable, tuple[int, int]]] = []
    for bar in range(2):
        base = bar * BAR
        spec += [(syl("rain", 1), (base + 480, 480)), (syl("the", 0, end=True), (base + 960, 480))]
    for bar in range(2, 4):
        base = bar * BAR
        spec += [(syl("the", 0), (base + 960, 480)), (syl("rain", 1, end=True), (base + 1440, 480))]
    found = issue(checker.check(score_of(build_score, spec)), "PROSODY_STRESS_MISMATCH")
    assert found is not None
    assert not found.blocking
    assert "4 of 4" in found.detail


def test_a_stress_mismatch_needs_several_of_them(build_score: BuildScore) -> None:
    spec = [(syl("rain", 1), (480, 480)), (syl("the", 0, end=True), (960, 480))]
    assert issue(checker.check(score_of(build_score, spec)), "PROSODY_STRESS_MISMATCH") is None


def test_a_rest_inside_a_word_blocks(build_score: BuildScore) -> None:
    spec = [(syl("wa", 1), (0, 480)), (syl("ter", 0, start=False, end=True), (960, 480))]
    found = issue(checker.check(score_of(build_score, spec)), "PROSODY_REST_IN_WORD")
    assert found is not None
    assert found.blocking
    assert "'wa-ter' in bar 1" in found.detail


def test_a_rest_between_words_is_fine(build_score: BuildScore) -> None:
    spec = [(syl("wa", 1), (0, 480)), (syl("ter", 0, end=True), (960, 480))]
    assert issue(checker.check(score_of(build_score, spec)), "PROSODY_REST_IN_WORD") is None


def strong(function: bool, count: int = 5) -> list[tuple[Syllable, tuple[int, int]]]:
    return [(syl("x", 0 if function else 1, fn=function), (n * BAR, 480)) for n in range(count)]


def test_content_words_should_land_on_strong_beats(build_score: BuildScore) -> None:
    found = issue(checker.check(score_of(build_score, strong(True))), "PROSODY_CONTENT_ON_BEAT")
    assert found is not None
    assert not found.blocking
    assert "0%" in found.detail


def test_content_words_on_strong_beats_are_fine(build_score: BuildScore) -> None:
    assert (
        issue(checker.check(score_of(build_score, strong(False))), "PROSODY_CONTENT_ON_BEAT")
        is None
    )


def test_a_few_strong_syllables_are_not_judged(build_score: BuildScore) -> None:
    spec = strong(True, 3)
    assert issue(checker.check(score_of(build_score, spec)), "PROSODY_CONTENT_ON_BEAT") is None


def test_a_long_note_on_an_unstressed_syllable_warns(build_score: BuildScore) -> None:
    spec = [
        (syl("wa", 1), (0, 480)),
        (syl("ter", 0, start=False), (480, 960)),
        (syl("x", 1, end=True), (1440, 480)),
    ]
    found = issue(checker.check(score_of(build_score, spec)), "PROSODY_LONG_WEAK_NOTE")
    assert found is not None
    assert "bar 1" in found.detail


def test_a_long_note_on_the_last_syllable_of_a_line_is_fine(build_score: BuildScore) -> None:
    spec = [(syl("wa", 1), (0, 480)), (syl("ter", 0, start=False, end=True), (480, 1440))]
    assert issue(checker.check(score_of(build_score, spec)), "PROSODY_LONG_WEAK_NOTE") is None


def lines(count: int, gap: int) -> list[tuple[Syllable, tuple[int, int]]]:
    return [(syl("la", 1, end=True), (n * (480 + gap), 480)) for n in range(count)]


def test_lines_that_run_together_warn(build_score: BuildScore) -> None:
    found = issue(checker.check(score_of(build_score, lines(6, 0))), "PROSODY_NO_BREATH")
    assert found is not None
    assert "5 of 5" in found.detail


def test_lines_with_a_rest_between_them_are_fine(build_score: BuildScore) -> None:
    assert issue(checker.check(score_of(build_score, lines(6, 480))), "PROSODY_NO_BREATH") is None


def test_a_few_lines_are_not_judged_for_breath(build_score: BuildScore) -> None:
    assert issue(checker.check(score_of(build_score, lines(3, 0))), "PROSODY_NO_BREATH") is None


def phrases(final: int) -> list[tuple[Syllable, tuple[int, int]]]:
    spec: list[tuple[Syllable, tuple[int, int]]] = []
    for n in range(2):
        base = n * 2 * BAR
        spec += [(syl("la", 1), (base, 480)), (syl("la", 1, end=True), (base + 480, final))]
    return spec


def test_phrase_ends_that_are_not_held_warn(build_score: BuildScore) -> None:
    found = issue(checker.check(score_of(build_score, phrases(480))), "PROSODY_PHRASE_FINAL_SHORT")
    assert found is not None
    assert "1.0 times" in found.detail


def test_held_phrase_ends_are_fine(build_score: BuildScore) -> None:
    assert (
        issue(checker.check(score_of(build_score, phrases(1440))), "PROSODY_PHRASE_FINAL_SHORT")
        is None
    )


def test_one_phrase_is_not_judged_for_its_ending(build_score: BuildScore) -> None:
    spec = [(syl("la", 1), (0, 480)), (syl("la", 1, end=True), (480, 480))]
    assert issue(checker.check(score_of(build_score, spec)), "PROSODY_PHRASE_FINAL_SHORT") is None


def test_lines_of_one_syllable_have_no_middle_to_compare(build_score: BuildScore) -> None:
    spec = [(syl("la", 1, end=True), (0, 480)), (syl("la", 1, end=True), (960, 480))]
    assert issue(checker.check(score_of(build_score, spec)), "PROSODY_PHRASE_FINAL_SHORT") is None


@pytest.mark.parametrize("tick", [1680])
def test_a_note_one_subdivision_early_counts_as_on_the_beat(
    build_score: BuildScore, tick: int
) -> None:
    # "wa" is anticipated one eighth before bar 2; it is heard on the strong beat, so "ter" on the
    # weak beat after it is not an inversion
    spec = [(syl("wa", 1), (tick, 240)), (syl("ter", 0, start=False, end=True), (1920 + 480, 480))]
    assert issue(checker.check(score_of(build_score, spec)), "PROSODY_STRESS_INVERSION") is None


def test_a_tie_over_the_beat_still_anticipates_it(build_score: BuildScore) -> None:
    # "a-way": a on beat 3, "way" an eighth early and tied over the barline as a held note
    spec = [
        (60, 1440, 240, 0),
        (60, 1680, 240, 1),
        (60, 1920, 960, None),
        (60, 2880, 480, 2),
    ]
    sylls = [syl("a", 0), syl("way", 1, start=False), syl("la", 1, end=True)]
    found = checker.check(build_score(spec, sylls))
    assert issue(found, "PROSODY_STRESS_INVERSION") is None


def test_a_long_unstressed_syllable_counts_its_held_notes(build_score: BuildScore) -> None:
    spec = [(60, 0, 480, 0), (60, 480, 960, 1), (60, 1440, 960, None), (60, 2400, 480, 2)]
    sylls = [syl("wa", 1), syl("ter", 0, start=False), syl("x", 1, end=True)]
    assert issue(checker.check(build_score(spec, sylls)), "PROSODY_LONG_WEAK_NOTE") is not None
