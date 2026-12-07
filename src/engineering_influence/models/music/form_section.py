# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""One section of a song's form, with its length in bars."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.form_section_interface import (
    FormSectionInterface,
)
from engineering_influence.models.music.section_label import SectionLabel


@dataclass(frozen=True, slots=True)
class FormSection(FormSectionInterface):
    """A section label and how many bars it lasts."""

    label: SectionLabel
    bars: int

    def __post_init__(self) -> None:
        """Refuse a label that is not a section or a length that is not a positive whole number of bars."""
        if (
            not isinstance(self.label, SectionLabel)
            or not isinstance(self.bars, int)
            or isinstance(self.bars, bool)
            or self.bars < 1
        ):
            raise ValueError(
                "a form section has a SectionLabel and lasts a whole number of bars, at least 1"
            )
