"""The rhythm of a sung section, set by code from the stress of its syllables, so a model only chooses pitches."""

from itertools import pairwise

import pytest

from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.metric_grid import MetricGrid
from engineering_influence.services.syllable_rhythm import SyllableRhythm

BEAT, BAR = 480, 1920
FOUR = TimeSignature(4, 4)


def line(*words: str) -> list[Syllable]:
    """A line of words written with stressed syllables in capitals and parts split by '-': 'WA-ter', 'be-LOW'."""
    sung: list[Syllable] = []
    for word in words:
        for index, part in enumerate(word.split("-")):
            sung.append(Syllable(part.lower(), 1 if part.isupper() else 0, starts_word=index == 0))
    sung[-1] = Syllable(
        sung[-1].text, sung[-1].stress, starts_word=sung[-1].starts_word, ends_line=True
    )
    return sung


def lines(*sung: list[Syllable]) -> tuple[Syllable, ...]:
    return tuple(s for one in sung for s in one)


def inversions(
    syllables: tuple[Syllable, ...], slots: tuple[tuple[int, int], ...], time: TimeSignature
) -> list[str]:
    """The in-word pairs whose stressed syllable is heard on a weaker beat, counted as the prosody check counts."""
    metric = MetricGrid()
    struck = frozenset(start for start, _ in slots)
    weights = [metric.felt(time, start, struck)[1] for start, _ in slots]
    wrong = []
    for i, (a, b) in enumerate(pairwise(syllables)):
        if a.ends_line or b.starts_word or (a.stress > 0) == (b.stress > 0):
            continue
        stressed, other = (weights[i], weights[i + 1]) if a.stress else (weights[i + 1], weights[i])
        if stressed < other:
            wrong.append(f"{a.text}-{b.text}")
    return wrong


def test_every_syllable_gets_one_slot_in_order_and_a_line_has_no_rest_inside_it() -> None:
    sung = lines(line("the", "WA-ter", "RUNS"), line("be-LOW", "the", "STONE"))
    slots = SyllableRhythm(MetricGrid()).set(sung, FOUR, 4 * BAR)
    assert len(slots) == len(sung)
    for (start, length), (following, _), syllable in zip(slots, slots[1:], sung, strict=False):
        assert length > 0
        if not syllable.ends_line:
            assert start + length == following
    assert all(start + length <= 4 * BAR for start, length in slots)


def test_a_line_ends_with_a_breath_before_the_next_line() -> None:
    sung = lines(line("the", "WA-ter", "RUNS"), line("be-LOW", "the", "STONE"))
    slots = SyllableRhythm(MetricGrid()).set(sung, FOUR, 4 * BAR)
    end_of_first = slots[3][0] + slots[3][1]
    assert slots[4][0] - end_of_first >= SyllableRhythm.BREATH
    assert 4 * BAR - (slots[-1][0] + slots[-1][1]) >= SyllableRhythm.BREATH


def test_each_line_is_given_its_share_of_the_bars() -> None:
    sung = lines(line("the", "WA-ter", "RUNS"), line("be-LOW", "the", "STONE"))
    slots = SyllableRhythm(MetricGrid()).set(sung, FOUR, 4 * BAR)
    assert slots[0][0] < 2 * BAR <= slots[4][0] < 4 * BAR


@pytest.mark.parametrize("time", [TimeSignature(4, 4), TimeSignature(3, 4), TimeSignature(6, 8)])
def test_no_stressed_syllable_inside_a_word_is_heard_on_a_weaker_beat_than_its_neighbour(
    time: TimeSignature,
) -> None:
    sung = lines(
        line("a-MAZ-ing", "GRACE", "how", "SWEET", "the", "SOUND"),
        line("that", "SAVED", "a", "WRETCH", "like", "ME"),
        line("be-LOW", "the", "RIV-er", "a-BOVE", "the", "SEA"),
        line("we", "KEEP", "the", "WA-ter", "MOV-ing", "a-ROUND"),
    )
    slots = SyllableRhythm(MetricGrid()).set(sung, time, 8 * time.ticks_per_bar)
    assert inversions(sung, slots, time) == []


def test_stressed_syllables_are_drawn_to_the_strong_beats() -> None:
    sung = lines(line("the", "WA-ter", "RUNS", "a-WAY"))
    slots = SyllableRhythm(MetricGrid()).set(sung, FOUR, 2 * BAR)
    metric = MetricGrid()
    stressed = [
        metric.weight(FOUR, start) for (start, _), s in zip(slots, sung, strict=True) if s.stress
    ]
    unstressed = [
        metric.weight(FOUR, start)
        for (start, _), s in zip(slots, sung, strict=True)
        if not s.stress
    ]
    assert sum(stressed) / len(stressed) > sum(unstressed) / len(unstressed)
    assert all(weight > 0 for weight in stressed)


def test_a_line_crowded_into_one_bar_is_set_in_sixteenths_and_still_fits() -> None:
    sung = lines(line("the", "RIV-er", "RUNS", "be-LOW", "the", "WA-ter", "LINE"))
    slots = SyllableRhythm(MetricGrid()).set(sung, FOUR, BAR)
    assert len(slots) == 10
    assert any(start % (BEAT // 2) for start, _ in slots)
    assert all(start % (BEAT // 4) == 0 for start, _ in slots)
    assert slots[-1][0] + slots[-1][1] <= BAR - SyllableRhythm.BREATH
    assert inversions(sung, slots, FOUR) == []


def test_more_lines_than_bars_share_the_bars() -> None:
    sung = lines(line("RAIN"), line("FALLS"), line("on"), line("ME"))
    slots = SyllableRhythm(MetricGrid()).set(sung, FOUR, 2 * BAR)
    starts = [start for start, _ in slots]
    assert starts == sorted(starts) and starts[1] >= BAR // 2 and starts[3] >= 3 * BAR // 2


def test_a_line_too_crowded_for_any_grid_is_still_given_one_slot_a_syllable_inside_its_share() -> (
    None
):
    sung = lines(line(*["la"] * 20))
    slots = SyllableRhythm(MetricGrid()).set(sung, FOUR, BAR // 2)
    assert len(slots) == 20
    assert all(length > 0 for _, length in slots)
    assert slots[-1][0] + slots[-1][1] <= BAR // 2
    assert [start for start, _ in slots] == sorted({start for start, _ in slots})


def test_the_last_syllable_of_a_line_is_not_left_off_the_beat_where_it_would_be_heard_early() -> (
    None
):
    sung = lines(line("we", "WALK", "a-WAY"), line("and", "SING"))
    metric = MetricGrid()
    slots = SyllableRhythm(metric).set(sung, FOUR, 2 * BAR)
    for (start, _), syllable in zip(slots, sung, strict=True):
        if syllable.ends_line:
            assert metric.felt(FOUR, start, frozenset())[0] == start


def test_the_same_words_are_always_set_the_same_way() -> None:
    sung = lines(line("the", "WA-ter", "RUNS"), line("be-LOW", "the", "STONE"))
    rhythm = SyllableRhythm(MetricGrid())
    assert rhythm.set(sung, FOUR, 4 * BAR) == rhythm.set(sung, FOUR, 4 * BAR)
