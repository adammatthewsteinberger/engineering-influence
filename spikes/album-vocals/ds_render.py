"""Spike A: write a .ds file from a score, then sing it with an OpenUtau-format DiffSinger ONNX bank.

Throwaway spike code. Run inside the spike's own venv (onnxruntime, numpy, soundfile, pyyaml, cmudict).
Voicebanks are downloaded by the person running the spike and never committed.
"""

import json
import os
import re
import sys
import time

import cmudict
import numpy as np
import onnxruntime as ort
import soundfile as sf
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from songs import SONGS, midi

SR, HOP = 44100, 512
FRAME = HOP / SR
CMU = cmudict.dict()
VOWELS = {
    "AA": "aa",
    "AE": "ae",
    "AH": "ah",
    "AO": "ao",
    "AW": "aw",
    "AY": "ay",
    "EH": "eh",
    "ER": "er",
    "EY": "ey",
    "IH": "ih",
    "IY": "iy",
    "OW": "ow",
    "OY": "oy",
    "UH": "uh",
    "UW": "uw",
}
CONS = {
    k: k.lower()
    for k in [
        "B",
        "CH",
        "D",
        "DH",
        "F",
        "G",
        "HH",
        "JH",
        "K",
        "L",
        "M",
        "N",
        "NG",
        "P",
        "R",
        "S",
        "SH",
        "T",
        "TH",
        "V",
        "W",
        "Y",
        "Z",
        "ZH",
    ]
}
FALLBACK = {
    "shenandoah": "SH EH1 N AH0 N D OW1 AH0",
    "antelope": "AE1 N T AH0 L OW2 P",
    "danny": "D AE1 N IY0",
    "alabama": "AE2 L AH0 B AE1 M AH0",
    "susanna": "S UW0 Z AE1 N AH0",
    "acquaintance": "AH0 K W EY1 N T AH0 N S",
    "discourteously": "D IH0 S K ER1 T IY0 AH0 S L IY0",
    "auld": "AO1 L D",
    "syne": "S AY1 N",
}


def phones(word):
    """The ARPAbet phones of a word."""
    w = word.lower()
    return FALLBACK[w].split() if w in FALLBACK else CMU[w][0]


def is_vowel(p):
    """Whether a phone is a vowel."""
    return re.sub(r"\d", "", p) in VOWELS


def syllabify(ph, n_syl):
    """Split a word's ARPAbet phones into n_syl groups, one vowel each; intervocalic consonants split onset-biased."""
    vidx = [i for i, p in enumerate(ph) if is_vowel(p)]
    vidx = (vidx + [vidx[-1]] * n_syl)[:n_syl] if len(vidx) < n_syl else vidx[:n_syl]
    groups, start = [], 0
    for k, v in enumerate(vidx):
        if k + 1 < len(vidx):
            nxt = vidx[k + 1]
            cons = nxt - v - 1
            cut = nxt if cons == 0 else v + 1 + (1 if cons >= 3 else 0)
            groups.append(ph[start:cut])
            start = cut
        else:
            groups.append(ph[start:])
    return groups


def midiname(n):
    """The note name of a MIDI number."""
    return ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"][n % 12] + str(
        n // 12 - 1
    )


