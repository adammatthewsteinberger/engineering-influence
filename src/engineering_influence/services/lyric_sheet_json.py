# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Writes a lyric sheet as the JSON the lyric sheet parser reads."""

import json

from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.services.interfaces.lyric_sheet_json_interface import (
    LyricSheetJsonInterface,
)


class LyricSheetJson(LyricSheetJsonInterface):
    """``{"title": ..., "sections": [{"label": "verse", "lines": ["wa-ter runs"]}]}``: a hyphen marks a syllable break."""

    def dumps(self, sheet: LyricSheet) -> str:
        """The sheet as indented JSON."""
        data = {
            "title": sheet.title,
            "sections": [
                {"label": section.label.value, "lines": [self._line(x) for x in section.lines]}
                for section in sheet.sections
            ],
        }
        return json.dumps(data, ensure_ascii=False, indent=2)

    @staticmethod
    def _line(line: LyricLine) -> str:
        return " ".join("-".join(word.parts) for word in line.words)
