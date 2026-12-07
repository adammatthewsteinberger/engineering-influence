# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The kinds of book the 1.0 pipeline produces."""

from enum import StrEnum


class BookKind(StrEnum):
    """Whether a work is argued from sources, told as a story, written as a screenplay, or made as an album."""

    NONFICTION = "nonfiction"
    NOVEL = "novel"
    SCREENPLAY = "screenplay"
    ALBUM = "album"
