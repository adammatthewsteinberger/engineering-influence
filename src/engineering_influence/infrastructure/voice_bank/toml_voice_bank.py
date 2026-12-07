# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Voicebank records from TOML: the catalog shipped in the wheel, then any the user adds."""

import json
import tomllib
from collections.abc import Callable, Sequence
from importlib import resources
from pathlib import Path
from typing import Any

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.voice_bank_interface import VoiceBankInterface
from engineering_influence.models.music.attestation import Attestation
from engineering_influence.models.music.voicebank import Voicebank
from engineering_influence.services.interfaces.voicebank_parser_interface import (
    VoicebankParserInterface,
)


class TomlVoiceBank(VoiceBankInterface):
    """A catalog file holds ``[[voicebank]]`` tables. The shipped ``catalog.toml`` loads first, then every ``*.toml`` in
    each extra folder (the runtime passes ``EI_VOICE_CATALOGS``); a later bank with the same id replaces an earlier one.
    Attestations live in one file of ``[[attestation]]`` tables that ``attest`` appends to. The package ships no
    attestation: a person makes each one."""

    def __init__(
        self,
        parser: VoicebankParserInterface,
        extra_folders: Sequence[Path] = (),
        attestation_file: Path | None = None,
        packaged: Callable[[], str] | None = None,
    ) -> None:
        """Parse with `parser`, add `extra_folders` after the packaged catalog, and keep attestations in `attestation_file`."""
        self._parser = parser
        self._extra = tuple(extra_folders)
        self._file = attestation_file
        self._packaged = packaged or self._packaged_text
        self._banks: tuple[Voicebank, ...] | None = None

    def banks(self) -> tuple[Voicebank, ...]:
        """Every voicebank, sorted by id."""
        if self._banks is None:
            sources = [("the shipped catalog", self._packaged())]
            for folder in self._extra:
                if not folder.is_dir():
                    raise self._invalid(str(folder), "is not a folder")
                for path in sorted(folder.glob("*.toml")):
                    if path.name.startswith(
                        "."
                    ):  # macOS leaves ._name.toml copies on external drives
                        continue
                    try:
                        sources.append((str(path), path.read_text(encoding="utf-8")))
                    except (OSError, UnicodeDecodeError) as error:
                        raise self._invalid(str(path), f"cannot be read ({error})") from error
            found: dict[str, Voicebank] = {}
            for source, text in sources:
                for table in self._tables(source, text, "voicebank"):
                    try:
                        bank = self._parser.parse(table)
                    except ValueError as error:
                        raise self._invalid(source, str(error)) from error
                    found[bank.id] = bank
            self._banks = tuple(sorted(found.values(), key=lambda b: b.id))
        return self._banks

    def attestations(self) -> tuple[Attestation, ...]:
        """Every attestation recorded so far."""
        if self._file is None or not self._file.exists():
            return ()
        source = str(self._file)
        try:
            text = self._file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise self._invalid(source, f"cannot be read ({error})") from error
        try:
            return tuple(
                Attestation(**table) for table in self._tables(source, text, "attestation")
            )
        except (TypeError, ValueError) as error:
            raise self._invalid(source, str(error)) from error

    def attest(self, attestation: Attestation) -> None:
        """Append the attestation to the file, which is created when it does not exist."""
        if self._file is None:
            raise self._invalid(
                "the attestation file", "is not set; name one with EI_VOICES_ATTESTATIONS"
            )
        fields = (
            ("bank_id", attestation.bank_id), ("kind", attestation.kind),
            ("terms_sha256", attestation.terms_sha256), ("by", attestation.by), ("on", attestation.on),
        )  # fmt: skip
        block = "[[attestation]]\n" + "".join(
            f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in fields
        )
        tomllib.loads(block)  # a block the reader cannot read is never appended
        try:
            self._file.parent.mkdir(parents=True, exist_ok=True)
            with self._file.open("a", encoding="utf-8") as handle:
                handle.write(("\n" if self._file.stat().st_size else "") + block)
        except OSError as error:
            raise self._invalid(str(self._file), f"cannot be written ({error})") from error

    def _tables(self, source: str, text: str, key: str) -> list[dict[str, Any]]:
        try:
            data = tomllib.loads(text)
        except tomllib.TOMLDecodeError as error:
            raise self._invalid(source, str(error)) from error
        tables = data.get(key, [])
        if not isinstance(tables, list) or not all(isinstance(t, dict) for t in tables):
            raise self._invalid(source, f"[[{key}]] is a list of tables")
        return tables

    @staticmethod
    def _invalid(source: str, reason: str) -> ApplicationError:
        return ApplicationError(
            code="VOICEBANK_INVALID",
            message=f"the voicebank records in {source} are not usable: {reason}",
            http_status=400,
        )

    @staticmethod
    def _packaged_text() -> str:
        """The catalog shipped inside the wheel."""
        return (
            resources.files("engineering_influence.infrastructure.voice_bank")
            .joinpath("catalog.toml")
            .read_text(encoding="utf-8")
        )
