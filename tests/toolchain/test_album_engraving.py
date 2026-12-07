"""The lead sheet is engraved by the real LilyPond: the PDF holds the words and the chord names, a hostile word cannot break the source, and the songbook binds the pages.

Run with ``uv run pytest -m toolchain``; a machine without LilyPond skips it.
"""

import importlib.util
import io
import shutil
from dataclasses import replace
from pathlib import Path

import pdfplumber
import pytest
from pypdf import PdfReader

from engineering_influence.infrastructure.engraving.lilypond_engraver import LilyPondEngraver
from engineering_influence.infrastructure.engraving.pypdf_songbook_binder import (
    PypdfSongbookBinder,
)
from engineering_influence.infrastructure.process.process_runner import ProcessRunner
from engineering_influence.infrastructure.publishing.pypdf_pdf_inspector import PypdfPdfInspector
from engineering_influence.infrastructure.tools.path_executable_finder import PathExecutableFinder
from engineering_influence.models.music.chord_span import ChordSpan
from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.form_section import FormSection
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.key_signature import KeySignature
from engineering_influence.models.music.note import Note
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.sheet_engraving import SheetEngraving
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.music.tempo import Tempo
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.lily_pond_source import LilyPondSource
from engineering_influence.services.note_splitter import NoteSplitter
from engineering_influence.services.pitch_speller import PitchSpeller
from engineering_influence.services.word_grouper import WordGrouper

pytestmark = [
    pytest.mark.toolchain,
    pytest.mark.skipif(shutil.which("lilypond") is None, reason="LilyPond is not installed"),
]

BAR = 1440
GOLDEN = Path(__file__).parent.parent / "unit" / "services" / "amazing_grace.py"


def golden() -> Score:
    """The public-domain golden score the writers' tests use."""
    spec = importlib.util.spec_from_file_location("amazing_grace", GOLDEN)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    score: Score = module.amazing_grace()
    return score


def engrave(score: Score) -> SheetEngraving:
    source = LilyPondSource(NoteSplitter(), PitchSpeller(), WordGrouper()).write(score)
    return LilyPondEngraver(ProcessRunner(), PathExecutableFinder(), PypdfPdfInspector()).engrave(
        source
    )


def text_of(pdf: bytes) -> str:
    with pdfplumber.open(io.BytesIO(pdf)) as document:
        return " ".join(page.extract_text() or "" for page in document.pages)


def test_the_golden_lead_sheet_is_engraved_with_its_words_and_chord_names() -> None:
    result = engrave(golden())
    assert result.status == 0 and result.pages >= 1, result.log
    assert result.pdf.startswith(b"%PDF") and result.svg.lstrip().startswith(b"<svg")
    text = text_of(result.pdf)
    assert "Amazing Grace" in text and "grace" in text and "sweet" in text
    assert "G/B" in text and "C" in text


def test_a_quote_a_backslash_and_accented_letters_in_a_word_do_not_break_the_source() -> None:
    score = golden()
    hostile = (replace(score.syllables[0], text='qu"ote\\é'), *score.syllables[1:])
    result = engrave(replace(score, syllables=hostile))
    assert result.status == 0, result.log
    assert "é" in text_of(result.pdf)


def test_scheme_in_a_word_or_the_title_is_text_not_code(tmp_path: Path) -> None:
    marker = tmp_path / "ran"
    evil = f'#(system "touch {marker}") $(system "touch {marker}") \\markup #(x)'
    score = golden()
    words = (replace(score.syllables[0], text=evil), *score.syllables[1:])
    result = engrave(replace(score, title=evil, syllables=words))
    assert result.status == 0, result.log
    assert not marker.exists()


def test_a_source_lilypond_rejects_is_returned_not_raised() -> None:
    engraver = LilyPondEngraver(ProcessRunner(), PathExecutableFinder(), PypdfPdfInspector())
    result = engraver.engrave(
        '\\version "2.24.0"\n\\score { \\new Staff { notanote } \\layout { } }'
    )
    assert result.status != 0 and result.pdf == b"" and result.log


def test_two_engraved_songs_are_bound_into_one_songbook_with_an_outline() -> None:
    first = engrave(golden())
    other = engrave(replace(golden(), title="Second Song"))
    book = PdfReader(
        io.BytesIO(PypdfSongbookBinder().bind([("One", first.pdf), ("Two", other.pdf)]))
    )
    assert len(book.pages) == first.pages + other.pages
    assert [item.title for item in book.outline] == ["One", "Two"]
    assert "Second Song" in (book.pages[first.pages].extract_text() or "")


def long_score(bars: int = 600) -> Score:
    """A one-note-a-bar song long enough to need several pages."""
    syllables = tuple(Syllable("la", 1, False, True, i == bars - 1) for i in range(bars))
    notes = tuple(Note(Pitch.parse("E4"), i * BAR, Duration(BAR), i) for i in range(bars))
    chords = tuple(ChordSpan(ChordSymbol.parse("C"), i * BAR, Duration(BAR)) for i in range(bars))
    harmony = Harmony((FormSection(SectionLabel.VERSE, bars),), chords)
    return Score(
        "A Long Song",
        KeySignature("C", "major"),
        TimeSignature(3, 4),
        Tempo(90),
        harmony,
        syllables,
        notes,
    )


def test_a_song_of_several_pages_gives_a_pdf_of_all_of_them_and_an_svg_of_the_first() -> None:
    result = engrave(long_score())
    assert result.status == 0, result.log
    assert result.pages >= 2
    assert result.svg.lstrip().startswith(b"<svg")
    assert len(PdfReader(io.BytesIO(result.pdf)).pages) == result.pages
