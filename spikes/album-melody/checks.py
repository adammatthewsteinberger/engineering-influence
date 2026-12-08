"""Spike 0 prototype of the album blocking checks. Throwaway; not for src/.

Blocking (what the spike gates on):
  syllable_count  every lyric syllable gets >=1 note, in order, none skipped;
                  each word's hyphenation agrees with CMUdict syllable counts
  word_rest       no rest between two syllables of one word
  range           every note inside the cast voice's HARD range
  chord_parse     every chord symbol parses; one entry per bar
  form_length     expanded form lasts 1:30..6:00
Plus ``schema`` (JSON/structure the checks need in order to run) reported apart.
Warnings are collected but never gate.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

CMUDICT_PATH = Path(__file__).parent / "data" / "cmudict.dict"

VOICES = {  # MIDI numbers; hard range = blocking, safe = warning
    "baritone": {"hard": (45, 67), "safe": (48, 64)},   # A2-G4 / C3-E4
    "feminine": {"hard": (53, 81), "safe": (57, 76)},   # F3-A5 / A3-E5
}
NOTE_RE = re.compile(r"^([A-G])([#b]?)(-?\d)$")
PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
CHORD_RE = re.compile(
    r"^([A-G][#b]?)"
    r"(maj7|maj9|maj|min7|min9|min|m7b5|m7|m9|m11|m6|mMaj7|m|dim7|dim|aug|sus2|sus4|sus|add9|add11|"
    r"13|11|9|7|6|5|2|4|\+)?"
    r"((?:add9|add11|sus4|sus2|b5|#5|b9|#9|#11|b13)*)"
    r"(?:/([A-G][#b]?))?$"
)
QUALITY_PCS = {
    None: (0, 4, 7), "maj": (0, 4, 7), "m": (0, 3, 7), "min": (0, 3, 7), "dim": (0, 3, 6),
    "aug": (0, 4, 8), "+": (0, 4, 8), "sus": (0, 5, 7), "sus2": (0, 2, 7), "sus4": (0, 5, 7),
    "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "min7": (0, 3, 7, 10),
    "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9), "9": (0, 4, 7, 10, 2), "maj9": (0, 4, 7, 11, 2),
    "m9": (0, 3, 7, 10, 2), "add9": (0, 4, 7, 2), "5": (0, 7), "dim7": (0, 3, 6, 9),
    "m7b5": (0, 3, 6, 10), "2": (0, 2, 7), "4": (0, 5, 7), "11": (0, 4, 7, 10, 2, 5),
    "13": (0, 4, 7, 10, 2, 9), "min9": (0, 3, 7, 10, 2), "m11": (0, 3, 7, 10, 2, 5),
    "add11": (0, 4, 7, 5), "mMaj7": (0, 3, 7, 11),
}

_cmu: dict[str, set[int]] | None = None


def cmu() -> dict[str, set[int]]:
    global _cmu
    if _cmu is None:
        _cmu = {}
        for line in CMUDICT_PATH.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = line.split()
            word = re.sub(r"\(\d+\)$", "", parts[0])
            _cmu.setdefault(word, set()).add(sum(ch[-1].isdigit() for ch in parts[1:]))
    return _cmu


def parse_pitch(text: str) -> int | None:
    m = NOTE_RE.match(str(text).strip())
    if not m:
        return None
    n, acc, octv = m.groups()
    return PC[n] + {"": 0, "#": 1, "b": -1}[acc] + 12 * (int(octv) + 1)


def chord_pcs(sym: str) -> tuple[int, ...] | None:
    m = CHORD_RE.match(sym)
    if not m:
        return None
    root, qual, extra, _bass = m.groups()
    rp = PC[root[0]] + {"": 0, "#": 1, "b": -1}[root[1:]]
    pcs = QUALITY_PCS.get(qual)
    if pcs is None:
        return None
    return tuple((rp + p) % 12 for p in pcs)


def meter_beats(meter: str) -> tuple[float, float]:
    """(beats per bar in quarter notes, quarter notes per beat unit used for bpm)."""
    num, den = (int(x) for x in meter.split("/"))
    return num * 4 / den, 1.0


def load_song(song_dir: Path) -> dict:
    return {k: json.loads((song_dir / f"{k}.json").read_text()) for k in ("lyrics", "harmony", "melody")}


def flatten_syllables(lines: list[str]):
    """-> list of dict(text, word_idx, line_idx), words list(each: raw word, nsyl)."""
    syls, words = [], []
    for li, line in enumerate(lines):
        for raw in line.split():
            parts = [p for p in raw.split("-") if p != ""]
            wi = len(words)
            words.append({"raw": raw, "n": len(parts), "line": li})
            for p in parts:
                syls.append({"text": p, "word": wi, "line": li})
    return syls, words


def validate(song: dict, voice: str) -> dict:
    """Return {'blocking': {check: [findings]}, 'warnings': [..], 'seconds': float|None}."""
    blocking = {k: [] for k in ("schema", "syllable_count", "word_rest", "range", "chord_parse", "form_length")}
    warnings: list[str] = []
    seconds = None
    try:
        lyr, har, mel = song["lyrics"], song["harmony"], song["melody"]
        meter = har.get("meter", "4/4")
        bpb, _ = meter_beats(meter)
        bpm = float(har["bpm"])
        hsecs = har["sections"]
        lsecs = {k: v["lines"] if isinstance(v, dict) else v for k, v in lyr["sections"].items()}
        msecs = mel["sections"]
        form = har["form"]
    except Exception as e:  # noqa: BLE001
        blocking["schema"].append(f"unreadable structure: {e!r}")
        return {"blocking": blocking, "warnings": warnings, "seconds": None}

    # ---- chord_parse + bars
    chord_at: dict[str, list[tuple[float, float, tuple[int, ...] | None]]] = {}
    for sid, sec in hsecs.items():
        bars = sec.get("chords", [])
        if sec.get("bars") != len(bars):
            blocking["chord_parse"].append(f"{sid}: bars={sec.get('bars')} but {len(bars)} chord entries")
        spans = []
        for bi, entry in enumerate(bars):
            syms = str(entry).replace("|", " ").split()
            if not syms:
                blocking["chord_parse"].append(f"{sid} bar {bi + 1}: empty")
                continue
            for ci, s in enumerate(syms):
                pcs = chord_pcs(s)
                if pcs is None:
                    blocking["chord_parse"].append(f"{sid} bar {bi + 1}: cannot parse chord {s!r}")
                lo = bi * bpb + ci * bpb / len(syms)
                spans.append((lo, lo + bpb / len(syms), pcs))
        chord_at[sid] = spans

    # ---- form_length
    try:
        total_bars = 0
        for sid in form:
            if sid not in hsecs:
                blocking["schema"].append(f"form uses undefined section {sid!r}")
            else:
                total_bars += int(hsecs[sid]["bars"])
        seconds = total_bars * bpb * 60.0 / bpm
        if not 90 <= seconds <= 360:
            blocking["form_length"].append(f"{seconds:.0f}s outside 90-360s ({total_bars} bars @ {bpm:g} bpm {meter})")
    except Exception as e:  # noqa: BLE001
        blocking["form_length"].append(f"cannot compute: {e!r}")

    # ---- per lyric section: syllable_count, word_rest, range
    lo_hard, hi_hard = VOICES[voice]["hard"]
    lo_safe, hi_safe = VOICES[voice]["safe"]
    cmu_d = cmu()
    used_in_form = set(form)
    for sid, lines in lsecs.items():
        if sid not in hsecs:
            blocking["schema"].append(f"lyrics section {sid!r} not in harmony")
            continue
        syls, words = flatten_syllables(lines)
        # hyphenation vs CMUdict
        for w in words:
            bare = re.sub(r"[^a-z']", "", w["raw"].lower().replace("-", ""))
            if not bare:
                continue
            counts = cmu_d.get(bare)
            if counts is None:
                warnings.append(f"{sid}: word {bare!r} not in CMUdict")
            elif w["n"] not in counts:
                blocking["syllable_count"].append(
                    f"{sid}: {w['raw']!r} written as {w['n']} syllables, CMUdict says {sorted(counts)}")
        if sid not in msecs:
            if sid in used_in_form:
                blocking["syllable_count"].append(f"{sid}: lyrics but no melody")
            continue
        notes_raw = msecs[sid].get("notes", [])
        notes = []
        for i, n in enumerate(notes_raw):
            try:
                p, st, du, si = n
                pm = parse_pitch(p)
                if pm is None:
                    raise ValueError(f"bad pitch {p!r}")
                notes.append((pm, float(st), float(du), int(si)))
            except Exception as e:  # noqa: BLE001
                blocking["schema"].append(f"{sid} note {i}: {e!r} ({n!r})")
        notes.sort(key=lambda t: t[1])
        sec_len = int(hsecs[sid]["bars"]) * bpb
        # syllable alignment
        seen = [n[3] for n in notes]
        want = set(range(len(syls)))
        missing = sorted(want - set(seen))
        extra = sorted(set(seen) - want)
        if missing:
            blocking["syllable_count"].append(
                f"{sid}: {len(syls)} syllables in lyric, notes cover {len(set(seen) & want)}; unmapped e.g. {missing[:5]}")
        if extra:
            blocking["syllable_count"].append(f"{sid}: notes point at nonexistent syllables {extra[:5]}")
        if any(b < a for a, b in zip(seen, seen[1:])):
            blocking["syllable_count"].append(f"{sid}: syllable indices not in order")
        # overlaps, bounds, word rests, range
        for a, b in zip(notes, notes[1:]):
            if b[1] < a[1] + a[2] - 0.01:
                blocking["schema"].append(f"{sid}: overlap at beat {b[1]:g}")
            gap = b[1] - (a[1] + a[2])
            if gap > 0.01 and b[3] == a[3] + 1 and a[3] < len(syls) and b[3] < len(syls) \
                    and syls[a[3]]["word"] == syls[b[3]]["word"]:
                blocking["word_rest"].append(
                    f"{sid}: {gap:g}-beat rest inside {words[syls[a[3]]['word']]['raw']!r}")
        for pm, st, du, si in notes:
            if st < -0.01 or st + du > sec_len + 0.01:
                blocking["schema"].append(f"{sid}: note at beat {st:g} dur {du:g} outside {sec_len:g}-beat section")
            if not lo_hard <= pm <= hi_hard:
                blocking["range"].append(f"{sid}: MIDI {pm} outside {voice} hard range {lo_hard}-{hi_hard}")
            elif not lo_safe <= pm <= hi_safe:
                warnings.append(f"{sid}: MIDI {pm} outside safe range")
        # warning: chord tones on strong beats
        strong = [n for n in notes if abs(n[1] % bpb) < 0.01 or abs(n[1] % bpb - bpb / 2) < 0.01]
        hits = tot = 0
        for pm, st, _du, _si in strong:
            for lo, hi, pcs in chord_at.get(sid, []):
                if lo - 1e-6 <= st < hi - 1e-6 and pcs:
                    tot += 1
                    hits += pm % 12 in pcs
        if tot and hits / tot < 0.6:
            warnings.append(f"{sid}: chord tones on strong beats {hits}/{tot}")
    if not any(lsecs.get(s) for s in form):
        blocking["syllable_count"].append("no lyric section appears in the form")
    return {"blocking": blocking, "warnings": warnings, "seconds": seconds}


def passes(result: dict) -> bool:
    return not any(result["blocking"].values())


def failed_checks(result: dict) -> list[str]:
    return [k for k, v in result["blocking"].items() if v]
