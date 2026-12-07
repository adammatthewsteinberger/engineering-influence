# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The stages of an album run, in order. The executors arrive one milestone at a time, so no stage has a recipe yet."""

from typing import ClassVar

from engineering_influence.interfaces.stage_recipes_interface import StageRecipesInterface
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.stage_plan import StagePlan
from engineering_influence.models.stage_recipe import StageRecipe


class AlbumRecipes(StageRecipesInterface):
    """The plan is the album design's fifteen stages: the idea, the words, the score, the sheet music, the sound and
    the release package. Nothing can run them yet, so ``CreateRun`` still refuses to start an album; recipes are added when each stage's executor lands."""

    ENGRAVE_STAGE: ClassVar[str] = "engrave"
    STAGES: ClassVar[tuple[str, ...]] = (
        "concept",
        "tracklist",
        "cast",
        "lyrics",
        "harmony",
        "melody",
        ENGRAVE_STAGE,
        "arrange",
        "render_band",
        "sing",
        "polish_vocals",
        "mix",
        "master",
        "artwork",
        "package",
    )

    def plan(self) -> StagePlan:
        """The stages of an album run, in order; the last eight make the release."""
        return StagePlan(BookKind.ALBUM, self.STAGES)

    def recipe(self, stage: str) -> StageRecipe:
        """Always a ValueError: no album stage has a recipe yet."""
        raise ValueError(f"an album run has no recipe for stage {stage!r}")
