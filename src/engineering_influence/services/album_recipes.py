# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The stages of an album run, in order, and the recipe for each model stage built so far."""

from typing import ClassVar

from engineering_influence.interfaces.stage_recipes_interface import StageRecipesInterface
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.stage_plan import StagePlan
from engineering_influence.models.stage_recipe import StageRecipe


class AlbumRecipes(StageRecipesInterface):
    """The plan is the album design's fifteen stages: the idea, the words, the score, the sheet music, the sound and
    the release package. Only the concept and the tracklist are model stages with a recipe; the other stages are done by code, or by
    the tools it runs, and have none. A run with no release ends at ``engrave``."""

    RECIPES: ClassVar[tuple[StageRecipe, ...]] = (
        StageRecipe("concept", "album_concept", (), 2_000),
        StageRecipe("tracklist", "album_tracklist", ("concept",), 6_000),
    )

    CAST_STAGE: ClassVar[str] = "cast"
    LYRICS_STAGE: ClassVar[str] = "lyrics"
    HARMONY_STAGE: ClassVar[str] = "harmony"
    MELODY_STAGE: ClassVar[str] = "melody"
    ENGRAVE_STAGE: ClassVar[str] = "engrave"
    ARRANGE_STAGE: ClassVar[str] = "arrange"
    RENDER_BAND_STAGE: ClassVar[str] = "render_band"
    SING_STAGE: ClassVar[str] = "sing"
    POLISH_VOCALS_STAGE: ClassVar[str] = "polish_vocals"
    MIX_STAGE: ClassVar[str] = "mix"
    MASTER_STAGE: ClassVar[str] = "master"
    ARTWORK_STAGE: ClassVar[str] = "artwork"
    PACKAGE_STAGE: ClassVar[str] = "package"
    STAGES: ClassVar[tuple[str, ...]] = (
        "concept",
        "tracklist",
        CAST_STAGE,
        LYRICS_STAGE,
        HARMONY_STAGE,
        MELODY_STAGE,
        ENGRAVE_STAGE,
        ARRANGE_STAGE,
        RENDER_BAND_STAGE,
        SING_STAGE,
        POLISH_VOCALS_STAGE,
        MIX_STAGE,
        MASTER_STAGE,
        ARTWORK_STAGE,
        PACKAGE_STAGE,
    )

    def plan(self) -> StagePlan:
        """The stages of an album run, in order; the last eight make the release."""
        return StagePlan(BookKind.ALBUM, self.STAGES)

    def recipe(self, stage: str) -> StageRecipe:
        """The recipe for the stage, or a ValueError: a stage done by code, or not built yet, has none."""
        for recipe in self.RECIPES:
            if recipe.stage == stage:
                return recipe
        raise ValueError(f"an album run has no recipe for stage {stage!r}")
