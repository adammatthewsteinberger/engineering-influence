"""Q3 prep: render the 10 guide takes with Hanami 'Root' + OpenVPI PC-NSF-HiFiGAN, timing each song."""

import glob
import json
import os
import time

import ds_render as d
from songs import SONGS

S = os.environ["SCRATCH"]
os.makedirs(f"{S}/out/guides", exist_ok=True)
root = glob.glob(f"{S}/banks/hanami/x/Hoshino*")[0]
voc = f"{S}/vocoders/ou/pc_nsf_hifigan_44.1k_hop512_128bin_2025.02/pc_nsf_hifigan_44.1k_hop512_128bin_2025.02.onnx"
log = {}
for key in SONGS:
    ds = d.build_ds(key, "")
    with open(f"{S}/out/guides/{key}.ds", "w") as fh:
        json.dump([ds], fh)
    t = time.time()
    r = d.render(
        root,
        f"{root}/dsmain/acoustic.onnx",
        f"{root}/dsmain/embeds/acoustic/Root.emb",
        voc,
        ds,
        f"{S}/out/guides/{key}.wav",
        steps=20,
    )
    r["wall_s"] = round(time.time() - t, 2)
    log[key] = r
    print(key, r, flush=True)
with open(f"{S}/out/guides/timing.json", "w") as fh:
    json.dump(log, fh, indent=1)
