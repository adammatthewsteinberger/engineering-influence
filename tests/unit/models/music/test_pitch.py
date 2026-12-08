import pytest

from engineering_influence.models.music.pitch import Pitch


@pytest.mark.parametrize(
    ("text", "midi"),
    [
        ("C4", 60),
        ("A4", 69),
        ("C#4", 61),
        ("Db4", 61),
        ("B#3", 60),
        ("Cb4", 59),
        ("c4", 60),
        ("C-1", 0),
        ("G9", 127),
    ],
)
def test_parse_reads_sharps_flats_and_lowercase(text: str, midi: int) -> None:
    assert Pitch.parse(text).midi == midi


@pytest.mark.parametrize("text", ["", "H4", "C", "C10", "C#", "4C", "C##4x", "G#9"])
def test_parse_refuses_garbage_and_out_of_range(text: str) -> None:
    with pytest.raises(ValueError, match="pitch"):
        Pitch.parse(text)


@pytest.mark.parametrize("midi", [-1, 128])
def test_midi_outside_0_to_127_is_refused(midi: int) -> None:
    with pytest.raises(ValueError, match="0 to 127"):
        Pitch(midi)


def test_name_uses_sharps_and_round_trips() -> None:
    assert Pitch(61).name == "C#4"
    assert all(Pitch.parse(Pitch(m).name) == Pitch(m) for m in range(128))


def test_semitones_to_is_signed() -> None:
    assert Pitch(60).semitones_to(Pitch(67)) == 7
    assert Pitch(67).semitones_to(Pitch(60)) == -7


def test_parse_refuses_non_ascii_digits() -> None:
    with pytest.raises(ValueError, match="pitch"):
        Pitch.parse("C٤")
