"""The golden song: the first phrase of Amazing Grace (words by John Newton, 1779; the New Britain tune), public domain.

``Score`` has no pickup bar, so the first bar holds a two-beat rest before the pickup note."""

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
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.music.tempo import Tempo
from engineering_influence.models.music.time_signature import TimeSignature

BAR = 1440
WORDS = (
    ("A", 0, False, True), ("maz", 1, False, False), ("ing", 0, False, False), ("grace", 1, False, True),
    ("how", 0, True, True), ("sweet", 1, False, True), ("the", 0, True, True), ("sound", 1, False, True),
)  # fmt: skip
NOTES = (
    ("D4", 960, 480, 0), ("G4", 1440, 960, 1), ("B4", 2400, 240, 2), ("G4", 2640, 240, None),
    ("B4", 2880, 960, 3), ("A4", 3840, 480, 4), ("G4", 4320, 960, 5), ("E4", 5280, 480, 6),
    ("D4", 5760, 1440, 7),
)  # fmt: skip
CHORDS = (("G", 0), ("G", 1), ("G/B", 2), ("C", 3), ("G", 4))


def amazing_grace() -> Score:
    """The golden score."""
    syllables = tuple(
        Syllable(text, stress, function_word, starts_word, ends_line=text == "sound")
        for text, stress, function_word, starts_word in WORDS
    )
    notes = tuple(
        Note(Pitch.parse(p), start, Duration(ticks), index) for p, start, ticks, index in NOTES
    )
    chords = tuple(
        ChordSpan(ChordSymbol.parse(text), bar * BAR, Duration(BAR)) for text, bar in CHORDS
    )
    harmony = Harmony((FormSection(SectionLabel.VERSE, 5),), chords)
    return Score(
        "Amazing Grace",
        KeySignature("G", "major"),
        TimeSignature(3, 4),
        Tempo(84),
        harmony,
        syllables,
        notes,
    )
