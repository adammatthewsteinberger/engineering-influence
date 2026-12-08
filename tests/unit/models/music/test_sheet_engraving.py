"""SheetEngraving: a finished engraving has a PDF, an SVG and a page; a failed one carries only its status and log."""

import pytest

from engineering_influence.models.music.sheet_engraving import SheetEngraving


def test_a_finished_engraving_holds_its_pdf_svg_and_pages() -> None:
    done = SheetEngraving(0, b"%PDF", b"<svg/>", 2, "ok")
    assert (done.status, done.pdf, done.svg, done.pages) == (0, b"%PDF", b"<svg/>", 2)


@pytest.mark.parametrize(
    ("pdf", "svg", "pages"),
    [(b"", b"<svg/>", 1), (b"%PDF", b"", 1), (b"%PDF", b"<svg/>", 0)],
)
def test_a_finished_engraving_without_its_pdf_svg_or_a_page_is_refused(
    pdf: bytes, svg: bytes, pages: int
) -> None:
    with pytest.raises(ValueError, match="a PDF and an SVG with at least one page"):
        SheetEngraving(0, pdf, svg, pages, "ok")


def test_a_failed_engraving_carries_only_its_status_and_log() -> None:
    failed = SheetEngraving(1, b"", b"", 0, "error: bad lyrics")
    assert (failed.status, failed.pdf, failed.log) == (1, b"", "error: bad lyrics")
