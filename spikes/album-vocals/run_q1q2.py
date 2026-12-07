"""Q1 + Q2: sing the golden score with every voice of the four banks, with the bank's own vocoder and with an
OpenVPI vocoder, timing each render. Usage: SCRATCH=/path run_q1q2.py (ds venv renders; eval venv scores via subprocess)."""

import glob
import json
import math
import os
import subprocess
import time

import ds_render as d

S = os.environ["SCRATCH"]
OUT = f"{S}/out/q1q2"
os.makedirs(OUT, exist_ok=True)
VOC = {
    "openvpi_pc_2025.02": f"{S}/vocoders/ou/pc_nsf_hifigan_44.1k_hop512_128bin_2025.02/pc_nsf_hifigan_44.1k_hop512_128bin_2025.02.onnx",
    "openvpi_2024.02": f"{S}/vocoders/ou/nsf_hifigan_44.1k_hop512_128bin_2024.02/nsf_hifigan_44.1k_hop512_128bin_2024.02.onnx",
}
ch = f"{S}/banks/chiaki/x/Chiaki"
lem = glob.glob(f"{S}/banks/lem/x/*/lem_v2_5")[0]
hana = glob.glob(f"{S}/banks/hanami/x/Hoshino*")[0]
leo = glob.glob(f"{S}/banks/leona/x/LEONA*")[0]
LN10 = math.log(10)

BANKS = []
BANKS.append(
    {
        "bank": "chiaki",
        "voice": "chiaki",
        "root": ch,
        "prefix": "en/",
        "acoustic": f"{ch}/files/acoustic.onnx",
        "emb": f"{ch}/embeds/chiaki.emb",
        "transpose": 0,
        "own": ("chiaki_apache", f"{ch}/dsvocoder/chiaki_vocoder_2026.11.1.onnx", 1.0),
        "variance": {
            "linguistic": f"{ch}/files/linguistic-variance.onnx",
            "model": f"{ch}/files/variance.onnx",
            "phonemes": f"{ch}/files/phonemes-variance.json",
            "predict": ["breathiness", "tension"],
            "steps": 20,
            "spk": f"{ch}/dsvariance/embeds/chiaki.emb",
        },
        "alt": ["openvpi_pc_2025.02"],
    }
)
for v in ("Civet", "Phascogale", "Quoll"):
    BANKS.append(
        {
            "bank": "lem",
            "voice": v,
            "root": lem,
            "prefix": "en/",
            "acoustic": f"{lem}/acoustic_lem_25.onnx",
            "emb": f"{lem}/{v}.emb",
            "transpose": -12,
            "own": (
                "openvpi_pc_2025.02",
                VOC["openvpi_pc_2025.02"],
                1.0,
            ),  # the bank's dsconfig names this vocoder
            "variance": {
                "linguistic": f"{lem}/dsvariance/linguistic.onnx",
                "model": f"{lem}/dsvariance/pitch_variance_lem_25.variance.onnx",
                "phonemes": f"{lem}/phonemes.json",
                "predict": ["voicing", "tension"],
                "steps": 20,
                "spk": f"{lem}/dsvariance/{v}.emb",
            },
            "alt": [],
        }
    )
for v in ("Root", "Fragrance", "Nectar"):
    BANKS.append(
        {
            "bank": "hanami",
            "voice": v,
            "root": hana,
            "prefix": "",
            "acoustic": f"{hana}/dsmain/acoustic.onnx",
            "emb": f"{hana}/dsmain/embeds/acoustic/{v}.emb",
            "transpose": 0,
            "own": ("lottev_aidolgan", f"{hana}/dsvocoder/aidolgan.onnx", 1.0),
            "variance": None,
            "alt": ["openvpi_2024.02", "openvpi_pc_2025.02"],
        }
    )
for v in ("Core", "CatNip", "CatNap"):
    BANKS.append(
        {
            "bank": "leona",
            "voice": v,
            "root": leo,
            "prefix": "",
            "acoustic": f"{leo}/dsmain/acoustic.onnx",
            "emb": f"{leo}/dsmain/embeds/acoustic/acoustic_{v}.emb",
            "transpose": 0,
            "own": ("lottev_meowcoder", f"{leo}/dsvocoder/meowcoder.onnx", 1.0),
            "variance": None,
            "alt": ["openvpi_2024.02:ln10", "openvpi_2024.02", "openvpi_pc_2025.02:ln10"],
        }
    )


def score(wav, ds_path, transpose):
    """Score one render with evaluate.py in its own process."""
    py = f"{S}/venvs/eval/bin/python"
    env = dict(os.environ, WHISPER_DIR=f"{S}/whisper-medium.en")
    p = subprocess.run(
        [py, os.path.join(os.path.dirname(__file__), "evaluate.py"), wav, ds_path, str(transpose)],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    lines = [l for l in p.stdout.splitlines() if l.startswith("{")]
    return {**json.loads(lines[0]), **json.loads(lines[1])}


results = []
song = os.environ.get("SONG", "amazing_grace")
only = set(os.environ.get("ONLY", "").split(",")) - {""}
for b in BANKS:
    if only and b["bank"] not in only:
        continue
    ds = d.build_ds(song, b["prefix"])
    ds_path = f"{OUT}/{song}.{b['bank']}.ds"
    with open(ds_path, "w") as fh:
        json.dump([ds], fh)
    variants = [b["own"]]
    for a in b["alt"]:
        name, _, flag = a.partition(":")
        variants.append((a.replace(":", "_"), VOC[name], LN10 if flag == "ln10" else 1.0))
    for vname, vpath, mscale in variants:
        wav = f"{OUT}/{song}.{b['bank']}.{b['voice']}.{vname}.wav"
        t = time.time()
        r = d.render(
            b["root"],
            b["acoustic"],
            b["emb"],
            vpath,
            ds,
            wav,
            transpose=b["transpose"],
            steps=20,
            mel_scale=mscale,
            variance=b["variance"],
        )
        r["wall_s"] = round(time.time() - t, 2)
        r.update(score(wav, ds_path, b["transpose"]))
        r.update(bank=b["bank"], voice=b["voice"], vocoder=vname, song=song)
        results.append(r)
        print(
            json.dumps(
                {
                    k: r[k]
                    for k in (
                        "bank",
                        "voice",
                        "vocoder",
                        "wall_s",
                        "audio_s",
                        "within50_abs",
                        "wer",
                    )
                }
            ),
            flush=True,
        )
with open(f"{OUT}/results_{song}.json", "w") as fh:
    json.dump(results, fh, indent=1)
