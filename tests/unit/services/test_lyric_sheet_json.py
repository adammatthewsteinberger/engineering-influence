"""The stored form of a song's words reads back to the same words."""

import json

from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.services.json_object_reader import JsonObjectReader
from engineering_influence.services.lyric_sheet_json import LyricSheetJson
from engineering_influence.services.lyric_sheet_parser import LyricSheetParser
from engineering_influence.services.section_label_reader import SectionLabelReader

SHEET = LyricSheet(
    "Water Runs",
    (
        LyricSection(
            SectionLabel.PRE_CHORUS,
            (LyricLine((LyricWord(("wa", "ter")), LyricWord(("runs",)))),),
        ),
        LyricSection(SectionLabel.CHORUS, (LyricLine((LyricWord(("home",)),)),)),
    ),
)


def test_the_stored_text_is_plain_json_with_hyphens_for_syllables() -> None:
    data = json.loads(LyricSheetJson().dumps(SHEET))
    assert data == {
        "title": "Water Runs",
        "sections": [
            {"label": "pre_chorus", "lines": ["wa-ter runs"]},
            {"label": "chorus", "lines": ["home"]},
        ],
    }


def test_the_stored_text_reads_back_to_the_same_sheet() -> None:
    parser = LyricSheetParser(JsonObjectReader(), SectionLabelReader())
    assert parser.parse(LyricSheetJson().dumps(SHEET)) == SHEET
