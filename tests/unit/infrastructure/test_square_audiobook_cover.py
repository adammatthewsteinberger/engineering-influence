# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).

"""SquareAudiobookCover: a book's cover becomes the 2400 pixel square an audiobook store asks for, with nothing cut off."""

import io

import pytest
from PIL import Image

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.covers.square_audiobook_cover import SquareAudiobookCover


def jpeg(size: tuple[int, int], colour: tuple[int, int, int] = (200, 40, 40)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, colour).save(buffer, format="JPEG")
    return buffer.getvalue()


def opened(data: bytes) -> Image.Image:
    return Image.open(io.BytesIO(data))


def test_a_portrait_cover_becomes_a_2400_pixel_square_rgb_jpeg_at_300_dpi() -> None:
    result = opened(SquareAudiobookCover().square(jpeg((160, 256))))
    assert (result.format, result.mode, result.size) == ("JPEG", "RGB", (2400, 2400))
    assert round(result.info["dpi"][0]) == 300


def test_the_portrait_cover_is_kept_whole_in_the_centre_and_the_sides_are_a_dimmed_backdrop() -> (
    None
):
    result = opened(SquareAudiobookCover().square(jpeg((160, 256)))).convert("RGB")
    centre, edge = result.getpixel((1200, 1200)), result.getpixel((20, 1200))
    # The cover itself is full height (2400 px) and 1500 px wide, so x = 450 to 1950 is the cover.
    assert result.getpixel((460, 40)) == pytest.approx((200, 40, 40), abs=6)
    assert result.getpixel((1940, 2360)) == pytest.approx((200, 40, 40), abs=6)
    assert centre == pytest.approx((200, 40, 40), abs=6)
    assert all(e < c for e, c in zip(edge, centre, strict=True) if c > 100)


def test_a_wide_cover_is_fitted_by_its_width_and_kept_whole() -> None:
    result = opened(SquareAudiobookCover().square(jpeg((400, 200), (10, 120, 10)))).convert("RGB")
    assert result.size == (2400, 2400)
    assert result.getpixel((20, 1200)) == pytest.approx((10, 120, 10), abs=6)
    assert result.getpixel((1200, 1200)) == pytest.approx((10, 120, 10), abs=6)


def test_a_square_cover_is_only_scaled() -> None:
    result = opened(SquareAudiobookCover().square(jpeg((300, 300), (5, 5, 200)))).convert("RGB")
    assert result.size == (2400, 2400)
    assert result.getpixel((10, 10)) == pytest.approx((5, 5, 200), abs=6)


def test_a_grey_png_with_alpha_is_converted_to_rgb() -> None:
    buffer = io.BytesIO()
    Image.new("LA", (200, 320), (128, 255)).save(buffer, format="PNG")
    assert opened(SquareAudiobookCover().square(buffer.getvalue())).mode == "RGB"


def test_bytes_that_are_not_an_image_are_refused_in_words() -> None:
    with pytest.raises(ApplicationError) as refused:
        SquareAudiobookCover().square(b"not an image")
    assert refused.value.code == "ACX_COVER_UNREADABLE"
