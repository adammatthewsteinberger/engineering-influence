# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""A person's record that they checked a voicebank's terms."""

import re
from dataclasses import dataclass
from datetime import date
from typing import ClassVar

from engineering_influence.models.music.interfaces.attestation_interface import (
    AttestationInterface,
)


@dataclass(frozen=True, slots=True)
class Attestation(AttestationInterface):
    """``kind`` is ``license`` (a paid licence or permission is held), ``terms_review`` (the terms were read on ``on``
    and, when the catalog records a hash of the terms page, that is the one read) or ``vocoder`` (the vocoder's output
    may be used commercially)."""

    KINDS: ClassVar[tuple[str, ...]] = ("license", "terms_review", "vocoder")
    ID: ClassVar[re.Pattern[str]] = re.compile("[a-z][a-z0-9_]*")
    HASH: ClassVar[re.Pattern[str]] = re.compile("([0-9a-f]{64})?")

    bank_id: str
    kind: str
    terms_sha256: str
    by: str
    on: str

    def __post_init__(self) -> None:
        """Refuse a record that names no bank, kind, person or date."""
        ok = (
            isinstance(self.bank_id, str)
            and self.ID.fullmatch(self.bank_id) is not None
            and self.kind in self.KINDS
            and isinstance(self.terms_sha256, str)
            and self.HASH.fullmatch(self.terms_sha256) is not None
            and isinstance(self.by, str)
            and bool(self.by.strip())
            and self.by.isprintable()
        )
        if not ok:
            raise ValueError(
                "an attestation names a bank id, a kind (license, terms_review or vocoder), "
                "a terms sha256 or nothing, and who made it"
            )
        try:
            date.fromisoformat(self.on)
        except (TypeError, ValueError) as error:
            raise ValueError("an attestation's date is written YYYY-MM-DD") from error
