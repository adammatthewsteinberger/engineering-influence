# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The model's JSON is found, parsed into a tracklist, and checked against the brief and the genre."""

import json

import pytest
from album_fixtures import POP, concept, song, tracklist

from engineering_influence.infrastructure.pronunciation.cmu_dict_pronunciations import (
    CmuDictPronunciations,
)
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.services.album_concept_check import AlbumConceptCheck
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.syllable_stress import SyllableStress
from engineering_influence.services.tracklist_check import TracklistCheck
from engineering_influence.services.tracklist_parser import TracklistParser

DOCUMENT = ModelJson()
PARSER = TracklistParser(DOCUMENT)


def test_json_is_found_in_a_fence_and_amid_prose() -> None:
    assert DOCUMENT.load('Here it is:\n```json\n{"a": 1}\n```\nEnjoy.') == {"a": 1}
    assert DOCUMENT.load('Sure. {"a": {"b": 2}} Done.') == {"a": {"b": 2}}


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("no object here", "no JSON object"),
        ("} {", "no JSON object"),
        ('{"a": }', "no JSON object that parses"),
    ],
)
def test_an_answer_without_usable_json_says_what_is_wrong(text: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        DOCUMENT.load(text)


def test_the_tracklist_is_read_with_songs_numbered_in_order() -> None:
    value = PARSER.parse(tracklist(2, voice={"part": "tenor", "style": "warm"}))
    assert [s.number for s in value.songs] == [1, 2]
    assert value.songs[0].key.tonic == "C" and value.songs[0].key.mode == "major"
    assert value.songs[0].request.part is VoicePart.TENOR and value.songs[0].request.style == "warm"


def test_a_song_may_leave_its_voice_open() -> None:
    assert PARSER.parse(tracklist(1)).songs[0].request.part is None
    assert PARSER.parse(tracklist(1, voice={})).songs[0].request.style is None


def test_the_key_mode_may_be_capitalised() -> None:
    assert PARSER.parse(tracklist(1, key="Bb Minor")).songs[0].key.mode == "minor"


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (json.dumps({}), "'songs' list"),
        (json.dumps({"songs": []}), "'songs' list"),
        (json.dumps({"songs": ["x"]}), "song 1: a song is a JSON object"),
        (json.dumps({"songs": [song(1, key="C")]}), "song 1: the key is a tonic and a mode"),
        (json.dumps({"songs": [song(1, key="H major")]}), "song 1: not a key"),
        (json.dumps({"songs": [{"title": "x"}]}), "song 1: key is missing"),
        (json.dumps({"songs": [song(1, bpm="fast")]}), "song 1: a song's number"),
        (json.dumps({"songs": [song(1, voice="tenor")]}), "song 1: voice is an object"),
        (json.dumps({"songs": [song(1, voice={"part": "kazoo"})]}), "song 1"),
    ],
)
def test_a_tracklist_that_cannot_be_read_names_the_song_and_field(text: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        PARSER.parse(text)


CHECK = TracklistCheck(SyllableStress(CmuDictPronunciations()))
ALBUM = AlbumSpec("pop", songs=3)


def problems(text: str, album: AlbumSpec | None = ALBUM) -> tuple[str, ...]:
    return CHECK.problems(PARSER.parse(text), album, None if album is None else POP)


def test_a_good_tracklist_has_no_problems() -> None:
    assert problems(tracklist(3)) == ()


def test_a_wrong_song_count_is_named() -> None:
    assert problems(tracklist(2)) == ("the brief asks for 3 songs, not 2",)


def test_a_repeated_title_is_named_even_without_a_brief() -> None:
    text = json.dumps({"songs": [song(1, title="Same"), song(2, title=" same ")]})
    assert problems(text, None) == ("song 2 repeats the title of song 1",)


def test_a_title_word_the_singer_cannot_say_is_named_even_without_a_brief() -> None:
    text = json.dumps(
        {
            "songs": [
                song(1, title="Stille Nacht / Never in the Baseline"),
                song(2, title="Glorp Nacht"),
            ]
        }
    )
    one = (
        "song 1: the title 'Stille Nacht / Never in the Baseline' has 'Nacht', which the singer cannot say "
        "because it is not in the dictionary; the title is sung in its chorus, so use English words"
    )
    two = (
        "song 2: the title 'Glorp Nacht' has 'Glorp' and 'Nacht', which the singer cannot say because they are "
        "not in the dictionary; the title is sung in its chorus, so use English words"
    )
    assert problems(text, None) == (one, two)


def test_titles_with_names_possessives_accents_and_numbers_the_dictionary_reads_pass() -> None:
    text = json.dumps(
        {
            "songs": [
                song(1, title="Opie's Note"),
                song(2, title="Tomás, Come Home"),
                song(3, title="Stack 3"),
            ]
        }
    )
    assert problems(text, None) == ()


def test_form_tempo_and_meter_must_be_ones_the_genre_uses() -> None:
    text = json.dumps({"songs": [song(1, form=len(POP.forms), bpm=POP.tempo_max + 1, meter="7/8")]})
    found = problems(text, AlbumSpec("pop", songs=1))
    assert len(found) == 3
    assert "form" in found[0] and "bpm" in found[1] and "7/8 is not a pop meter" in found[2]


def test_the_songs_must_add_up_to_the_album_length_within_fifteen_percent() -> None:
    album = AlbumSpec("pop", songs=3, minutes=10)
    assert problems(tracklist(3, seconds=200), album) == ()
    assert "add up to 900 seconds, not about 600" in problems(tracklist(3, seconds=300), album)[0]


def test_a_complete_concept_has_no_problems() -> None:
    assert AlbumConceptCheck(DOCUMENT).problems(concept()) == ()


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"title": " "}, "'title' as text"),
        ({"arc": 3}, "'arc' as text"),
        ({"themes": []}, "'themes' as a list"),
        ({"palette": ["ok", 3]}, "'palette' as a list"),
        ({"religious": "no"}, "'religious' as true or false"),
        ({"political": None}, "'political' as true or false"),
    ],
)
def test_a_concept_with_a_missing_or_empty_field_is_named(
    changes: dict[str, object], message: str
) -> None:
    found = AlbumConceptCheck(DOCUMENT).problems(concept(**changes))
    assert len(found) == 1 and message in found[0]


