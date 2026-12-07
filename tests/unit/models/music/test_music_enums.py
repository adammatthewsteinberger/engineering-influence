from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.voice_part import VoicePart


def test_voice_parts_are_the_six_classical_parts() -> None:
    assert [p.value for p in VoicePart] == ["soprano", "mezzo", "alto", "tenor", "baritone", "bass"]


def test_section_labels() -> None:
    assert [s.value for s in SectionLabel] == [
        "intro",
        "verse",
        "pre_chorus",
        "chorus",
        "bridge",
        "outro",
    ]
