"""Q3 (generate half): ACE-Step 1.5 cover mode over the DiffSinger guide takes, 10 songs x 3 seeds.

Run in the ace venv, with ACE_REPO/checkpoints pointing at the downloaded weights. Needs Metal (MPS), which the
Claude sandbox blocks; run it outside the sandbox. Resumable: existing outputs are skipped.
"""

import json
import os
import shutil
import sys
import time

S = os.environ["SCRATCH"]
ACE = f"{S}/ace"
sys.path.insert(0, ACE)
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
from acestep.handler import AceStepHandler
from acestep.inference import GenerationConfig, GenerationParams, generate_music

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from songs import SONGS

GUIDE = os.environ.get("GUIDE_DIR", f"{S}/out/guides")
OUT = os.environ.get("OUT_DIR", f"{S}/out/ace_cover")
os.makedirs(OUT, exist_ok=True)
SEEDS = [int(x) for x in os.environ.get("SEEDS", "11,22,33").split(",")]
STRENGTH = float(os.environ.get("COVER_STRENGTH", "0.8"))
CAPTION = os.environ.get(
    "CAPTION",
    "a cappella solo singer, clean close-mic studio vocal, no instruments, no backing vocals, no reverb",
)

h = AceStepHandler()
msg, ok = h.initialize_service(project_root=ACE, config_path="acestep-v15-turbo", device="auto")
print(msg, ok, flush=True)
if not ok:
    sys.exit(1)

log = []
only = set(os.environ.get("SONGS", "").split(",")) - {""}
for key, (title, bpm, words) in SONGS.items():
    if only and key not in only:
        continue
    lyrics = "[Verse]\n" + " ".join(w for w, _ in words if w != "_")
    for seed in SEEDS:
        dest = f"{OUT}/{key}.s{seed}.wav"
        if os.path.exists(dest):
            continue
        params = GenerationParams(
            task_type="cover",
            src_audio=f"{GUIDE}/{key}.wav",
            caption=CAPTION,
            lyrics=lyrics,
            vocal_language="en",
            audio_cover_strength=STRENGTH,
            inference_steps=8,
            seed=seed,
            thinking=False,
            duration=-1,
        )
        cfg = GenerationConfig(
            batch_size=1, audio_format="wav", use_random_seed=False, seeds=[seed]
        )
        t = time.time()
        res = generate_music(h, None, params, cfg, save_dir=f"{OUT}/raw")
        dt = time.time() - t
        if res.success and res.audios:
            shutil.copy(res.audios[0]["path"], dest)
        log.append(
            {
                "song": key,
                "seed": seed,
                "ok": bool(res.success),
                "wall_s": round(dt, 1),
                "error": res.error,
            }
        )
        print(json.dumps(log[-1]), flush=True)
with open(f"{OUT}/generate_log.json", "a") as fh:
    json.dump(log, fh, indent=1)
