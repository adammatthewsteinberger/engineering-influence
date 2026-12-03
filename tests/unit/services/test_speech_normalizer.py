# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).

"""SpeechNormalizer: written forms become the words a narrator should say."""

import pytest

from engineering_influence.services.interfaces.speech_normalizer_interface import (
    SpeechNormalizerInterface,
)
from engineering_influence.services.speech_normalizer import SpeechNormalizer

say = SpeechNormalizer()


def test_it_is_a_speech_normalizer() -> None:
    assert isinstance(say, SpeechNormalizerInterface)


@pytest.mark.parametrize(
    ("heading", "spoken"),
    [
        ("Chapter 3: Water", "Chapter 3. Water."),
        ("Chapter Three - The Hive", "Chapter Three. The Hive."),
        ("Part 2. Roots", "Part 2. Roots."),
        ("Introduction", "Introduction."),
        ("Why bees? [CALLOUT]", "Why bees?."),
    ],
)
def test_a_heading_stops_after_its_number_and_ends_as_a_sentence(heading: str, spoken: str) -> None:
    assert say.heading(heading).replace("?.", "?.") == spoken


def test_callout_tags_are_taken_out() -> None:
    assert say.sentence("[CALLOUT]Note this.[/CALLOUT]") == "Note this."


@pytest.mark.parametrize(
    ("written", "spoken"),
    [
        ("The CEO met the FBI.", "The C E O met the F B I."),
        (
            "We said NASA and COVID and OSINT plainly.",
            "We said NASA and Covid and oh sint plainly.",
        ),
        ("In the NT and OT.", "In the New Testament and Old Testament."),
        ("The CHAIRMAN spoke.", "The chairman spoke."),
        ("Pages 10-20 and 5–7.", "Pages 10 to 20 and 5 to 7."),
        ("It is 50% sure.", "It is 50 percent sure."),
        ("x = y and a + b", "x equals y and a plus b"),
        ("hot/cold air", "hot, cold air"),
        (
            "See #3 and e.g. this, i.e. that, vs. them, et al.",
            "See number 3 and for example, this, that is, that, versus them, and colleagues",
        ),
        (
            "Dr. Smith, Mr. Jones and Mrs. Lee at St. Paul",
            "Doctor Smith, Mister Jones and Missus Lee at Saint Paul",
        ),
        ("See No. 5, ch. 2 and p. 9.", "See number 5, chapter 2 and page 9."),
        (
            "20 kg at 5 km and 30 ppm, 60 bpm, 12 kcal.",
            "20 kilograms at 5 kilometers and 30 parts per million, 60 beats per minute, 12 kilocalories.",
        ),
        (
            "It is 20 °C or 68 °F, 5 mg, 10 ml, 8 oz, 3 m away.",
            "It is 20 degrees Celsius or 68 degrees Fahrenheit, 5 milligrams, 10 milliliters, 8 ounces, 3 meters away.",
        ),
        (
            "1½ cups, ½ cup, 2¼ and ¼.",
            "1 and a half cups, one half cup, 2 and a quarter and one quarter.",
        ),
        ("about ≈ 5, −3, 4 × 5, 3 x 4, a → b", "about about 5, minus 3, 4 times 5, 3 by 4, a to b"),
        ("Visit www.example.org/page now", "Visit the website now"),
        ("A word — another – there; here ;", "A word, another, there; here;"),
    ],
)
def test_written_forms_are_spoken(written: str, spoken: str) -> None:
    assert say.sentence(written) == spoken


@pytest.mark.parametrize(
    ("written", "spoken"),
    [
        ("1 John 2:2", "First John 2, verse 2"),
        ("Romans 8:28-30", "Romans 8, verses 28 through 30"),
        ("Song of Solomon 2:1", "Song of Solomon 2, verse 1"),
        ("Psalm 23:4", "Psalm 23, verse 4"),
        ("Dolphin 12:30", "Dolphin 12:30"),
        ("2 Timothy and 3 John", "Second Timothy and Third John"),
    ],
)
def test_scripture_is_read_as_a_person_reads_it(written: str, spoken: str) -> None:
    assert say.sentence(written) == spoken


def test_a_shouted_line_is_sentence_cased_so_it_is_read_not_spelled() -> None:
    assert (
        say.sentence("THE SYSTEM HAS FAILED. TRY AGAIN: NOW")
        == "The system has failed. Try again: Now"
    )


def test_the_authors_respellings_win_and_ignore_case() -> None:
    mine = SpeechNormalizer({"Kokoro": "ko ko ro", "ESV": "English Standard"})
    assert mine.sentence("kokoro and ESV") == "ko ko ro and English Standard"
