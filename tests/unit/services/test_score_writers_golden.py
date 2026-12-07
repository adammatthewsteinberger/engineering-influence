"""The four writers on the golden song, compared with the files committed in ``tests/golden/album``.

Change a writer on purpose, then rerun with ``EI_UPDATE_CONTRACTS=1``, read the diff and commit the files."""

import os
from pathlib import Path

import pytest
from amazing_grace import amazing_grace

from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.services.diff_singer_script import DiffSingerScript
from engineering_influence.services.lily_pond_source import LilyPondSource
from engineering_influence.services.midi_writer import MidiWriter
from engineering_influence.services.music_xml_writer import MusicXmlWriter
from engineering_influence.services.note_splitter import NoteSplitter
from engineering_influence.services.pitch_speller import PitchSpeller
from engineering_influence.services.word_grouper import WordGrouper
from engineering_influence.services.word_phonemes import WordPhonemes

GOLDEN = Path(__file__).parents[2] / "golden" / "album"
ARPABET = [
    "AA",
    "AE",
    "AH",
    "AO",
    "AW",
    "AY",
    "B",
    "CH",
    "D",
    "DH",
    "EH",
    "ER",
    "EY",
    "F",
    "G",
    "HH",
    "IH",
    "IY",
    "JH",
    "K",
    "L",
    "M",
    "N",
    "NG",
    "OW",
    "OY",
    "P",
    "R",
    "S",
    "SH",
    "T",
    "TH",
    "UH",
    "UW",
    "V",
    "W",
    "Y",
    "Z",
    "ZH",
]


def check(name: str, text: str) -> None:
    path = GOLDEN / name
    if os.environ.get("EI_UPDATE_CONTRACTS") == "1":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return
    assert path.is_file(), (
        f"no golden file: run `EI_UPDATE_CONTRACTS=1 uv run pytest {Path(__file__).name}`"
    )
    assert path.read_text(encoding="utf-8") == text


def test_lilypond_source_matches_the_golden_file() -> None:
    check(
        "amazing_grace.ly",
        LilyPondSource(NoteSplitter(), PitchSpeller(), WordGrouper()).write(amazing_grace()),
    )


def test_musicxml_matches_the_golden_file() -> None:
    check(
        "amazing_grace.musicxml",
        MusicXmlWriter(NoteSplitter(), PitchSpeller()).write(amazing_grace()),
    )


def test_midi_matches_the_golden_file() -> None:
    data = MidiWriter().write(amazing_grace()).hex()
    check(
        "amazing_grace.mid.hex", "\n".join(data[i : i + 64] for i in range(0, len(data), 64)) + "\n"
    )


@pytest.mark.parametrize("name", ["amazing_grace.ds.json"])
def test_the_diffsinger_script_matches_the_golden_file(
    name: str, real_pronunciations: PronunciationsInterface
) -> None:
    script = DiffSingerScript(
        WordGrouper(), WordPhonemes(real_pronunciations), {p: p.lower() for p in ARPABET}
    )
    check(name, script.write(amazing_grace()))
