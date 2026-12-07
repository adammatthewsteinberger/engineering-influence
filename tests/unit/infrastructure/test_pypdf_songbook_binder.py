"""PypdfSongbookBinder: the song PDFs become one PDF in the order given, with an outline entry for each song."""

import io

import pytest
from pypdf import PdfReader, PdfWriter

from engineering_influence.infrastructure.engraving.pypdf_songbook_binder import (
    PypdfSongbookBinder,
)


def pdf(pages: int, width: float = 200) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=width, height=300)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def test_the_songs_pages_follow_one_another_in_the_order_given() -> None:
    book = PdfReader(
        io.BytesIO(PypdfSongbookBinder().bind([("A", pdf(1, 100)), ("B", pdf(2, 200))]))
    )
    assert [float(page.mediabox.width) for page in book.pages] == [100, 200, 200]


def test_each_song_has_an_outline_entry_at_its_first_page() -> None:
    book = PdfReader(io.BytesIO(PypdfSongbookBinder().bind([("One", pdf(2)), ("Two", pdf(1))])))
    entries = [(item.title, book.get_destination_page_number(item)) for item in book.outline]
    assert entries == [("One", 0), ("Two", 2)]


def test_a_songbook_with_no_songs_is_refused() -> None:
    with pytest.raises(ValueError, match="at least one song"):
        PypdfSongbookBinder().bind([])