def build_ds(song_key, prefix="", bpm=None):
    """Return the .ds segment (dict) for a song. prefix e.g. 'en/' for multilingual banks. Pitches are written
    as scored (no transposition); the renderer shifts f0 for the bank's register."""
    _title, tempo, words = SONGS[song_key]
    spb = 60.0 / (bpm or tempo)
    t, sylls = 0.0, []
    for word, groups in words:
        if word == "_":
            dur = sum(b for _, b in groups[0]) * spb
            sylls.append({"rest": True, "t0": t, "t1": t + dur})
            t += dur
            continue
        parts = syllabify(phones(word), len(groups))
        for gi, (ph, notes) in enumerate(zip(parts, groups)):
            nts, t0 = [], t
            for p, b in notes:
                nts.append((midi(p), t, t + b * spb))
                t += b * spb
            sylls.append(
                {"rest": False, "ph": ph, "notes": nts, "t0": t0, "t1": t, "word_start": gi == 0}
            )
    ONSET, CODA = 0.075, 0.09
    for s in sylls:
        if s["rest"]:
            continue
        vi = next(k for k, p in enumerate(s["ph"]) if is_vowel(p))
        s["on"], s["v"], s["co"] = s["ph"][:vi], s["ph"][vi], s["ph"][vi + 1 :]
        s["on_start"] = s["t0"] - min(ONSET * len(s["on"]), 0.4 * (s["t1"] - s["t0"]))
    for i, s in enumerate(sylls):
        if s["rest"]:
            continue
        nxt = sylls[i + 1] if i + 1 < len(sylls) else None
        s["end"] = s["t1"] if (nxt is None or nxt["rest"]) else nxt["on_start"]
    cursor, seq, word_counts = 0.0, [], []
    for s in sylls:
        if s["rest"]:
            if s["t1"] > cursor:
                seq.append(("SP", s["t1"] - cursor))
                cursor = s["t1"]
            continue
        if s["on_start"] > cursor + 1e-6:
            seq.append(("SP", s["on_start"] - cursor))
            cursor = s["on_start"]
        if s["word_start"]:
            word_counts.append(0)
        coda_d = min(CODA * len(s["co"]), 0.35 * (s["end"] - s["t0"]))
        for p in s["on"]:
            seq.append((p, (s["t0"] - s["on_start"]) / len(s["on"])))
            word_counts[-1] += 1
        seq.append((s["v"], max(s["end"] - coda_d - s["t0"], 0.05)))
        word_counts[-1] += 1
        for p in s["co"]:
            seq.append((p, coda_d / len(s["co"])))
            word_counts[-1] += 1
        cursor = s["end"]
    seq.append(("SP", 0.3))

    def tok(p):
        if p == "SP":
            return "SP"
        b = re.sub(r"\d", "", p)
        if b == "AH" and p.endswith("0"):
            return prefix + "ax"
        return prefix + (VOWELS.get(b) or CONS[b])

    ph_seq = [tok(p) for p, _ in seq]
    acc, prev, frames = 0.0, 0, []
    for _, d in seq:
        acc += d
        f = round(acc / FRAME)
        frames.append(f - prev)
        prev = f
    n_frames = prev
    m = np.full(n_frames, np.nan)
    for s in sylls:
        if s["rest"]:
            continue
        for mi, a, b in s["notes"]:
            m[round(a / FRAME) : round(b / FRAME)] = mi
    idx = np.arange(n_frames)
    ok = ~np.isnan(m)
    m = np.interp(idx, idx[ok], m[ok])
    k = np.hanning(7)
    k /= k.sum()  # ~35 ms glide between notes
    mp = np.convolve(np.pad(m, 3, mode="edge"), k, mode="valid")
    f0 = 440.0 * 2 ** ((mp - 69) / 12)
    nf = [(mi, a, b) for s in sylls if not s["rest"] for mi, a, b in s["notes"]]
    return {
        "offset": 0.0,
        "text": " ".join(w for w, _ in words if w != "_"),
        "ph_seq": " ".join(ph_seq),
        "ph_dur": " ".join(f"{f * FRAME:.6f}" for f in frames),
        "ph_num": " ".join(map(str, word_counts)),
        "note_seq": " ".join(midiname(mi) for mi, _, _ in nf),
        "note_dur": " ".join(f"{b - a:.6f}" for _, a, b in nf),
        "f0_seq": " ".join(f"{x:.1f}" for x in f0),
        "f0_timestep": f"{FRAME:.9f}",
        "score": [{"midi": mi, "t0": round(a, 4), "t1": round(b, 4)} for mi, a, b in nf],
    }


