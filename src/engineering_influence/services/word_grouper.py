# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Groups a score's syllables into words."""

from engineering_influence.models.music.score import Score
from engineering_influence.services.interfaces.word_grouper_interface import WordGrouperInterface


class WordGrouper(WordGrouperInterface):
    """A word is a syllable that starts one, with the syllables after it that do not."""

    def words(self, score: Score) -> tuple[tuple[int, ...], ...]:
        """The syllable numbers of each word, in order."""
        words: list[list[int]] = []
        for index, syllable in enumerate(score.syllables):
            if syllable.starts_word or not words:
                words.append([])
            words[-1].append(index)
        return tuple(tuple(word) for word in words)
