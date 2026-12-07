import pytest

from engineering_influence.models.music.chord_symbol import ChordSymbol


@pytest.mark.parametrize(
    ("text", "root", "quality", "bass"),
    [
        ("C", "C", "", None),
        ("Am7/G", "A", "m7", "G"),
        ("G/B", "G", "", "B"),
        ("F#m7b5", "F#", "m7b5", None),
        ("Bb", "Bb", "", None),
        ("Dsus4", "D", "sus4", None),
        ("Cmaj7", "C", "maj7", None),
    ],
)
def test_parse_splits_root_quality_and_bass_and_round_trips(
    text: str, root: str, quality: str, bass: str | None
) -> None:
    chord = ChordSymbol.parse(text)
    assert (chord.root, chord.quality, chord.bass) == (root, quality, bass)
    assert chord.text == text


@pytest.mark.parametrize("text", ["", "N.C.", "H", "Cxyz", "C/", "C/H", "am7", "C7/", "C//G"])
def test_parse_refuses_what_is_not_a_chord(text: str) -> None:
    with pytest.raises(ValueError, match="chord"):
        ChordSymbol.parse(text)


def test_constructor_validates_like_parse() -> None:
    with pytest.raises(ValueError, match="chord"):
        ChordSymbol("C", "zzz")
    with pytest.raises(ValueError, match="chord"):
        ChordSymbol("C", "", "Q")
