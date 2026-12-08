# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Holds one song's words to the title and form the tracklist chose, and to the lyric checker's blocking rules."""

from typing import ClassVar

from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.song_plan import SongPlan
from engineering_influence.services.interfaces.album_lyrics_check_interface import (
    AlbumLyricsCheckInterface,
)
from engineering_influence.services.interfaces.lyric_checker_interface import LyricCheckerInterface


class AlbumLyricsCheck(AlbumLyricsCheckInterface):
    """The title must be the tracklist's (ignoring case and punctuation) and the sections must be the form's sung ones,
    in order: a form's intro and outro are played, not sung. The lyric checker's blocking issues are added. Its warnings
    are not reported, because a stage check can only block."""

    UNSUNG: ClassVar[frozenset[SectionLabel]] = frozenset({SectionLabel.INTRO, SectionLabel.OUTRO})

    def __init__(self, checker: LyricCheckerInterface) -> None:
        """Use the lyric checker for the rules that do not depend on the tracklist."""
        self._checker = checker

    def problems(self, sheet: LyricSheet, plan: SongPlan, profile: GenreProfile) -> tuple[str, ...]:
        """The problems with the words, as text a model can act on."""
        found: list[str] = []
        if self._squash(sheet.title) != self._squash(plan.title):
            found.append(f"the title is {sheet.title!r} but this song's title is {plan.title!r}")
        sung = tuple(x for x in profile.forms[plan.form] if x not in self.UNSUNG)
        have = tuple(section.label for section in sheet.sections)
        played = tuple(dict.fromkeys(label for label in have if label in self.UNSUNG))
        if have != sung and played:
            # Said plainly, because "the sections run intro, verse, ..." led a model to give the intro words.
            one = len(played) == 1
            found.append(
                f"the {' and '.join(label.value for label in played)} {'is' if one else 'are'} played, not sung: "
                f"leave {'it' if one else 'them'} out, and write only the sections {self._names(sung)}, in that order"
            )
        elif have != sung:
            found.append(
                f"the sections run {self._names(have)} but this song's form is {self._names(sung)}"
            )
        found.extend(issue.detail for issue in self._checker.check(sheet) if issue.blocking)
        return tuple(found)

    @staticmethod
    def _names(labels: tuple[SectionLabel, ...]) -> str:
        return ", ".join(label.value for label in labels)

    @staticmethod
    def _squash(text: str) -> str:
        return "".join(c for c in text.casefold() if c.isalnum())
