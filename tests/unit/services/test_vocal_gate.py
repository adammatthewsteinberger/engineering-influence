"""VocalGate: a polished take replaces the guide only if it keeps the notes, the words and the voice."""

from dataclasses import replace

import pytest
from amazing_grace import amazing_grace

from engineering_influence.models.music.pitch_track import PitchTrack
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.vocal_measure import VocalMeasure
from engineering_influence.services.vocal_gate import VocalGate

gate = VocalGate()
LYRIC = "amazing grace how sweet the sound"
VOICE = (1.0, 0.0, 0.0)
STEP = 0.01


def sung(
    score: Score, cents: dict[int, float] | None = None, silent: set[int] | None = None
) -> PitchTrack:
    """A pitch track that sings each note exactly, a given number of cents off, or not at all."""
    frames = [0.0] * (int(score.seconds / STEP) + 1)
    for index, note in enumerate(score.notes):
        if index in (silent or set()):
            continue
        hertz = 440.0 * 2 ** ((note.pitch.midi - 69 + (cents or {}).get(index, 0) / 100) / 12)
        first = round(score.tempo.seconds(note.start_tick) / STEP)
        last = round(score.tempo.seconds(note.end_tick) / STEP)
        frames[first:last] = [hertz] * (last - first)
    return PitchTrack(STEP, tuple(frames))


def measure(score: Score, **more: object) -> VocalMeasure:
    track = sung(score, **more)  # type: ignore[arg-type]
    return VocalMeasure(track, LYRIC, VOICE)


def test_a_take_that_keeps_everything_passes() -> None:
    score = amazing_grace()
    take = VocalMeasure(sung(score), LYRIC, VOICE)
    verdict = gate.judge(score, take, take)
    assert verdict.passed and verdict.reasons == ()
    assert (verdict.within_cents, verdict.word_error_rate, verdict.voice_drift) == (1.0, 0.0, 0.0)


def test_notes_within_fifty_cents_count_and_notes_beyond_it_do_not() -> None:
    score = amazing_grace()  # nine notes
    near = VocalMeasure(sung(score, cents={0: 49, 1: -49}), LYRIC, VOICE)
    assert gate.judge(score, near, near).within_cents == 1.0
    far = VocalMeasure(sung(score, cents={0: 60}), LYRIC, VOICE)
    verdict = gate.judge(score, far, far)
    assert verdict.within_cents == pytest.approx(8 / 9, abs=1e-4) and verdict.passed


def test_a_note_with_no_pitched_frame_is_a_miss_and_too_many_misses_fail_the_take() -> None:
    score = amazing_grace()
    take = VocalMeasure(sung(score, silent={0, 1}), LYRIC, VOICE)
    verdict = gate.judge(score, take, take)
    assert not verdict.passed and verdict.within_cents == pytest.approx(7 / 9, abs=1e-4)
    assert verdict.reasons == ("77.8% of the notes are within 50 cents, and 85% are needed",)


def test_only_the_middle_of_a_note_is_judged_so_an_onset_scoop_does_not_count() -> None:
    score = amazing_grace()
    note = score.notes[1]
    frames = list(sung(score).hertz)
    first = round(score.tempo.seconds(note.start_tick) / STEP)
    frames[first : first + 5] = [100.0] * 5  # the first 5 frames of a 0.95 s note are far off
    take = VocalMeasure(PitchTrack(STEP, tuple(frames)), LYRIC, VOICE)
    assert gate.judge(score, take, take).within_cents == 1.0


@pytest.mark.parametrize(
    ("heard", "errors"),
    [
        ("amazing grace how sweet the sound", 0.0),
        ("A amazing grace how sweet the sound", 1 / 6),
        ("Amazing GRACE, how sweet the sound!", 0.0),
        ("amazing grace how sweet the", 1 / 6),
        ("amazing grace how sweet the sound again", 1 / 6),
        ("amazing grace how sweat the sound", 1 / 6),
        ("", 1.0),
    ],
)
def test_the_word_error_rate_is_the_edit_distance_over_the_lyrics_words(
    heard: str, errors: float
) -> None:
    score = amazing_grace()
    take = VocalMeasure(sung(score), heard, VOICE)
    assert gate.judge(score, take, take).word_error_rate == pytest.approx(errors, abs=1e-4)


def test_more_than_fifteen_percent_of_the_words_wrong_fails_the_take() -> None:
    score = amazing_grace()
    take = VocalMeasure(sung(score), "amazing grace how sweat the sound", VOICE)
    verdict = gate.judge(score, take, take)
    assert not verdict.passed
    assert verdict.reasons == ("16.7% of the words were heard wrong, and 15% is the most allowed",)


def test_a_lyric_with_no_words_cannot_be_heard_wrong() -> None:
    assert VocalGate._word_errors([], "anything") == 0.0


@pytest.mark.parametrize(
    ("take", "drift"),
    [
        ((2.0, 0.0, 0.0), 0.0),
        ((0.0, 1.0, 0.0), 1.0),
        ((1.0, 0.2, 0.0), 1 - 1 / (1 + 0.04) ** 0.5),
        ((1.0, 0.0), 1.0),
        ((0.0, 0.0, 0.0), 1.0),
        ((-1e200, 0.0, 0.0), 2.0),
        ((1e200, 1e200, 0.0), 1 - 1 / 2**0.5),
    ],
)
def test_the_voice_drift_is_the_cosine_distance_and_one_when_they_cannot_be_compared(
    take: tuple[float, ...], drift: float
) -> None:
    score = amazing_grace()
    guide = VocalMeasure(sung(score), LYRIC, VOICE)
    again = replace(guide, voice=take)
    assert gate.judge(score, guide, again).voice_drift == pytest.approx(drift, abs=1e-4)


def test_a_voice_that_drifts_too_far_fails_the_take_with_its_reason() -> None:
    score = amazing_grace()
    guide = VocalMeasure(sung(score), LYRIC, VOICE)
    drifted = replace(guide, voice=(1.0, 1.0, 0.0))
    verdict = gate.judge(score, guide, drifted)
    assert not verdict.passed
    assert verdict.reasons == (
        "the voice drifted 0.29 from the guide's, and 0.25 is the most allowed",
    )


def test_every_failure_is_listed() -> None:
    score = amazing_grace()
    guide = VocalMeasure(sung(score), LYRIC, VOICE)
    bad = VocalMeasure(sung(score, silent={0, 1, 2}), "", (0.0, 1.0, 0.0))
    assert len(gate.judge(score, guide, bad).reasons) == 3


def test_the_lyric_is_the_words_in_lower_case_without_punctuation() -> None:
    assert gate.lyric(amazing_grace()) == LYRIC


def test_an_enormous_voice_neither_overflows_nor_passes_by_accident() -> None:
    score = amazing_grace()
    guide = VocalMeasure(sung(score), LYRIC, (1e200, 0.0))
    opposite = replace(guide, voice=(-1e200, 0.0))
    verdict = gate.judge(score, guide, opposite)
    assert not verdict.passed and verdict.voice_drift == 2.0


def test_a_curly_apostrophe_and_digits_are_heard_as_the_lyric_writes_them() -> None:
    assert VocalGate._word_errors(["don't", "2"], "Don\u2019t 2") == 0.0
