"""A training corpus names where it came from, the licence it was found under and when."""

from typing import Any

import pytest

from engineering_influence.models.music.training_corpus import TrainingCorpus

GOOD: dict[str, Any] = {
    "id": "a_corpus", "name": "A corpus", "source_url": "https://corpus.example", "terms_url": "", "download": ("get it",),
    "licence": "CC BY 4.0", "commercial_ok": True, "credit": "Someone", "languages": ("en",),
    "hours": 1.5, "retrieved": "2026-12-07", "notes": (),
}  # fmt: skip


def test_a_complete_entry_is_accepted_and_a_corpus_of_your_own_has_no_link() -> None:
    assert TrainingCorpus(**GOOD).id == "a_corpus"
    assert TrainingCorpus(**{**GOOD, "source_url": "", "hours": 0}).source_url == ""


@pytest.mark.parametrize(
    "change",
    [
        {"id": "Bad Id"},
        {"id": 3},
        {"name": " "},
        {"licence": ""},
        {"credit": 5},
        {"source_url": "ftp://corpus.example"},
        {"commercial_ok": "yes"},
        {"languages": ()},
        {"hours": -1},
        {"hours": True},
        {"hours": "ten"},
        {"retrieved": "yesterday"},
        {"retrieved": None},
        {"terms_url": "ftp://terms.example"},
        {"terms_url": 4},
        {"hours": float("nan")},
        {"hours": float("inf")},
        {"credit": 'a"b'},
        {"credit": "a\\b"},
        {"credit": "a\nb"},
        {"source_url": 'https://x.example/"'},
        {"languages": (1,)},
        {"languages": ('e"n',)},
        {"download": "abc"},
        {"download": (3,)},
        {"notes": ["a list is not a tuple"]},
    ],
)
def test_an_entry_that_is_incomplete_or_unreadable_is_refused(change: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match="training corpus"):
        TrainingCorpus(**{**GOOD, **change})
