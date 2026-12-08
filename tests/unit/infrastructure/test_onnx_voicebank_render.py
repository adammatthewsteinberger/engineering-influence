"""The renderer the ONNX singer ships: it reads a ``.ds`` script into timed phones and a pitch curve, finds the bank's
speaker, tokens and vocoder, and refuses a script or bank it cannot sing. It is a program, never imported by the
package, so it is loaded from its file here; the ONNX models themselves are exercised only on a machine with a bank."""

import json
import sys
import types
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from engineering_influence.infrastructure.singing.onnx_voicebank_singer import OnnxVoicebankSinger


def _load() -> Any:
    loader = SourceFileLoader("onnx_voicebank_render", str(OnnxVoicebankSinger.RENDERER))
    spec = spec_from_loader(loader.name, loader)
    assert spec is not None
    module = module_from_spec(spec)
    loader.exec_module(module)
    return module


R = _load()
PHRASE = {
    "offset": 1.0,
    "ph_seq": "AH M EY Z IH NG SP",
    "ph_num": "1 2 3 1",
    "note_seq": "D4 G4 B4 G4 rest",
    "note_dur": "0.5 1.0 0.25 0.25 0.5",
    "note_slur": "0 0 0 1 0",
}


@pytest.mark.parametrize(
    ("name", "number"), [("C4", 60), ("C#4", 61), ("Bb3", 58), ("a-1", 9), ("rest", None)]
)
def test_note_names_become_midi_numbers(name: str, number: int | None) -> None:
    assert R.midi(name) == number


def test_a_note_that_is_not_a_pitch_is_refused() -> None:
    with pytest.raises(R.RenderError, match="H4"):
        R.midi("H4")


def test_phones_are_grouped_into_syllables_and_a_slur_lengthens_the_one_before() -> None:
    found = R.syllables(PHRASE)
    assert [s["phones"] for s in found] == [["ah"], ["m", "ey"], ["z", "ih", "ng"], ["sp"]]
    assert found[2]["notes"] == [(71, 0.25), (67, 0.25)] and found[3]["notes"] == [(None, 0.5)]


@pytest.mark.parametrize(
    "change",
    [
        {"ph_num": "1 2 3 2"},
        {"note_dur": "0.5 1.0"},
        {"note_slur": "1 0 0 1 0"},
        {"ph_num": "1 2 4", "note_slur": "0 0 0 0 0"},
        {"note_slur": "0 0 0 0 0"},
        {"ph_seq": "AH M EY Z IH NG SP SP", "ph_num": "1 2 3 1 1"},
    ],
)
def test_a_phrase_whose_parts_do_not_line_up_is_refused(change: dict[str, str]) -> None:
    with pytest.raises(R.RenderError):
        R.syllables({**PHRASE, **change})


def test_without_slurs_every_note_starts_a_syllable() -> None:
    phrase = {k: v for k, v in PHRASE.items() if k != "note_slur"}
    phrase |= {"ph_num": "1 2 2 1 1", "ph_seq": "AH M EY Z IH NG SP"}
    assert len(R.syllables(phrase)) == 5


def test_timing_sings_onsets_before_the_note_and_keeps_the_phrase_length() -> None:
    seq, notes = R.timing(R.syllables(PHRASE))
    assert seq[0][0] == "SP" and seq[-1] == ("SP", R.TAIL)
    assert [p for p, _ in seq if p != "SP"] == ["ah", "m", "ey", "z", "ih", "ng"]
    total = R.LEAD + 0.5 + 1.0 + 0.25 + 0.25 + 0.5 + R.TAIL
    assert sum(length for _, length in seq) == pytest.approx(total)
    assert notes[0] == (62, R.LEAD, R.LEAD + 0.5)
    m = next(length for p, length in seq if p == "m")
    assert m == pytest.approx(R.ONSET)
    assert all(length > 0 for _, length in seq)


def test_a_vowelless_syllable_sings_its_last_phone_and_a_leading_rest_is_kept() -> None:
    phrase = {"ph_seq": "SP HH M", "ph_num": "1 2", "note_seq": "rest C4", "note_dur": "0.5 0.5"}
    seq, notes = R.timing(R.syllables(phrase))
    assert [p for p, _ in seq if p != "SP"] == ["hh", "m"] and notes == [(60, 0.8, 1.3)]


def test_frames_round_without_drifting_from_the_seconds() -> None:
    seq = [("a", 0.0101)] * 1000
    assert sum(R.frames(seq)) == round(10.1 / R.FRAME)


def test_the_pitch_curve_holds_each_note_bridges_rests_and_glides() -> None:
    curve = R.pitch_curve(np, [(60, 0.0, 0.5), (None, 0.5, 1.0), (64, 1.0, 1.5)], 130, transpose=2)
    assert len(curve) == 130
    assert curve[10] == pytest.approx(62) and curve[100] == pytest.approx(66)
    assert 62 < curve[64] < 66


def test_a_phrase_with_no_sung_note_has_no_pitch() -> None:
    with pytest.raises(R.RenderError, match="no sung note"):
        R.pitch_curve(np, [(None, 0.0, 1.0)], 10)


