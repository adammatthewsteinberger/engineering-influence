"""Spike A measurements: notes within 50 cents, Whisper WER, speaker-embedding drift. Run in the eval venv."""

import json
import os
import re
import sys

import jiwer
import librosa
import numpy as np

_whisper = None
_encoder = None


def load_audio(path, sr=22050):
    """Load an audio file as mono at the given rate."""
    y, _ = librosa.load(path, sr=sr, mono=True)
    return y, sr


def pitch_track(y, sr):
    """The fundamental-frequency track of a signal."""
    f0, voiced, _ = librosa.pyin(
        y,
        fmin=librosa.note_to_hz("C2"),
        fmax=librosa.note_to_hz("C7"),
        sr=sr,
        frame_length=2048,
        hop_length=256,
    )
    t = librosa.times_like(f0, sr=sr, hop_length=256)
    return t, f0, voiced


def note_accuracy(path, score, transpose=0, search_offset=0.0):
    """Per scored note: median voiced f0 in the middle 60% vs target. Returns (abs_frac, folded_frac, rows).
    search_offset: try global time shifts in [-s, s] (covers may drift by a beat fraction) and keep the best."""
    y, sr = load_audio(path)
    t, f0, voiced = pitch_track(y, sr)
    shifts = np.linspace(-search_offset, search_offset, 13) if search_offset else [0.0]
    best = None
    for sh in shifts:
        rows = []
        for n in score:
            a, b = n["t0"] + sh, n["t1"] + sh
            d = b - a
            m = (t >= a + 0.2 * d) & (t <= b - 0.2 * d) & voiced & ~np.isnan(f0)
            target = 440.0 * 2 ** ((n["midi"] + transpose - 69) / 12)
            if m.sum() < 3:
                rows.append({"midi": n["midi"], "cents": None, "folded": None})
                continue
            c = 1200 * np.log2(np.median(f0[m]) / target)
            fold = ((c + 600) % 1200) - 600
            rows.append({"midi": n["midi"], "cents": float(c), "folded": float(fold)})
        ok = sum(1 for r in rows if r["cents"] is not None and abs(r["cents"]) <= 50)
        if best is None or ok > best[0]:
            best = (ok, rows, sh)
    ok, rows, sh = best
    n = len(rows)
    okf = sum(1 for r in rows if r["folded"] is not None and abs(r["folded"]) <= 50)
    return {
        "within50_abs": ok / n,
        "within50_folded": okf / n,
        "shift": float(sh),
        "n_notes": n,
        "median_abs_cents": float(
            np.median([abs(r["cents"]) for r in rows if r["cents"] is not None] or [np.nan])
        ),
    }


def norm(s):
    """Lower-case a transcript and strip punctuation."""
    return re.sub(r"\s+", " ", re.sub(r"[^a-z' ]", " ", s.lower().replace("-", " "))).strip()


WHISPER_DIR = os.environ.get(
    "WHISPER_DIR", "medium.en"
)  # local snapshot of Systran/faster-whisper-medium.en


def wer(path, ref_text, model_name=None):
    """The word error rate of a transcription against the reference lyrics."""
    global _whisper
    if _whisper is None:
        from faster_whisper import WhisperModel

        _whisper = WhisperModel(model_name or WHISPER_DIR, device="cpu", compute_type="int8")
    segs, _ = _whisper.transcribe(
        path, language="en", beam_size=5, vad_filter=False, condition_on_previous_text=False
    )
    hyp = norm(" ".join(s.text for s in segs))
    return {"wer": float(jiwer.wer(norm(ref_text), hyp)), "hyp": hyp}


def speaker_drift(path_a, path_b):
    """How far the speaker embedding moves between two takes."""
    global _encoder
    from resemblyzer import VoiceEncoder, preprocess_wav

    if _encoder is None:
        _encoder = VoiceEncoder("cpu")
    ea = _encoder.embed_utterance(preprocess_wav(path_a))
    eb = _encoder.embed_utterance(preprocess_wav(path_b))
    return float(1 - np.dot(ea, eb) / (np.linalg.norm(ea) * np.linalg.norm(eb)))


if __name__ == "__main__":
    wav, dsfile = sys.argv[1], sys.argv[2]
    transpose = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    with open(dsfile) as fh:
        seg = json.load(fh)[0]
    print(json.dumps(note_accuracy(wav, seg["score"], transpose)))
    print(json.dumps(wer(wav, seg["text"])))