def load_bank(root):
    """Read a voicebank's config, phoneme map and languages."""
    with open(os.path.join(root, "dsconfig.yaml"), encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    pp = os.path.join(root, cfg["phonemes"])
    if pp.endswith(".json"):
        with open(pp) as fh:
            phmap = json.load(fh)
    else:
        with open(pp, encoding="utf-8") as fh:
            phmap = {line.strip(): i for i, line in enumerate(fh) if line.strip()}
    langs = {}
    if cfg.get("languages"):
        with open(os.path.join(root, cfg["languages"])) as fh:
            langs = json.load(fh)
    return cfg, phmap, langs


def make_session(path, providers):
    """An ONNX runtime session for one model file."""
    so = ort.SessionOptions()
    so.log_severity_level = 3
    return ort.InferenceSession(path, so, providers=list(providers))


def render(
    root,
    acoustic,
    speaker_emb,
    vocoder,
    ds,
    out_wav,
    transpose=0,
    steps=20,
    mel_scale=1.0,
    providers=("CPUExecutionProvider",),
    variance=None,
):
    """Synthesise one .ds segment to a WAV with a voicebank's ONNX models."""
    cfg, phmap, langs = load_bank(root)
    ph = ds["ph_seq"].split()
    frames = np.array([round(float(d) / FRAME) for d in ds["ph_dur"].split()], dtype=np.int64)
    n = int(frames.sum())
    f0 = np.array([float(x) for x in ds["f0_seq"].split()], dtype=np.float32)
    f0 = np.interp(np.arange(n), np.arange(len(f0)), f0).astype(np.float32) * 2 ** (
        transpose / 12.0
    )
    missing = sorted({p for p in ph if p not in phmap})
    ph = [p if p in phmap else "SP" for p in ph]
    sa = make_session(acoustic, providers)
    ins = {i.name: i for i in sa.get_inputs()}
    feed = {
        "tokens": np.array([[phmap[p] for p in ph]], dtype=np.int64),
        "durations": frames[None, :],
        "f0": f0[None, :],
    }
    if "languages" in ins:
        feed["languages"] = np.array(
            [[langs.get(p.split("/")[0], 0) if "/" in p else 0 for p in ph]], dtype=np.int64
        )
    for k in ("gender", "tension", "breathiness", "voicing", "energy"):
        if k in ins:
            feed[k] = np.zeros((1, n), dtype=np.float32)
    if "velocity" in ins:
        feed["velocity"] = np.ones((1, n), dtype=np.float32)
    e = np.fromfile(speaker_emb, dtype="<f4")
    feed["spk_embed"] = np.tile(e[None, None, :], (1, n, 1)).astype(np.float32)
    t_var = 0.0
    if variance:
        # Banks with a variance model were trained on predicted voicing/breathiness/tension; zeros are out of range.
        tv = time.time()
        vph = phmap
        if variance["phonemes"].endswith(".json"):
            with open(variance["phonemes"]) as fh:
                vph = json.load(fh)
        vtok = np.array([[vph.get(p, vph["SP"]) for p in ph]], dtype=np.int64)
        lin = make_session(variance["linguistic"], providers)
        lin_in = {i.name for i in lin.get_inputs()}
        lf = {"tokens": vtok, "ph_dur": frames[None, :]}
        if "languages" in lin_in:
            lf["languages"] = feed["languages"]
        enc, _ = lin.run(None, lf)
        vm = make_session(variance["model"], providers)
        {i.name for i in vm.get_inputs()}
        names = variance["predict"]  # order of the retake columns
        pitch = (69 + 12 * np.log2(f0 / 440.0)).astype(np.float32)[None, :]
        vf = {
            "encoder_out": enc,
            "ph_dur": frames[None, :],
            "pitch": pitch,
            "retake": np.ones((1, n, len(names)), dtype=bool),
            "spk_embed": np.tile(
                np.fromfile(variance["spk"], dtype="<f4")[None, None, :], (1, n, 1)
            ).astype(np.float32),
            "steps": np.array(variance.get("steps", 20), dtype=np.int64),
        }
        for nm in names:
            vf[nm] = np.zeros((1, n), dtype=np.float32)
        outs = vm.run(None, vf)
        for nm, arr in zip(names, outs):
            feed[nm] = arr.astype(np.float32)
        t_var = time.time() - tv
    if "depth" in ins:
        feed["depth"] = np.array(
            cfg.get("max_depth", 1.0),
            dtype=np.float32 if "float" in ins["depth"].type else np.int64,
        )
    if "steps" in ins:
        feed["steps"] = np.array(steps, dtype=np.int64)
    if "speedup" in ins:
        feed["speedup"] = np.array(max(1, 1000 // steps), dtype=np.int64)
    t0 = time.time()
    mel = sa.run(None, feed)[0]
    t1 = time.time()
    wav = make_session(vocoder, providers).run(
        None, {"mel": (mel * mel_scale).astype(np.float32), "f0": f0[None, :]}
    )[0][0]
    t2 = time.time()
    sf.write(out_wav, wav, SR)
    return {
        "missing": missing,
        "acoustic_s": round(t1 - t0, 2),
        "vocoder_s": round(t2 - t1, 2),
        "variance_s": round(t_var, 2),
        "total_s": round(t2 - t0 + t_var, 2),
        "audio_s": round(len(wav) / SR, 2),
    }


if __name__ == "__main__":
    song = sys.argv[1] if len(sys.argv) > 1 else "amazing_grace"
    print(
        json.dumps({k: v for k, v in build_ds(song, "en/").items() if k != "score"}, indent=1)[
            :1500
        ]
    )
