# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Joins the lyrics, harmony and melody of a song into one score."""

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.chord_span import ChordSpan  # noqa: F401
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.key_signature import KeySignature
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.note import Note
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.music.tempo import Tempo
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.models.music.word_stress import WordStress
from engineering_influence.services.interfaces.score_assembler_interface import (
    ScoreAssemblerInterface,
)
from engineering_influence.services.interfaces.syllable_stress_interface import (
    SyllableStressInterface,
)


class ScoreAssembler(ScoreAssemblerInterface):
    """Gives every lyric syllable its stress, then checks that the melody sings each one once, in order.

    A word's stress pattern is the dictionary pattern that has as many syllables as the word is split into. When none
    does, a one-syllable word gets primary stress (none for a function word) and a longer word gets primary stress
    on its first syllable; the lyric check has already flagged such a word."""

    def __init__(self, stress: SyllableStressInterface) -> None:
        """Use the syllable counter."""
        self._stress = stress

    def assemble(
        self,
        lyrics: LyricSheet,
        harmony: Harmony,
        notes: tuple[Note, ...],
        key: KeySignature,
        time: TimeSignature,
        tempo: Tempo,
    ) -> Score:
        """The score. Raise SCORE_LYRIC_MISMATCH when the melody does not sing the lyrics, SCORE_INVALID when it is malformed."""
        syllables = self.syllables(lyrics)
        carried = [n.syllable_index for n in notes if n.syllable_index is not None]
        if carried != list(range(len(syllables))) or notes[0].syllable_index is None:
            if len(carried) != len(syllables):
                problem = (
                    f"it carries {len(carried)} syllables and the lyrics have {len(syllables)}"
                )
            else:
                problem = "the syllable numbers are out of order or repeated, or the first note holds nothing"
            raise ApplicationError(
                code="SCORE_LYRIC_MISMATCH",
                message=(
                    f"the melody does not sing the lyrics: {problem}; number the syllables "
                    f"0 to {len(syllables) - 1}, each on one note, in order, starting on the first note"
                ),
                http_status=422,
            )
        try:
            return Score(lyrics.title, key, time, tempo, harmony, syllables, notes)
        except ValueError as error:
            raise ApplicationError(
                code="SCORE_INVALID", message=f"the score is not valid: {error}", http_status=422
            ) from error

    def syllables(self, lyrics: LyricSheet) -> tuple[Syllable, ...]:
        """Every syllable of the lyrics in singing order, each with its stress and the flags a check needs."""
        sung: list[Syllable] = []
        for section in lyrics.sections:
            for line in section.lines:
                for position, word in enumerate(line.words):
                    info = self._stress.of(word.text)
                    pattern = self._pattern(word, info)
                    last = position == len(line.words) - 1
                    for index, part in enumerate(word.parts):
                        sung.append(
                            Syllable(
                                part,
                                pattern[index],
                                info.function_word,
                                index == 0,
                                last and index == len(word.parts) - 1,
                            )
                        )
        return tuple(sung)

    @staticmethod
    def _pattern(word: LyricWord, info: WordStress) -> tuple[int, ...]:
        for pattern in (info.stresses, *info.alternatives):
            if len(pattern) == word.syllable_count:
                return pattern
        if word.syllable_count == 1:
            return (0,) if info.function_word else (1,)
        return (1,) + (0,) * (word.syllable_count - 1)