def test_a_concept_that_is_not_json_is_one_problem() -> None:
    assert AlbumConceptCheck(DOCUMENT).problems("just words") == (
        "the answer holds no JSON object that parses",
    )


def test_json_is_found_after_stray_braces_and_among_fences() -> None:
    assert DOCUMENT.load('Here is the plan {as asked}: {"a": 1} Enjoy.') == {"a": 1}
    assert DOCUMENT.load('{"a": 1} :} {"b": 2}') == {"a": 1}
    assert DOCUMENT.load('```text\nnot json\n```\n```json\n{"a": 3}\n```') == {"a": 3}
    assert DOCUMENT.load('[1, 2] {"a": 4}') == {"a": 4}


def test_a_key_may_use_flat_and_sharp_signs_and_lowercase() -> None:
    for spelling, tonic in (
        ("B♭ minor", "Bb"),
        ("bb minor", "Bb"),
        ("F♯ major", "F#"),
        ("e♭ Major", "Eb"),
    ):
        assert PARSER.parse(tracklist(1, key=spelling)).songs[0].key.tonic == tonic


@pytest.mark.parametrize(
    ("spelling", "tonic", "mode"),
    [
        ("B flat minor", "Bb", "minor"),
        ("F sharp Major", "F#", "major"),
        ("e Flat major", "Eb", "major"),
        ("D♭ minor", "C#", "minor"),
        ("Gb minor", "F#", "minor"),
        ("Cb minor", "B", "minor"),
        ("A# major", "Bb", "major"),
        ("G# major", "Ab", "major"),
        ("D# major", "Eb", "major"),
        ("E# minor", "F", "minor"),
        ("Fb major", "E", "major"),
        ("B# major", "C", "major"),
        ("Ab minor", "Ab", "minor"),
        ("C# major", "C#", "major"),
    ],
)
def test_a_key_written_in_words_or_with_no_signature_of_its_own_is_respelled(
    spelling: str, tonic: str, mode: str
) -> None:
    key = PARSER.parse(tracklist(1, key=spelling)).songs[0].key
    assert (key.tonic, key.mode) == (tonic, mode)


@pytest.mark.parametrize(
    ("spelling", "message"),
    [("B flat flat minor", "song 1: not a key: 'Bbb'"), ("B flat minor key", "tonic and a mode")],
)
def test_a_key_that_is_still_not_a_key_is_refused(spelling: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        PARSER.parse(tracklist(1, key=spelling))
