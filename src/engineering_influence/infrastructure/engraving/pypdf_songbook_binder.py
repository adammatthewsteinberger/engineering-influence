# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Binds song PDFs into one songbook with pypdf."""

import io
from collections.abc import Sequence

from engineering_influence.interfaces.songbook_binder_interface import SongbookBinderInterface


class PypdfSongbookBinder(SongbookBinderInterface):
    """Each song keeps its own file and its own layout; the book only joins them, so no second layout engine runs.

    pypdf is imported when a book is bound, so the rest of ``ei`` works in an install without the ``publishing`` extra.
    """

    def bind(self, songs: Sequence[tuple[str, bytes]]) -> bytes:
        """The songs' pages in order, with an outline entry titled for each song at its first page."""
        from pypdf import PdfReader, PdfWriter

        if not songs:
            raise ValueError("a songbook needs at least one song")
        writer = PdfWriter()
        for title, data in songs:
            writer.append(PdfReader(io.BytesIO(data)), outline_item=title)
        out = io.BytesIO()
        writer.write(out)
        return out.getvalue()
