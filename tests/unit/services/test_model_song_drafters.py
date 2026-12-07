"""The harmony and melody drafters: every blank of the template is filled with the figures the checks will use."""

from dataclasses import replace

from album_fixtures import POP, tracklist

from engineering_influence.infrastructure.prompt_library.toml_prompt_library import (
    TomlPromptLibrary,
)
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.chord_span import ChordSpan
from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.form_section import FormSection
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.model_song_call_interface import (
    ModelSongCallInterface,
)
from engineering_influence.services.interfaces.song_chart_interface import SongChartInterface
from engineering_influence.services.metric_grid import MetricGrid
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.model_song_harmony_drafter import ModelSongHarmonyDrafter
from engineering_influence.services.model_song_melody_drafter import ModelSongMelodyDrafter
from engineering_influence.services.tracklist_parser import TracklistParser

CAP = 5_000_000
GUARD = object()
TENOR = VoiceProfile(
    VoicePart.TENOR, Pitch.parse("C3"), Pitch.parse("C5"), Pitch.parse("E3"), Pitch.parse("A4")
)
SHEET = LyricSheet(
    "Song 1",
    (
        LyricSection(
            SectionLabel.VERSE,
            (LyricLine((LyricWord(("wa", "ter")), LyricWord(("runs",)))),),
        ),
    ),
)
HARMONY = Harmony(
    (FormSection(SectionLabel.VERSE, 1),), (ChordSpan(ChordSymbol("C"), 0, Duration(1920)),)
)


class Call(ModelSongCallInterface):
    def __init__(self) -> None:
        self.asked: list[tuple[int, dict[str, str], int, str]] = []

    def ask(  # type: ignore[no-untyped-def]
        self, run, guard, number, values, try_number, findings=""
    ) -> str:
        self.asked.append((number, values, try_number, findings))
        return "the answer"


class Chart(SongChartInterface):
    def lyrics(self, sheet: LyricSheet) -> str:
        return "LYRICS"

    def outline(self, sheet: LyricSheet) -> str:
        return "OUTLINE"

    def harmony(self, harmony: Harmony, time) -> str:  # type: ignore[no-untyped-def]
        return f"HARMONY {time.numerator}/{time.denominator}"


def run() -> tuple[BookRun, AlbumSpec]:
    album = AlbumSpec("pop", songs=3)
    brief = BookBrief(BookKind.ALBUM, "a long drive", CAP, album=album)
    return BookRun("run-1", brief, AlbumRecipes().plan(), Budget(cap=CAP), stage="harmony"), album


def song(**changes: object):  # type: ignore[no-untyped-def]
    return TracklistParser(ModelJson()).parse(tracklist(1, form=1, **changes)).songs[0]


def test_the_harmony_drafter_names_the_form_the_bars_and_what_the_genre_allows() -> None:
    call = Call()
    book, album = run()
    out = ModelSongHarmonyDrafter(call, Chart()).draft(
        book,
        GUARD,
        album,
        song(),
        "the concept",
        SHEET,
        POP,
        2,
        "fix it",  # type: ignore[arg-type]
    )
    number, values, try_number, findings = call.asked[0]
    assert out == "the answer" and (number, try_number, findings) == (1, 2, "fix it")
    assert values["outline"] == "OUTLINE" and values["concept"] == "the concept"
    assert values["form"] == "verse, chorus, verse, chorus, bridge, chorus"
    assert values["bars"] == "75" and values["harmony_style"] == POP.harmony_style
    assert values["max_borrowed"] == "2" and values["key"] == "C major"
    assert values["songs"] == "3" and values["language"] == book.brief.language


def test_every_blank_of_the_harmony_template_is_given_a_value() -> None:
    call = Call()
    book, album = run()
    ModelSongHarmonyDrafter(call, Chart()).draft(book, GUARD, album, song(), "c", SHEET, POP, 1)  # type: ignore[arg-type]
    template = TomlPromptLibrary().get(ModelSongHarmonyDrafter.TEMPLATE)
    needed = {b for text in template.parts.values() for b in template.BLANK.findall(text)}
    assert needed <= call.asked[0][1].keys()


def test_the_melody_drafter_gives_the_voice_the_chart_and_the_figures_of_the_checks() -> None:
    call = Call()
    book, album = run()
    ModelSongMelodyDrafter(call, Chart(), MetricGrid()).draft(
        book,
        GUARD,
        album,
        song(),
        SHEET,
        HARMONY,
        TENOR,
        POP,
        1,  # type: ignore[arg-type]
    )
    number, values, _, _ = call.asked[0]
    assert number == 1 and values["lyrics"] == "LYRICS" and values["harmony"] == "HARMONY 4/4"
    assert values["last"] == "2" and values["beats_per_bar"] == "4"
    assert (values["voice_part"], values["safe_low"], values["safe_high"]) == ("tenor", "E3", "A4")
    assert (values["hard_low"], values["hard_high"]) == ("C3", "C5")
    assert values["entry_beats"] == "7.5" and values["strong_beats"] == "0, 2"


def test_every_blank_of_the_melody_template_is_given_a_value() -> None:
    call = Call()
    book, album = run()
    ModelSongMelodyDrafter(call, Chart(), MetricGrid()).draft(
        book,
        GUARD,
        album,
        song(),
        SHEET,
        HARMONY,
        TENOR,
        POP,
        1,  # type: ignore[arg-type]
    )
    template = TomlPromptLibrary().get(ModelSongMelodyDrafter.TEMPLATE)
    needed = {b for text in template.parts.values() for b in template.BLANK.findall(text)}
    assert needed <= call.asked[0][1].keys()


def test_the_melody_profile_says_how_the_genre_moves_and_whether_a_crowd_sings() -> None:
    def profile_for(**changes: object) -> str:
        call = Call()
        book, album = run()
        ModelSongMelodyDrafter(call, Chart(), MetricGrid()).draft(
            book,
            GUARD,
            album,
            song(),
            SHEET,
            HARMONY,
            TENOR,
            replace(POP, **changes),
            1,  # type: ignore[arg-type]
        )
        return call.asked[0][1]["melody_profile"]

    steps = profile_for(step_inertia=0.6, singalong=True)
    leaps = profile_for(step_inertia=0.1, singalong=False)
    assert steps.startswith("melodies that move mostly by step")
    assert steps.endswith("easy for a crowd to sing along to")
    assert leaps.startswith("melodies that mix steps and leaps")
    assert "sing along" not in leaps


def test_a_compound_meter_names_its_own_strong_beat() -> None:
    call = Call()
    book, album = run()
    ModelSongMelodyDrafter(call, Chart(), MetricGrid()).draft(
        book,
        GUARD,
        album,
        song(meter="6/8"),
        SHEET,
        HARMONY,
        TENOR,
        POP,
        1,  # type: ignore[arg-type]
    )
    assert call.asked[0][1]["strong_beats"] == "0"
