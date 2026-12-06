import pytest

from engineering_influence.models.music.key_signature import KeySignature


@pytest.mark.parametrize(
    ("tonic", "mode", "sharps"),
    [
        ("C", "major", 0),
        ("G", "major", 1),
        ("F", "major", -1),
        ("A", "minor", 0),
        ("E", "minor", 1),
        ("D", "minor", -1),
        ("F#", "major", 6),
        ("Gb", "major", -6),
        ("Bb", "major", -2),
    ],
)
def test_sharps_is_the_circle_of_fifths_position(tonic: str, mode: str, sharps: int) -> None:
    assert KeySignature(tonic, mode).sharps == sharps


@pytest.mark.parametrize(
    ("tonic", "mode"), [("H", "major"), ("C", "dorian"), ("", "major"), ("c", "minor")]
)
def test_a_bad_key_is_refused(tonic: str, mode: str) -> None:
    with pytest.raises(ValueError, match="key"):
        KeySignature(tonic, mode)


def test_distance_counts_fifths_between_keys_of_any_mode() -> None:
    assert KeySignature("C", "major").distance(KeySignature("G", "major")) == 1
    assert KeySignature("C", "major").distance(KeySignature("A", "minor")) == 0
    assert KeySignature("F", "major").distance(KeySignature("E", "major")) == 5


@pytest.mark.parametrize(
    ("a", "b", "distance"),
    [
        (("C#", "major"), ("Db", "major"), 0),
        (("F#", "major"), ("Gb", "major"), 0),
        (("D#", "minor"), ("Eb", "minor"), 0),
        (("B", "major"), ("Db", "major"), 2),
        (("Cb", "major"), ("B", "major"), 0),
        (("C", "major"), ("F#", "major"), 6),
    ],
)
def test_distance_wraps_around_the_circle_so_enharmonic_keys_are_zero_apart(
    a: tuple[str, str], b: tuple[str, str], distance: int
) -> None:
    assert KeySignature(*a).distance(KeySignature(*b)) == distance
    assert KeySignature(*b).distance(KeySignature(*a)) == distance
