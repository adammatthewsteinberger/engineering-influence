"""GradientAlbumCover: a 3000 pixel square JPEG from the title, the same bytes for the same inputs."""

import io

from PIL import Image

from engineering_influence.infrastructure.covers.gradient_album_cover import GradientAlbumCover

COVER = GradientAlbumCover()


def opened(data: bytes) -> Image.Image:
    return Image.open(io.BytesIO(data))


def test_the_cover_is_the_size_and_kind_a_distributor_asks_for() -> None:
    image = opened(COVER.paint("A Long Drive", ("dusk",), "run-1"))
    assert (image.format, image.mode, image.size) == ("JPEG", "RGB", (3000, 3000))
    assert image.info["dpi"][0] == 300


def test_the_same_title_palette_and_seed_give_the_same_bytes_and_any_change_gives_other_bytes() -> (
    None
):
    base = COVER.paint("A Long Drive", ("dusk",), "run-1")
    assert base == COVER.paint("A Long Drive", ("dusk",), "run-1")
    for other in (
        COVER.paint("A Longer Drive", ("dusk",), "run-1"),
        COVER.paint("A Long Drive", ("dawn",), "run-1"),
        COVER.paint("A Long Drive", ("dusk",), "run-2"),
    ):
        assert other != base


def test_the_title_is_drawn_in_the_middle_and_the_corners_are_only_gradient() -> None:
    image = opened(COVER.paint("Drive", (), "run-1")).convert("L")
    middle = image.crop((600, 1200, 2400, 1800))
    corner = image.crop((0, 0, 600, 600))
    assert middle.getextrema()[1] - middle.getextrema()[0] > 100  # ink against the gradient
    assert corner.getextrema()[1] - corner.getextrema()[0] < 90


def test_a_long_title_is_wrapped_and_made_smaller_until_it_fits() -> None:
    title = "The Remarkably Long Winding Road That Leads Away From Everything We Used To Know"
    image = opened(COVER.paint(title, (), "run-1")).convert("L")
    margin = 3000 * GradientAlbumCover.MARGIN
    left, right = (
        image.crop((0, 1000, int(margin) - 20, 2000)),
        image.crop((3000 - int(margin) + 20, 1000, 3000, 2000)),
    )
    assert (
        max(
            left.getextrema()[1] - left.getextrema()[0],
            right.getextrema()[1] - right.getextrema()[0],
        )
        < 90
    )


def test_a_single_word_wider_than_the_page_still_gets_a_cover() -> None:
    assert opened(COVER.paint("Supercalifragilisticexpialidocious" * 4, (), "run-1")).size == (
        3000,
        3000,
    )


def test_ink_is_white_on_a_dark_gradient_and_near_black_on_a_light_one() -> None:
    """Seed 0 paints a dark cover and seed 9 a light one (the colours come from a hash, so they are fixed)."""
    centre = (1000, 1200, 2000, 1800)
    dark = opened(COVER.paint("Hi", (), "seed-0")).convert("L").crop(centre).getextrema()
    light = opened(COVER.paint("Hi", (), "seed-9")).convert("L").crop(centre).getextrema()
    assert dark[1] >= 250  # white ink on a dark gradient
    assert light[0] <= 30  # near-black ink on a light one
