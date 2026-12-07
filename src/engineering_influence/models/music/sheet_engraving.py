# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The outcome of engraving one lead sheet: whether LilyPond finished, the PDF and SVG it made, the pages and the log's tail."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.sheet_engraving_interface import (
    SheetEngravingInterface,
)


@dataclass(frozen=True, slots=True)
class SheetEngraving(SheetEngravingInterface):
    """``status`` is LilyPond's exit status (0 when it finished). ``pdf`` holds every page and ``svg`` only the first,
    as a preview. Both are empty and ``pages`` is 0 when it did not finish; ``log`` is the tail of what it said."""

    status: int
    pdf: bytes
    svg: bytes
    pages: int
    log: str

    def __post_init__(self) -> None:
        """A finished engraving has a PDF, an SVG and at least one page."""
        if self.status == 0 and (not self.pdf or not self.svg or self.pages < 1):
            raise ValueError("a finished engraving has a PDF and an SVG with at least one page")
