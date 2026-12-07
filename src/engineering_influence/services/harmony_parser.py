# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Reads the chords a model wrote for a song."""

from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.chord_span import ChordSpan
from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.form_section import FormSection
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.interfaces.harmony_parser_interface import (
    HarmonyParserInterface,
)
from engineering_influence.services.interfaces.json_object_reader_interface import (
    JsonObjectReaderInterface,
)
from engineering_influence.services.interfaces.section_label_reader_interface import (
    SectionLabelReaderInterface,
)


class HarmonyParser(HarmonyParserInterface):
    """The reply holds one JSON object: ``{"sections": [{"label": "verse", "bars": [["C"], ["G", "Am"]]}]}``.

    A bar is a list of chord symbols that share it equally (a bare symbol is a whole bar). A bar the chords cannot
    share evenly, or a symbol the lead sheet does not use, is refused."""

    # Lead-sheet spellings of the qualities ChordSymbol knows; case matters (M7 is major, m7 is minor).
    QUALITY_SPELLINGS: ClassVar[dict[str, str]] = {
        "min": "m", "minor": "m", "mi": "m", "-": "m",
        "min7": "m7", "mi7": "m7", "-7": "m7",
        "maj": "", "major": "", "M": "",
        "M7": "maj7", "ma7": "maj7", "Δ": "maj7", "Δ7": "maj7",
        "min6": "m6", "min9": "m9", "M9": "maj9", "Δ9": "maj9",
        "°": "dim", "o": "dim", "°7": "dim7", "o7": "dim7",
        "ø": "m7b5", "ø7": "m7b5", "min7b5": "m7b5", "-7b5": "m7b5",
        "+": "aug", "sus": "sus4", "dom7": "7",
    }  # fmt: skip

    def __init__(
        self, reader: JsonObjectReaderInterface, labels: SectionLabelReaderInterface
    ) -> None:
        """Use the reader that finds the JSON and the reader that names sections."""
        self._reader = reader
        self._labels = labels

    def parse(self, text: str, time: TimeSignature) -> Harmony:
        """The harmony in the text, with chords placed by the bar length of ``time``."""
        try:
            data = self._reader.read(text)
        except ValueError as error:
            raise self._refuse(str(error)) from error
        items = data.get("sections")
        if not isinstance(items, list) or not items:
            raise self._refuse("the harmony has no sections")
        form: list[FormSection] = []
        chords: list[ChordSpan] = []
        tick = 0
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get("label"), str):
                raise self._refuse("each section needs a text label")
            try:
                label = self._labels.read(item["label"])
            except ValueError as error:
                raise self._refuse(str(error)) from error
            bars = item.get("bars")
            if not isinstance(bars, list) or not bars:
                raise self._refuse(f"the {label.value} section has no bars")
            for bar in bars:
                chords.extend(self._bar(bar, tick, time, label.value))
                tick += time.ticks_per_bar
            form.append(FormSection(label, len(bars)))
        return Harmony(tuple(form), tuple(chords))

    def _bar(self, bar: object, start: int, time: TimeSignature, label: str) -> list[ChordSpan]:
        names = [bar] if isinstance(bar, str) else bar
        if (
            not isinstance(names, list)
            or not names
            or any(not isinstance(name, str) for name in names)
        ):
            raise self._refuse(f"a bar in the {label} section is a chord or a list of chords")
        names = self._joined(names)
        if time.ticks_per_bar % len(names):
            raise self._refuse(
                f"{len(names)} chords cannot share a bar of {time.numerator}/{time.denominator} evenly"
            )
        each = time.ticks_per_bar // len(names)
        spans: list[ChordSpan] = []
        for number, name in enumerate(names):
            try:
                chord = ChordSymbol.parse(self._spelled(name))
            except ValueError as error:
                raise self._refuse(str(error)) from error
            spans.append(ChordSpan(chord, start + number * each, Duration(each)))
        return spans

    @staticmethod
    def _joined(names: list[str]) -> list[str]:
        """The bar's chords, with an item that starts with no note letter (``m`` after ``Bb``) joined to the chord before."""
        joined: list[str] = []
        for name in names:
            first = name.strip()[:1]
            if joined and first and first.upper() not in "ABCDEFG":
                joined[-1] += name.strip()
            else:
                joined.append(name)
        return joined

    @classmethod
    def _spelled(cls, name: str) -> str:
        """The chord with flat and sharp signs as b and #, its root and bass capitalised (``d♭/a♭`` is ``Db/Ab``), and a
        common spelling of its quality read as the one it means (``Bbmin`` is ``Bbm``, ``CΔ7`` is ``Cmaj7``)."""
        head, slash, bass = name.strip().replace("♭", "b").replace("♯", "#").partition("/")
        head = head[:1].upper() + head[1:]
        root = head[: 2 if head[1:2] in ("#", "b") else 1]
        quality = head[len(root) :]
        return (
            root + cls.QUALITY_SPELLINGS.get(quality, quality) + slash + bass[:1].upper() + bass[1:]
        )

    @staticmethod
    def _refuse(reason: str) -> ApplicationError:
        return ApplicationError(
            code="HARMONY_UNPARSEABLE",
            message=f"the harmony cannot be read: {reason}",
            http_status=422,
        )
