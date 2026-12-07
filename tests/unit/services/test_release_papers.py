"""ReleasePapers: no identifier is invented, the disclosure is plain, and the manifest says nothing was uploaded."""

from engineering_influence.services.release_papers import ReleasePapers

PAPERS = ReleasePapers()


def test_the_metadata_has_every_song_and_leaves_the_identifiers_nobody_has_issued_empty() -> None:
    document = PAPERS.metadata(
        "Drive", "pop", True, [(1, "One", 181.5, "lem:civet"), (2, "Two", 200.0, "lem:quoll")]
    )
    album = document["album"]
    assert (album["title"], album["genre"], album["explicit"], album["songs"]) == (
        "Drive",
        "pop",
        True,
        2,
    )
    assert [album[k] for k in ("upc", "artist", "label", "release_date")] == [None] * 4
    assert album["language"] == "en" and album["cover"] == "release/cover.jpg"
    first = document["tracks"][0]
    assert (first["number"], first["title"], first["seconds"], first["voice"]) == (
        1,
        "One",
        181.5,
        "lem:civet",
    )
    assert first["isrc"] is None and first["iswc"] is None
    assert first["files"] == {
        "flac": "release/audio/song_01.flac",
        "wav16": "release/audio/song_01_16bit.wav",
        "preview": "release/preview/song_01.mp3",
    }


def test_the_disclosure_says_programs_made_it_that_no_one_listened_and_what_the_law_may_say() -> (
    None
):
    document = PAPERS.disclosure("1.2.3", [(1, "lem:civet")], ["Vocal: Lem"])
    assert document["generated_by"] == "engineering-influence 1.2.3"
    assert document["contributions"] == {
        "lyrics": "ai_generated", "music": "ai_generated", "vocals": "ai_generated",
        "artwork": "ai_generated", "mixing_and_mastering": "automated",
    }  # fmt: skip
    assert document["voices"] == [{"song": 1, "voice": "lem:civet"}] and document["credits"] == [
        "Vocal: Lem"
    ]
    assert document["human_listen_through"] is False
    assert "not legal advice" in document["copyright_note"]


def test_the_manifest_lists_the_files_tools_and_checks_in_a_fixed_order_and_says_nothing_was_uploaded() -> (
    None
):
    document = PAPERS.manifest(
        "1.2.3",
        {"ffmpeg": "v7", "a": "x"},
        {"b": "2", "a": "1"},
        {"qc/z.json": {}, "qc/a.json": {}},
    )
    assert list(document["tools"]) == ["a", "ffmpeg"] and list(document["files"]) == ["a", "b"]
    assert list(document["qc"]) == ["qc/a.json", "qc/z.json"]
    assert document["uploaded"] is False and document["human_listen_through"] is False
