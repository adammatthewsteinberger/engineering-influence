"""PitchTrack, VocalMeasure and VocalVerdict: what a recording is measured as, and the verdict on it."""

import pytest

from engineering_influence.models.music.pitch_track import PitchTrack
from engineering_influence.models.music.vocal_measure import VocalMeasure
from engineering_influence.models.music.vocal_verdict import VocalVerdict


def test_a_pitch_track_gives_the_pitched_frames_that_start_inside_a_span() -> None:
    track = PitchTrack(0.5, (0.0, 100.0, 0.0, 200.0, 300.0))
    assert track.voiced(0.0, 1.0) == (100.0,)
    assert track.voiced(0.5, 2.5) == (100.0, 200.0, 300.0)
    assert track.voiced(1.5, 99.0) == (200.0, 300.0)
    assert track.voiced(-5.0, 0.4) == ()


def test_a_span_starts_at_the_first_frame_that_starts_inside_it() -> None:
    track = PitchTrack(0.1, (1.0, 2.0, 3.0, 4.0))
    assert track.voiced(0.15, 0.35) == (3.0, 4.0)
    assert track.voiced(0.1, 0.3) == (2.0, 3.0)


@pytest.mark.parametrize("step", [0, -1, float("nan"), float("inf"), True, "x", 5e-324, 10**400])
def test_a_pitch_track_needs_a_positive_step(step: object) -> None:
    with pytest.raises(ValueError, match="at least a microsecond"):
        PitchTrack(step, (1.0,))  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "hertz", [(), [1.0], (-1.0,), (float("nan"),), (True,), ("a",), (10**400,)]
)
def test_a_pitch_track_needs_frames_that_are_not_negative_numbers(hertz: object) -> None:
    with pytest.raises(ValueError, match="non-empty tuple"):
        PitchTrack(0.01, hertz)  # type: ignore[arg-type]


def test_a_measure_holds_a_track_the_words_heard_and_a_voice() -> None:
    measure = VocalMeasure(PitchTrack(0.01, (1.0,)), "hello", (0.1, 0.2))
    assert measure.text == "hello"


@pytest.mark.parametrize(("pitch", "text"), [("track", "x"), (PitchTrack(0.01, (1.0,)), 3)])
def test_a_measure_needs_a_track_and_text(pitch: object, text: object) -> None:
    with pytest.raises(ValueError, match="pitch track and the text"):
        VocalMeasure(pitch, text, (1.0,))  # type: ignore[arg-type]


@pytest.mark.parametrize("voice", [(), [1.0], (float("inf"),), (True,), ("a",), (10**400,)])
def test_a_measure_needs_a_voice_of_finite_numbers(voice: object) -> None:
    with pytest.raises(ValueError, match="finite numbers"):
        VocalMeasure(PitchTrack(0.01, (1.0,)), "x", voice)  # type: ignore[arg-type]


def test_a_take_passes_exactly_when_no_check_failed() -> None:
    assert VocalVerdict(True, 1.0, 0.0, 0.0, ()).passed
    assert not VocalVerdict(False, 0.5, 0.0, 0.0, ("pitch",)).passed
    for passed, reasons in ((True, ("pitch",)), (False, ())):
        with pytest.raises(ValueError, match="exactly when"):
            VocalVerdict(passed, 1.0, 0.0, 0.0, reasons)
