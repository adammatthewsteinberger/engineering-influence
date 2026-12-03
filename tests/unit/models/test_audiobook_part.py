# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).

"""AudiobookPart: a title and the audio it is stored as, and nothing blank."""

import pytest

from engineering_influence.models.audiobook_part import AudiobookPart


def test_a_part_has_a_title_the_audio_and_is_a_chapter_unless_it_is_credits() -> None:
    assert AudiobookPart("One", "a.wav").chapter is True
    assert AudiobookPart("Opening Credits", "c.wav", chapter=False).chapter is False


@pytest.mark.parametrize(("title", "artifact"), [("", "a.wav"), ("One", "  ")])
def test_a_part_with_no_title_or_no_audio_is_refused(title: str, artifact: str) -> None:
    with pytest.raises(ValueError, match="title"):
        AudiobookPart(title, artifact)
