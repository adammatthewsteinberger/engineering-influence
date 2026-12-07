# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""A brief for an album carries album settings; a brief for any other kind carries none."""

import pytest

from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.music.album_spec import AlbumSpec


def test_an_album_brief_holds_its_settings() -> None:
    brief = BookBrief(BookKind.ALBUM, "a long drive", 5_000_000, album=AlbumSpec("folk", songs=8))
    assert brief.album == AlbumSpec("folk", songs=8)


def test_an_album_brief_needs_a_genre_so_it_needs_its_settings() -> None:
    with pytest.raises(ValueError, match="at least a genre"):
        BookBrief(BookKind.ALBUM, "a long drive", 5_000_000)


@pytest.mark.parametrize("kind", [BookKind.NONFICTION, BookKind.NOVEL, BookKind.SCREENPLAY])
def test_album_settings_on_another_kind_are_refused(kind: BookKind) -> None:
    with pytest.raises(ValueError, match="apply to an album"):
        BookBrief(kind, "bees", 5_000_000, album=AlbumSpec("pop"))


def test_other_kinds_have_no_album_settings_by_default() -> None:
    assert BookBrief(BookKind.NOVEL, "a heist", 5_000_000).album is None


@pytest.mark.parametrize(
    ("field", "value", "label"),
    [("target_words", 900, "target words"), ("trim_size", "5.5x8.5", "trim size")],
)
def test_an_album_has_no_page_settings(field: str, value: object, label: str) -> None:
    with pytest.raises(ValueError, match=f"an album has no {label}"):
        BookBrief(BookKind.ALBUM, "a drive", 5_000_000, album=AlbumSpec("pop"), **{field: value})  # type: ignore[arg-type]


def test_an_album_has_no_violence_or_heat_level() -> None:
    with pytest.raises(ValueError, match="violence"):
        BookBrief(BookKind.ALBUM, "a drive", 5_000_000, album=AlbumSpec("pop"), violence="mild")


@pytest.mark.parametrize("language", ["en", "EN", "en-US", "en_GB", "English", " english "])
def test_an_album_may_be_in_english(language: str) -> None:
    brief = BookBrief(
        BookKind.ALBUM, "a drive", 5_000_000, album=AlbumSpec("pop"), language=language
    )
    assert brief.language == language


@pytest.mark.parametrize("language", ["fr", "es-MX", "German", "ja"])
def test_an_album_in_another_language_is_refused_because_the_lyric_rules_read_english(
    language: str,
) -> None:
    with pytest.raises(ValueError, match="an album is written in English"):
        BookBrief(BookKind.ALBUM, "a drive", 5_000_000, album=AlbumSpec("pop"), language=language)


def test_a_book_in_another_language_is_not_affected() -> None:
    assert BookBrief(BookKind.NOVEL, "un vol", 5_000_000, language="fr").language == "fr"
