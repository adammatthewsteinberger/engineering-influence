from engineering_influence.models.music.rhyme_type import RhymeType


def test_the_rhyme_types_are_named_by_what_they_share() -> None:
    assert [member.value for member in RhymeType] == [
        "identical",
        "perfect",
        "family",
        "additive",
        "subtractive",
        "assonance",
        "consonance",
        "none",
    ]
