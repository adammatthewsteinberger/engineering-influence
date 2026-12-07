"""HarmonyJson: the stored chords read back through the harmony parser to the same harmony."""

import json

from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.harmony_json import HarmonyJson
from engineering_influence.services.harmony_parser import HarmonyParser
from engineering_influence.services.json_object_reader import JsonObjectReader
from engineering_influence.services.section_label_reader import SectionLabelReader

TEXT = json.dumps(
    {
        "sections": [
            {"label": "intro", "bars": [["C"]]},
            {"label": "verse", "bars": [["G", "Am7/G"], ["F"]]},
        ]
    }
)
PARSER = HarmonyParser(JsonObjectReader(), SectionLabelReader())


def test_the_stored_text_lists_the_chords_of_every_bar() -> None:
    harmony = PARSER.parse(TEXT, TimeSignature(4, 4))
    assert json.loads(HarmonyJson().dumps(harmony, TimeSignature(4, 4))) == json.loads(TEXT)


def test_the_stored_text_reads_back_to_the_same_harmony() -> None:
    for time in (TimeSignature(4, 4), TimeSignature(6, 8)):
        harmony = PARSER.parse(TEXT, time)
        assert PARSER.parse(HarmonyJson().dumps(harmony, time), time) == harmony
