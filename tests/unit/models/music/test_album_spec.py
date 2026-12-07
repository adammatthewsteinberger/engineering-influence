# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""An album's settings: a genre, 1 to 20 songs, an optional voice and length, and whether it may be explicit."""

import pytest

from engineering_influence.models.music.album_spec import AlbumSpec


def test_an_album_needs_only_a_genre_and_has_ten_songs() -> None:
    spec = AlbumSpec("pop")
    assert (spec.songs, spec.voice, spec.minutes, spec.explicit) == (10, None, None, False)


@pytest.mark.parametrize("genre", ["", "Pop", "folk rock", "1pop", "pop!"])
def test_a_genre_is_a_lowercase_profile_name(genre: str) -> None:
    with pytest.raises(ValueError, match="genre"):
        AlbumSpec(genre)


def test_a_genre_must_be_text() -> None:
    with pytest.raises(ValueError, match="genre"):
        AlbumSpec(3)  # type: ignore[arg-type]


@pytest.mark.parametrize("songs", [0, 21, -1, True, 2.5, "8"])
def test_a_song_count_is_a_whole_number_from_one_to_twenty(songs: object) -> None:
    with pytest.raises(ValueError, match="1 to 20 songs"):
        AlbumSpec("pop", songs=songs)  # type: ignore[arg-type]


@pytest.mark.parametrize("songs", [1, 20])
def test_the_ends_of_the_song_range_are_allowed(songs: int) -> None:
    assert AlbumSpec("pop", songs=songs).songs == songs


@pytest.mark.parametrize("voice", ["tenor", "warm", "lem_ds25:civet", "lem_ds25"])
def test_a_voice_is_a_part_a_style_or_a_voice_id(voice: str) -> None:
    assert AlbumSpec("pop", voice=voice).voice == voice


@pytest.mark.parametrize("voice", ["", "Tenor", "a:b:c", "lem ds", ":civet", 5])
def test_a_voice_outside_that_shape_is_refused(voice: object) -> None:
    with pytest.raises(ValueError, match="voice"):
        AlbumSpec("pop", voice=voice)  # type: ignore[arg-type]


def test_the_length_must_fit_the_songs_at_one_and_a_half_to_six_minutes_each() -> None:
    assert AlbumSpec("pop", songs=10, minutes=15).minutes == 15
    assert AlbumSpec("pop", songs=10, minutes=60).minutes == 60
    for minutes in (14, 61):
        with pytest.raises(ValueError, match="10 songs run from 15 to 60 minutes"):
            AlbumSpec("pop", songs=10, minutes=minutes)


@pytest.mark.parametrize("minutes", [True, 30.5, "30"])
def test_the_length_is_a_whole_number_of_minutes(minutes: object) -> None:
    with pytest.raises(ValueError, match="whole number"):
        AlbumSpec("pop", minutes=minutes)  # type: ignore[arg-type]


@pytest.mark.parametrize("explicit", [1, 0, "yes", None])
def test_explicit_is_true_or_false(explicit: object) -> None:
    with pytest.raises(ValueError, match="explicit"):
        AlbumSpec("pop", explicit=explicit)  # type: ignore[arg-type]