def test_tokens_prefer_the_language_prefix_then_the_bare_phone() -> None:
    phmap = {"en/ah": 1, "m": 2, "SP": 0}
    assert R.token(phmap, "ah", "en") == "en/ah" and R.token(phmap, "m", "en") == "m"
    assert R.token(phmap, "sp", "en") == "SP" and R.token(phmap, "zh", "en") is None


def test_the_speaker_is_matched_in_any_case_or_refused_naming_the_ones_there_are() -> None:
    config = {"speakers": ["Civet", "Quoll"]}
    assert R.speaker_name(config, "civet") == "Civet"
    with pytest.raises(R.RenderError, match="Civet, Quoll"):
        R.speaker_name(config, "lem")
    with pytest.raises(R.RenderError, match="none"):
        R.speaker_name({}, "lem")


def test_tables_are_read_from_json_or_text(tmp_path: Path) -> None:
    (tmp_path / "p.json").write_text(json.dumps({"SP": 0, "ah": 1}))
    (tmp_path / "p.txt").write_text("SP\n\nah\n")
    (tmp_path / "l.json").write_text(json.dumps({"en": 1}))
    assert R.read_phonemes(str(tmp_path / "p.json")) == {"SP": 0, "ah": 1}
    assert R.read_phonemes(str(tmp_path / "p.txt")) == {"SP": 0, "ah": 2}
    assert R.read_languages(str(tmp_path), {"languages": "l.json"}) == {"en": 1}
    assert R.read_languages(str(tmp_path), {}) == {}


def test_the_vocoder_is_found_in_the_vocoders_folder_or_the_bank(tmp_path: Path) -> None:
    bank, vocoders = tmp_path / "bank", tmp_path / "vocoders"
    (vocoders / "hifi").mkdir(parents=True)
    (bank / "dsvocoder").mkdir(parents=True)
    nested = vocoders / "hifi" / "hifi.onnx"
    nested.write_bytes(b"")
    own = bank / "dsvocoder" / "own.onnx"
    own.write_bytes(b"")
    config = {"vocoder": "hifi"}
    assert R.vocoder_path(str(bank), config, str(vocoders)) == str(nested)
    (vocoders / "hifi.onnx").write_bytes(b"")
    assert R.vocoder_path(str(bank), config, str(vocoders)) == str(vocoders / "hifi.onnx")
    assert R.vocoder_path(str(bank), config, "") == str(own)
    own.unlink()
    with pytest.raises(R.RenderError, match="place hifi.onnx"):
        R.vocoder_path(str(bank), config, "")
    with pytest.raises(R.RenderError, match="names no vocoder"):
        R.vocoder_path(str(tmp_path / "none"), {}, "")


def test_a_wav_is_written_as_clipped_16_bit_mono(tmp_path: Path) -> None:
    out = tmp_path / "v.wav"
    R.write_wav(np, str(out), np.array([0.0, 2.0, -2.0], dtype=np.float32))
    import wave

    with wave.open(str(out)) as sound:
        assert (sound.getnchannels(), sound.getsampwidth(), sound.getframerate()) == (1, 2, 44100)
        assert sound.readframes(3) == np.array([0, 32767, -32767], dtype="<i2").tobytes()


def _modules(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = types.ModuleType("onnxruntime")
    yaml = types.ModuleType("yaml")
    yaml.safe_load = lambda handle: json.loads(handle.read() or "null")  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "onnxruntime", fake)
    monkeypatch.setitem(sys.modules, "yaml", yaml)


def _run(tmp_path: Path, config: dict[str, Any] | None, script: str = "[]") -> tuple[int, str]:
    bank = tmp_path / "bank"
    bank.mkdir(exist_ok=True)
    if config is not None:
        (bank / "dsconfig.yaml").write_text(json.dumps(config))
    (bank / "phonemes.json").write_text(json.dumps({"SP": 0}))
    (tmp_path / "song.ds").write_text(script)
    return R.main(
        ["--bank", str(bank), "--speaker", "civet", "--script", str(tmp_path / "song.ds"),
         "--out", str(tmp_path / "v.wav")]
    ), str(bank)  # fmt: skip


@pytest.mark.parametrize(
    ("config", "script", "says"),
    [
        (None, "[]", "holds no dsconfig.yaml"),
        ({"sample_rate": 24000}, "[]", "44100"),
        ({"phonemes": "phonemes.json", "speakers": ["Civet"]}, "[]", "names no vocoder"),
    ],
)
def test_a_bank_or_script_that_cannot_be_sung_exits_2_with_the_reason(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    config: dict[str, Any] | None,
    script: str,
    says: str,
) -> None:
    _modules(monkeypatch)
    status, _ = _run(tmp_path, config, script)
    assert status == 2 and says in capsys.readouterr().err


def test_an_empty_script_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _modules(monkeypatch)
    (tmp_path / "bank" / "dsvocoder").mkdir(parents=True)
    (tmp_path / "bank" / "dsvocoder" / "v.onnx").write_bytes(b"")
    config = {"phonemes": "phonemes.json", "speakers": ["Civet"]}
    status, _ = _run(tmp_path, config, "[]")
    assert status == 2 and "no phrase" in capsys.readouterr().err
