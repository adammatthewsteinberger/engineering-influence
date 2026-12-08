import pytest

from engineering_influence.models.music.key_signature import KeySignature
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.services.pitch_speller import PitchSpeller

speller = PitchSpeller()


@pytest.mark.parametrize(
    "key, name, spelled",
    [
        (("C", "major"), "C4", ("C", 0, 4)),
        (("C", "major"), "A#3", ("A", 1, 3)),
        (("G", "major"), "F#4", ("F", 1, 4)),
        (("F", "major"), "A#4", ("B", -1, 4)),
        (("Eb", "major"), "G#2", ("A", -1, 2)),
        (("A", "minor"), "D#5", ("D", 1, 5)),
        (("D", "minor"), "A#4", ("B", -1, 4)),
        (("C", "major"), "B3", ("B", 0, 3)),
        (("G", "minor"), "F#4", ("F", 1, 4)),
        (("D", "minor"), "C#5", ("C", 1, 5)),
        (("G", "minor"), "E4", ("E", 0, 4)),
        (("F#", "major"), "F4", ("E", 1, 4)),
        (("Gb", "major"), "B4", ("C", -1, 5)),
        (("Cb", "major"), "B3", ("C", -1, 4)),
        (("A#", "minor"), "A4", ("G", 2, 4)),
        (("A#", "minor"), "G4", ("F", 2, 4)),
    ],
)
def test_a_pitch_is_spelled_the_way_its_key_writes_it(
    key: tuple[str, str], name: str, spelled: tuple[str, int, int]
) -> None:
    assert speller.spell(Pitch.parse(name), KeySignature(*key)) == spelled
