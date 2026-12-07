"""The corpora that ship with the package are readable, and a catalog that is not is refused with the reason."""

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.voice_bank.toml_training_corpora import (
    TomlTrainingCorpora,
)

TABLE = (
    '[[corpus]]\nid = "a"\nname = "A"\nsource_url = ""\nterms_url = ""\ndownload = []\nlicence = "L"\n'
    'commercial_ok = true\ncredit = "C"\nlanguages = ["en"]\nhours = 0\nretrieved = "2026-12-07"\nnotes = []\n'
)


def test_the_shipped_corpora_are_the_lem_corpus_and_your_own_recordings() -> None:
    found = {corpus.id: corpus for corpus in TomlTrainingCorpora().corpora()}
    assert sorted(found) == ["lem_singing", "own"]
    lem = found["lem_singing"]
    assert "CC BY 4.0" in lem.licence and lem.commercial_ok and lem.hours == pytest.approx(10.04)
    assert any(
        "NC-SA" in note for note in lem.notes
    )  # the synthetic extension is not for a release
    assert found["own"].source_url == ""


def test_corpora_are_read_once_and_sorted_by_id() -> None:
    reader = TomlTrainingCorpora(TABLE.replace('id = "a"', 'id = "b"') + TABLE)
    assert [c.id for c in reader.corpora()] == ["a", "b"]
    assert reader.corpora() is reader.corpora()


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("not toml [", "cannot be read"),
        ("x = 1", "cannot be read"),
        (TABLE.replace("hours = 0\n", ""), "missing or unknown key(s): hours"),
        (TABLE + "extra = 1\n", "unknown key(s): extra"),
        (TABLE.replace("hours = 0", "hours = -3"), "hours is a finite number"),
        (TABLE.replace("hours = 0", "hours = nan"), "hours is a finite number"),
        (TABLE.replace('source_url = ""', "source_url = 5"), "http(s) links"),
        (TABLE.replace('languages = ["en"]', "languages = [1]"), "lists of text"),
        (TABLE.replace('credit = "C"', 'credit = "C\\\\"'), "no quote"),
        (TABLE.replace("download = []", 'download = "abc"'), "lists of text"),
        ("corpus = 1", "each corpus is a"),
        ("corpus = [1]", "each corpus is a"),
    ],
)
def test_a_catalog_that_is_not_usable_is_refused_with_the_reason(text: str, reason: str) -> None:
    with pytest.raises(ApplicationError) as error:
        TomlTrainingCorpora(text).corpora()
    assert error.value.code == "VOICEBANK_INVALID" and reason in error.value.message
