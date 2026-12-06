# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The ways two words can rhyme, from the strongest to none."""

from enum import StrEnum


class RhymeType(StrEnum):
    """What two rhyme keys share. Identical is the same sound on the same start, which a poet counts as a repeat."""

    IDENTICAL = "identical"
    PERFECT = "perfect"
    FAMILY = "family"
    ADDITIVE = "additive"
    SUBTRACTIVE = "subtractive"
    ASSONANCE = "assonance"
    CONSONANCE = "consonance"
    NONE = "none"
