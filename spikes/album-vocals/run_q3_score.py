"""Q3 (score half): measure each ACE-Step cover against the score and the DiffSinger guide. Run in the eval venv.

Per try: share of notes within 50 cents (absolute, and octave-folded because a cover may re-pitch a register),
Whisper WER against the lyrics, and speaker-embedding drift (cosine distance) against the guide.
A try passes when notes >= 85% and WER <= 15%. The gate passes when >= 70% of tries pass.
"""

import glob
import json
import os
import sys

import evaluate as ev

S = os.environ["SCRATCH"]
os.environ.setdefault("WHISPER_DIR", f"{S}/whisper-medium.en")
ev.WHISPER_DIR = os.environ["WHISPER_DIR"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from songs import (
    SONGS,  # only the song keys: the eval venv has no cmudict, so scores come from the saved guide .ds
)

GUIDE = os.environ.get("GUIDE_DIR", f"{S}/out/guides")
COVER = os.environ.get("COVER_DIR", f"{S}/out/ace_cover")
GUIDE_TRANSPOSE = int(os.environ.get("GUIDE_TRANSPOSE", "0"))
rows = []
for key in SONGS:
    with open(f"{GUIDE}/{key}.ds") as fh:
        ds = json.load(fh)[0]
    score, text = ds["score"], ds["text"]
    g = f"{GUIDE}/{key}.wav"
    if os.path.exists(g):
        gm = ev.note_accuracy(g, score, GUIDE_TRANSPOSE)
        rows.append(
            {"song": key, "kind": "guide", "within50": gm["within50_abs"], **ev.wer(g, text)}
        )
    for w in sorted(glob.glob(f"{COVER}/{key}.s*.wav")):
        seed = int(w.split(".s")[-1].split(".")[0])
        # covers may shift the register by an octave or the timing by a fraction of a beat: report both views
        na = ev.note_accuracy(w, score, GUIDE_TRANSPOSE, search_offset=0.4)
        wr = ev.wer(w, text)
        r = {
            "song": key,
            "kind": "cover",
            "seed": seed,
            "within50_abs": na["within50_abs"],
            "within50_folded": na["within50_folded"],
            "shift_s": na["shift"],
            "median_abs_cents": na["median_abs_cents"],
            "wer": wr["wer"],
            "hyp": wr["hyp"],
            "drift": ev.speaker_drift(g, w) if os.path.exists(g) else None,
        }
        r["pass_abs"] = r["within50_abs"] >= 0.85 and r["wer"] <= 0.15
        r["pass_folded"] = r["within50_folded"] >= 0.85 and r["wer"] <= 0.15
        rows.append(r)
        print(
            json.dumps(
                {
                    k: r[k]
                    for k in (
                        "song",
                        "seed",
                        "within50_abs",
                        "within50_folded",
                        "wer",
                        "drift",
                        "pass_abs",
                    )
                }
            ),
            flush=True,
        )
covers = [r for r in rows if r["kind"] == "cover"]
summary = {
    "tries": len(covers),
    "pass_abs": sum(r["pass_abs"] for r in covers),
    "pass_folded": sum(r["pass_folded"] for r in covers),
}
if covers:
    summary["pass_rate_abs"] = summary["pass_abs"] / len(covers)
    summary["pass_rate_folded"] = summary["pass_folded"] / len(covers)
    summary["gate_passes_abs"] = summary["pass_rate_abs"] >= 0.70
with open(f"{S}/out/q3_results.json", "w") as fh:
    json.dump({"summary": summary, "rows": rows}, fh, indent=1)
print(json.dumps(summary))
