# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Writes a score as JSON and reads it back: the one file every stage after the melody reads."""

import json

from engineering_influence.errors.application_error import ApplicationError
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
from engineering_influence.services.interfaces.score_json_interface import ScoreJsonInterface


class ScoreJson(ScoreJsonInterface):
    """Every start and length is in ticks (480 to the quarter note), so a score reads back exactly as it was written.
    The text holds the title, key, meter, tempo, form, chords, syllables with their stress, and notes with the number of
    the syllable each carries (null for a note that holds the one before)."""

    def dumps(self, score: Score) -> str:
        """The score as indented JSON."""
        data = {
            "title": score.title,
            "key": {"tonic": score.key.tonic, "mode": score.key.mode},
            "time": {"numerator": score.time.numerator, "denominator": score.time.denominator},
            "bpm": score.tempo.bpm,
            "form": [
                {"label": section.label.value, "bars": section.bars}
                for section in score.harmony.form
            ],
            "chords": [
                {"chord": span.chord.text, "start": span.start_tick, "ticks": span.duration.ticks}
                for span in score.harmony.chords
            ],
            "syllables": [
                {
                    "text": s.text,
                    "stress": s.stress,
                    "function_word": s.function_word,
                    "starts_word": s.starts_word,
                    "ends_line": s.ends_line,
                }
                for s in score.syllables
            ],
            "notes": [
                {
                    "pitch": n.pitch.name,
                    "start": n.start_tick,
                    "ticks": n.duration.ticks,
                    "syllable": n.syllable_index,
                }
                for n in score.notes
            ],
        }
        return json.dumps(data, ensure_ascii=False, indent=2)

    def loads(self, text: str) -> Score:
        """The score in the text, or SCORE_INVALID naming what is wrong."""
        try:
            data = json.loads(text)
            return Score(
                data["title"],
                KeySignature(**data["key"]),
                TimeSignature(**data["time"]),
                Tempo(data["bpm"]),
                Harmony(
                    tuple(FormSection(SectionLabel(s["label"]), s["bars"]) for s in data["form"]),
                    tuple(
                        ChordSpan(ChordSymbol.parse(c["chord"]), c["start"], Duration(c["ticks"]))
                        for c in data["chords"]
                    ),
                ),
                tuple(Syllable(**s) for s in data["syllables"]),
                tuple(
                    Note(Pitch.parse(n["pitch"]), n["start"], Duration(n["ticks"]), n["syllable"])
                    for n in data["notes"]
                ),
            )
        except (ValueError, KeyError, TypeError) as error:
            raise ApplicationError(
                code="SCORE_INVALID",
                message=f"the stored score cannot be read: {error}",
                http_status=422,
            ) from error
