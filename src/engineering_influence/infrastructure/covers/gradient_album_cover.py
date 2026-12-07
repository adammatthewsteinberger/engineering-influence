# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Paints an album's cover: a gradient whose colours come from its title, with the title across it."""

import io
from hashlib import sha256
from typing import ClassVar

from PIL import Image, ImageDraw, ImageFont

from engineering_influence.interfaces.album_cover_interface import AlbumCoverInterface


class GradientAlbumCover(AlbumCoverInterface):
    """A 3000 by 3000 pixel RGB JPEG, the size the distributors ask for. Two colours come from a hash of the seed, a
    diagonal gradient runs between them, and a few large soft circles of a third colour sit on it; the title is set
    across the middle in white or near-black, whichever reads better on the colour under it, in as large a size as
    fits in four lines. It is the same title, palette and seed, the same bytes. The palette's words only seed the
    colours, because words are not colours a program can paint: ``palette`` is part of the hash.

    It paints nothing but the title: no artist, no price and no store mark, which a distributor refuses on a cover.
    """

    SIDE: ClassVar[int] = 3000
    QUALITY: ClassVar[int] = 92
    DPI: ClassVar[int] = 300
    MARGIN: ClassVar[float] = 0.12
    MAX_LINES: ClassVar[int] = 4
    LARGEST: ClassVar[int] = 420
    SMALLEST: ClassVar[int] = 90

    def paint(self, title: str, palette: tuple[str, ...], seed: str) -> bytes:
        """The cover as JPEG bytes."""
        digest = sha256("\x1f".join((title, *palette, seed)).encode("utf-8")).digest()
        first, second, third = (self._colour(digest, at) for at in (0, 3, 6))
        canvas = self._gradient(first, second)
        draw = ImageDraw.Draw(canvas, "RGBA")
        for n in range(5):
            at = 9 + 4 * n
            x = int.from_bytes(digest[at : at + 2], "big")
            y = int.from_bytes(digest[at + 2 : at + 4], "big")
            r = digest[at] ^ digest[at + 3]
            centre = (x % self.SIDE, y % self.SIDE)
            radius = self.SIDE // 6 + r % (self.SIDE // 4)
            box = (centre[0] - radius, centre[1] - radius, centre[0] + radius, centre[1] + radius)
            draw.ellipse(box, fill=(*third, 46))
        self._title(draw, title, self._luminance(first, second))
        out = io.BytesIO()
        canvas.save(
            out, format="JPEG", quality=self.QUALITY, optimize=True, dpi=(self.DPI, self.DPI)
        )
        return out.getvalue()

    @staticmethod
    def _colour(digest: bytes, at: int) -> tuple[int, int, int]:
        """A deep, saturated colour from three bytes, so white text reads and the cover is not a pastel wash."""
        return (30 + digest[at] % 150, 30 + digest[at + 1] % 150, 30 + digest[at + 2] % 150)

    def _gradient(self, first: tuple[int, int, int], second: tuple[int, int, int]) -> Image.Image:
        """A diagonal blend, made small and enlarged: a gradient has no detail to lose."""
        size = 256
        small = Image.new("RGB", (size, size))
        for y in range(size):
            for x in range(size):
                t = (x + y) / (2 * size - 2)
                red, green, blue = (
                    round(a + (b - a) * t) for a, b in zip(first, second, strict=True)
                )
                small.putpixel((x, y), (red, green, blue))
        return small.resize((self.SIDE, self.SIDE), Image.Resampling.BICUBIC)

    @staticmethod
    def _luminance(first: tuple[int, int, int], second: tuple[int, int, int]) -> float:
        """How light the middle of the gradient is, where the title is set."""
        red, green, blue = ((a + b) / 2 for a, b in zip(first, second, strict=True))
        return 0.2126 * red + 0.7152 * green + 0.0722 * blue

    def _title(self, draw: ImageDraw.ImageDraw, title: str, luminance: float) -> None:
        ink = (255, 255, 255) if luminance < 140 else (18, 18, 18)
        width = self.SIDE * (1 - 2 * self.MARGIN)
        for size in range(self.LARGEST, self.SMALLEST - 1, -10):
            font = ImageFont.load_default(size=size)
            lines = self._wrap(draw, title, font, width)
            if len(lines) <= self.MAX_LINES and all(
                draw.textlength(line, font=font) <= width for line in lines
            ):
                break
        height = round(size * 1.2)
        top = (self.SIDE - height * len(lines)) // 2
        for n, line in enumerate(lines):
            span = draw.textlength(line, font=font)
            draw.text(((self.SIDE - span) / 2, top + n * height), line, font=font, fill=ink)

    @staticmethod
    def _wrap(
        draw: ImageDraw.ImageDraw,
        text: str,
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
        width: float,
    ) -> list[str]:
        lines: list[str] = []
        current = ""
        for word in text.split():
            trial = f"{current} {word}".strip()
            if current and draw.textlength(trial, font=font) > width:
                lines.append(current)
                current = word
            else:
                current = trial
        return [*lines, current] if current else lines
