# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The numbers an ACX audiobook cover is made to."""

from typing import ClassVar

from engineering_influence.models.covers.interfaces.acx_cover_spec_interface import (
    AcxCoverSpecInterface,
)


class AcxCoverSpec(AcxCoverSpecInterface):
    """ACX asks for a square RGB cover, 2400 by 2400 pixels, as JPEG, PNG or TIFF at 72 dpi or more.

    These are the figures ACX published when this was written; ACX changes its rules, so check them before uploading.
    The cover carries the title and the author's name, and nothing else a store forbids (no price, no store logo).
    """

    SIDE_PX: ClassVar[int] = 2400
    JPEG_QUALITY: ClassVar[int] = 92
    DPI: ClassVar[int] = 300
    # The backdrop behind a portrait cover is the cover itself, enlarged to fill the square and blurred; this is how
    # far it is blurred (in pixels) and how much of its brightness is kept, so the cover in front stands out.
    BACKDROP_BLUR_PX: ClassVar[int] = 70
    BACKDROP_BRIGHTNESS: ClassVar[float] = 0.55
