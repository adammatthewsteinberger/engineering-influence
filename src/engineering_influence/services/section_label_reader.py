# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Reads a section label such as ``Chorus (x2)`` or ``Verse 1``."""

import re
from typing import ClassVar

from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.services.interfaces.section_label_reader_interface import (
    SectionLabelReaderInterface,
)


class SectionLabelReader(SectionLabelReaderInterface):
    """Lower-cases the label, drops digits and anything in brackets, keeps what is before a ``/``, and
    reads ``hook`` as ``chorus``."""

    ALIASES: ClassVar[dict[str, str]] = {"hook": "chorus"}

    def read(self, text: str) -> SectionLabel:
        """The section the label names. Raise ValueError when it names none."""
        first = re.sub("\\(.*?\\)|\\d+", " ", text.lower().split("/")[0])
        name = re.sub("[\\s-]+", "_", first.strip())
        try:
            return SectionLabel(self.ALIASES.get(name, name))
        except ValueError as error:
            raise ValueError(f"{text!r} is not a section label") from error
