# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The audiobook's square cover, made from the book's own cover."""

import io

from PIL import Image, ImageEnhance, ImageFilter, UnidentifiedImageError

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.audiobook_cover_interface import AudiobookCoverInterface
from engineering_influence.models.covers.acx_cover_spec import AcxCoverSpec as Acx


class SquareAudiobookCover(AudiobookCoverInterface):
    """A portrait cover is scaled to the full height of a 2400 px square and centred, so its title and author are
    kept whole, and the square around it is the same cover, enlarged, blurred and dimmed. An already square cover is
    only scaled to 2400 px. Nothing is cropped, so no word of the cover is cut off.
    """

    def square(self, cover: bytes) -> bytes:
        """The square RGB JPEG at 2400 by 2400 pixels."""
        try:
            with Image.open(io.BytesIO(cover)) as opened:
                source = opened.convert("RGB")
        except (UnidentifiedImageError, OSError) as error:
            raise ApplicationError(
                code="ACX_COVER_UNREADABLE",
                message="the book's cover is not an image the audiobook cover can be made from",
                http_status=422,
            ) from error
        side = Acx.SIDE_PX
        width, height = source.size
        if width == height:
            canvas = source.resize((side, side), Image.Resampling.LANCZOS)
        else:
            scale = max(side / width, side / height)
            backdrop = source.resize(
                (round(width * scale), round(height * scale)), Image.Resampling.LANCZOS
            )
            left, top = (backdrop.width - side) // 2, (backdrop.height - side) // 2
            canvas = backdrop.crop((left, top, left + side, top + side))
            canvas = canvas.filter(ImageFilter.GaussianBlur(Acx.BACKDROP_BLUR_PX))
            canvas = ImageEnhance.Brightness(canvas).enhance(Acx.BACKDROP_BRIGHTNESS)
            fit = min(side / width, side / height)
            front = source.resize(
                (round(width * fit), round(height * fit)), Image.Resampling.LANCZOS
            )
            canvas.paste(front, ((side - front.width) // 2, (side - front.height) // 2))
        buffer = io.BytesIO()
        canvas.save(
            buffer,
            format="JPEG",
            quality=Acx.JPEG_QUALITY,
            optimize=True,
            dpi=(Acx.DPI, Acx.DPI),
        )
        return buffer.getvalue()
