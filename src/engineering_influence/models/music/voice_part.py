# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The six classical voice parts."""

from enum import StrEnum


class VoicePart(StrEnum):
    """Which part a voice sings, from highest to lowest."""

    SOPRANO = "soprano"
    MEZZO = "mezzo"
    ALTO = "alto"
    TENOR = "tenor"
    BARITONE = "baritone"
    BASS = "bass"
