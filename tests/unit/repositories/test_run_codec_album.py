# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""An album run's settings survive being stored, and a run stored before albums existed still loads."""

import json

from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.stage_plan import StagePlan
from engineering_influence.repositories.book_run_codec import BookRunCodec

CODEC = BookRunCodec()


def album_run() -> BookRun:
    spec = AlbumSpec("folk", songs=8, voice="lem_ds25:civet", minutes=30, explicit=True)
    brief = BookBrief(BookKind.ALBUM, "a long drive", 1_000_000, album=spec)
    return BookRun(
        "run-1", brief, StagePlan(BookKind.ALBUM, ("concept", "tracklist")), Budget(1_000_000)
    )


def test_an_album_run_round_trips_exactly() -> None:
    made = album_run()
    assert CODEC.decode(CODEC.encode(made)) == made


def test_a_run_stored_before_albums_existed_loads_with_no_album() -> None:
    brief = BookBrief(BookKind.NOVEL, "a heist", 1_000_000)
    made = BookRun("run-2", brief, StagePlan(BookKind.NOVEL, ("brief",)), Budget(1_000_000))
    document = json.loads(CODEC.encode(made))
    document["brief"].pop("album", None)
    assert CODEC.decode(json.dumps(document)).brief.album is None
