# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The album plan lists the design's fifteen stages; no stage has a recipe until its executor lands."""

import pytest

from engineering_influence.models.book_kind import BookKind
from engineering_influence.services.album_recipes import AlbumRecipes


def test_the_plan_is_the_fifteen_stages_in_order() -> None:
    plan = AlbumRecipes().plan()
    assert plan.kind is BookKind.ALBUM
    assert tuple(plan.stages) == (
        "concept", "tracklist", "cast", "lyrics", "harmony", "melody", "engrave", "arrange",
        "render_band", "sing", "polish_vocals", "mix", "master", "artwork", "package",
    )  # fmt: skip


def test_engrave_is_where_a_run_without_a_release_stops() -> None:
    assert AlbumRecipes.ENGRAVE_STAGE in AlbumRecipes().plan().stages


def test_the_model_stages_have_recipes_and_the_rest_do_not() -> None:
    recipes = AlbumRecipes()
    assert recipes.recipe("concept").template == "album_concept"
    assert recipes.recipe("tracklist").inputs == ("concept",)
    for stage in ("cast", "lyrics", "package"):
        with pytest.raises(ValueError, match="no recipe"):
            recipes.recipe(stage)
