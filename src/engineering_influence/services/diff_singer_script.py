# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Writes a score as a DiffSinger script."""

import json
from collections.abc import Mapping
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.score import Score
from engineering_influence.services.interfaces.diff_singer_script_interface import (
    DiffSingerScriptInterface,
)
from engineering_influence.services.interfaces.word_grouper_interface import WordGrouperInterface
from engineering_influence.services.interfaces.word_phonemes_interface import (
    WordPhonemesInterface,
)

Event = tuple[tuple[str, ...], str, float, int]


class DiffSingerScript(DiffSingerScriptInterface):
    """A JSON list of phrases in the shape DiffSinger's variance model reads: ``offset`` (seconds from the start of the
    song), ``text``, ``ph_seq`` (the bank's phonemes, ``SP`` for a short rest), ``ph_num`` (phonemes in each sung
    syllable or rest), ``note_seq`` (pitch names, ``rest`` for a rest), ``note_dur`` (seconds) and ``note_slur`` (1 for a
    note that holds the syllable before it). There is no ``ph_dur``: the model predicts it.

    A rest of ``min_rest`` seconds or more ends a phrase, and the next note starts a new one. The ARPAbet to bank
    phoneme map is given by the caller because each bank has its own symbols; a phone the map lacks is refused.
    ``ARPABET`` lists the phones the dictionary uses, for a bank whose symbols are the ARPAbet ones."""

    ARPABET: ClassVar[tuple[str, ...]] = (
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
    )

    def __init__(
        self,
        words: WordGrouperInterface,
        phonemes: WordPhonemesInterface,
        symbols: Mapping[str, str],
        min_rest: float = 0.5,
    ) -> None:
        """Use the word grouper, the phoneme splitter, the bank's phoneme map and the rest that ends a phrase."""
        self._words = words
        self._phonemes = phonemes
        self._symbols = symbols
        self._min_rest = min_rest

    def write(self, score: Score) -> str:
        """The script as JSON text."""
        phones, spoken = self._syllables(score)
        offsets: list[float] = []
        phrases: list[list[Event]] = []
        texts: list[list[str]] = []
        cursor = 0
        for note in score.notes:
            gap = score.tempo.seconds(note.start_tick - cursor)
            if note.start_tick > cursor and note.syllable_index not in spoken:
                raise ApplicationError(
                    code="SCORE_UNWRITABLE",
                    message=(
                        f"the score cannot be written out: a rest at tick {cursor} falls inside a word or before "
                        "a held note, which a DiffSinger script cannot express"
                    ),
                    http_status=422,
                )
            if not phrases or gap >= self._min_rest:
                phrases.append([])
                texts.append([])
                offsets.append(round(score.tempo.seconds(note.start_tick), 6))
            elif note.start_tick > cursor:
                phrases[-1].append((("SP",), "rest", gap, 0))
            seconds = score.tempo.seconds(note.duration.ticks)
            index = note.syllable_index
            if index is None:
                phrases[-1].append(((), note.pitch.name, seconds, 1))
            else:
                phrases[-1].append((phones[index], note.pitch.name, seconds, 0))
                if index in spoken:
                    texts[-1].append(spoken[index])
            cursor = note.end_tick
        return (
            json.dumps(
                [self._phrase(o, t, e) for o, t, e in zip(offsets, texts, phrases, strict=True)],
                indent=2,
            )
            + "\n"
        )

    def _syllables(self, score: Score) -> tuple[dict[int, tuple[str, ...]], dict[int, str]]:
        """The bank phonemes of each syllable, and the word that starts at each syllable that starts one."""
        phones: dict[int, tuple[str, ...]] = {}
        spoken: dict[int, str] = {}
        for word in self._words.words(score):
            text = "".join(score.syllables[i].text for i in word).lower()
            spoken[word[0]] = text
            for index, arpabet in zip(word, self._phonemes.syllables(text, len(word)), strict=True):
                phones[index] = tuple(self._symbol(p) for p in arpabet)
        return phones, spoken

    def _symbol(self, phone: str) -> str:
        plain = phone.rstrip("012")
        if plain not in self._symbols:
            raise ApplicationError(
                code="SCORE_UNWRITABLE",
                message=f"the score cannot be written out: the bank's phoneme map has no symbol for {plain!r}",
                http_status=422,
            )
        return self._symbols[plain]

    @staticmethod
    def _phrase(offset: float, words: list[str], events: list[Event]) -> dict[str, object]:
        def seconds(value: float) -> str:
            return f"{value:.6f}".rstrip("0").rstrip(".")

        return {
            "offset": offset,
            "text": " ".join(words),
            "ph_seq": " ".join(p for phones, _, _, _ in events for p in phones),
            "ph_num": " ".join(str(len(phones)) for phones, _, _, slur in events if not slur),
            "note_seq": " ".join(note for _, note, _, _ in events),
            "note_dur": " ".join(seconds(length) for _, _, length, _ in events),
            "note_slur": " ".join(str(slur) for _, _, _, slur in events),
        }
