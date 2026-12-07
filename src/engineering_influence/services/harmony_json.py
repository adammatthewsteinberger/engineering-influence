# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Writes a harmony as the JSON the harmony parser reads."""

import json

from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.interfaces.harmony_json_interface import (
    HarmonyJsonInterface,
)


class HarmonyJson(HarmonyJsonInterface):
    """``{"sections": [{"label": "verse", "bars": [["C"], ["G", "Am"]]}]}``: each bar lists the chords that share it. The
    parser gives every chord of a bar an equal share, so a harmony it read comes back the same; a harmony built some
    other way with uneven chords in a bar is written with the same shares, which is not what it was."""

    def dumps(self, harmony: Harmony, time: TimeSignature) -> str:
        """The harmony as indented JSON."""
        bar = time.ticks_per_bar
        chords: dict[int, list[str]] = {}
        for span in harmony.chords:
            chords.setdefault(span.start_tick // bar, []).append(span.chord.text)
        sections = []
        done = 0
        for section in harmony.form:
            bars = [chords.get(index, []) for index in range(done, done + section.bars)]
            sections.append({"label": section.label.value, "bars": bars})
            done += section.bars
        return json.dumps({"sections": sections}, ensure_ascii=False, indent=2)
