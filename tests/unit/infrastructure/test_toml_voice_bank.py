from pathlib import Path

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.voice_bank.toml_voice_bank import TomlVoiceBank
from engineering_influence.models.music.attestation import Attestation
from engineering_influence.services.voicebank_parser import VoicebankParser

CATALOG = (
    Path(__file__).parents[3] / "src/engineering_influence/infrastructure/voice_bank/catalog.toml"
).read_text(encoding="utf-8")


def bank(*folders: Path, attestations: Path | None = None) -> TomlVoiceBank:
    return TomlVoiceBank(VoicebankParser(), folders, attestations)


def test_four_banks_and_ten_voices_ship_in_the_wheel() -> None:
    banks = bank().banks()
    assert [b.id for b in banks] == [
        "chiaki_v1_7",
        "hoshino_hanami_v1",
        "lem_ds25",
        "leona_ds_beta",
    ]
    assert sum(len(b.voices()) for b in banks) == 10


def test_the_shipped_catalog_never_calls_an_unstated_fact_allowed() -> None:
    by_id = {b.id: b for b in bank().banks()}
    assert by_id["hoshino_hanami_v1"].political == "banned"
    assert by_id["hoshino_hanami_v1"].religious == "no_proselytizing"
    assert by_id["hoshino_hanami_v1"].vocoder_output_commercial == "unstated"
    assert by_id["chiaki_v1_7"].religious == "unstated"
    assert by_id["chiaki_v1_7"].vocoder_output_commercial == "unstated"
    assert all(b.terms_sha256 == "" and not b.range_measured for b in by_id.values())


def test_a_folder_adds_a_bank_and_can_replace_a_shipped_one(tmp_path: Path) -> None:
    mine = CATALOG.split("[[voicebank]]")[4]  # the CHiAKi entry
    (tmp_path / "mine.toml").write_text(
        "[[voicebank]]" + mine.replace('"chiaki_v1_7"', '"mine"', 1)
    )
    (tmp_path / "more.toml").write_text(
        "[[voicebank]]"
        + mine.replace('credit = "Vocal: CHiAKi (DiffSinger)"', 'credit = "changed"')
    )
    (tmp_path / "notes.txt").write_text("nothing")
    (tmp_path / "._mine.toml").write_bytes(b"\xff\xfe")
    found = {b.id: b for b in bank(tmp_path).banks()}
    assert "mine" in found
    assert found["chiaki_v1_7"].credit == "changed"


def test_a_missing_folder_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ApplicationError) as caught:
        bank(tmp_path / "nope").banks()
    assert caught.value.code == "VOICEBANK_INVALID"
    assert caught.value.http_status == 400
    assert "is not a folder" in caught.value.message


@pytest.mark.parametrize(
    "kind", ["not_toml", "missing_keys", "not_a_list", "directory", "not_utf8"]
)
def test_a_bad_catalog_file_is_refused_and_named(tmp_path: Path, kind: str) -> None:
    path = tmp_path / "bad.toml"
    if kind == "directory":
        path.mkdir()
    elif kind == "not_utf8":
        path.write_bytes(b"\xff\xfe")
    else:
        path.write_text(
            {
                "not_toml": "= nope [",
                "missing_keys": '[[voicebank]]\nid = "x"',
                "not_a_list": 'voicebank = "x"',
            }[kind]
        )
    with pytest.raises(ApplicationError) as caught:
        bank(tmp_path).banks()
    assert caught.value.code == "VOICEBANK_INVALID"
    assert "bad.toml" in caught.value.message


def test_banks_load_once() -> None:
    calls: list[int] = []

    def packaged() -> str:
        calls.append(1)
        return ""

    records = TomlVoiceBank(VoicebankParser(), (), None, packaged)
    records.banks()
    records.banks()
    assert len(calls) == 1


def test_attestations_are_appended_and_read_back(tmp_path: Path) -> None:
    file = tmp_path / "state" / "attest.toml"
    records = bank(attestations=file)
    assert records.attestations() == ()
    first = Attestation("lem_ds25", "terms_review", "", 'Ada "A" Lovelace', "2026-12-06")
    second = Attestation("chiaki_v1_7", "license", "d" * 64, "Ada", "2026-12-07")
    records.attest(first)
    records.attest(second)
    assert records.attestations() == (first, second)


def test_an_attestation_with_an_emoji_in_the_name_reads_back(tmp_path: Path) -> None:
    records = bank(attestations=tmp_path / "attest.toml")
    named = Attestation("lem_ds25", "license", "", 'Adam \U0001f3b5 \\ "A"', "2026-12-06")
    records.attest(named)
    assert records.attestations() == (named,)


def test_a_non_table_entry_is_refused_not_crashed(tmp_path: Path) -> None:
    (tmp_path / "bad.toml").write_text("voicebank = [1, 2]")
    with pytest.raises(ApplicationError) as caught:
        bank(tmp_path).banks()
    assert "bad.toml" in caught.value.message


def test_attestations_cannot_be_kept_without_a_file() -> None:
    records = bank()
    assert records.attestations() == ()
    with pytest.raises(ApplicationError) as caught:
        records.attest(Attestation("lem_ds25", "license", "", "Ada", "2026-12-06"))
    assert caught.value.code == "VOICEBANK_INVALID"


@pytest.mark.parametrize(
    "text",
    [
        "= nope [",
        'attestation = "x"',
        '[[attestation]]\nbank_id = "x"',
        '[[attestation]]\nbank_id = "x"\nkind = "trust"\nterms_sha256 = ""\nby = "a"\non = "2026-12-06"',
    ],
)
def test_a_bad_attestation_file_is_refused_and_named(tmp_path: Path, text: str) -> None:
    file = tmp_path / "attest.toml"
    file.write_text(text)
    with pytest.raises(ApplicationError) as caught:
        bank(attestations=file).attestations()
    assert caught.value.code == "VOICEBANK_INVALID"
    assert "attest.toml" in caught.value.message


def test_an_unreadable_attestation_file_is_refused(tmp_path: Path) -> None:
    file = tmp_path / "attest.toml"
    file.write_bytes(b"\xff\xfe")
    with pytest.raises(ApplicationError) as caught:
        bank(attestations=file).attestations()
    assert "cannot be read" in caught.value.message


def test_an_attestation_that_cannot_be_written_is_refused(tmp_path: Path) -> None:
    blocker = tmp_path / "blocker"
    blocker.write_text("a file where a folder must be")
    records = bank(attestations=blocker / "attest.toml")
    with pytest.raises(ApplicationError) as caught:
        records.attest(Attestation("lem_ds25", "license", "", "Ada", "2026-12-06"))
    assert caught.value.code == "VOICEBANK_INVALID"
    assert "cannot be written" in caught.value.message
