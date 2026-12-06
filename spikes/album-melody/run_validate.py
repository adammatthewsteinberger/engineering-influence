"""python run_validate.py RUN_DIR -> writes RUN_DIR/_report.json and prints a summary."""
import json, sys, collections
from pathlib import Path
from checks import load_song, validate, passes, failed_checks

songs = {s["id"]: s for s in json.load(open(Path(__file__).parent / "data/songs.json"))}
run = Path(sys.argv[1]); out = {}
for sid, spec in songs.items():
    d = run / sid
    if not d.exists():
        continue
    try:
        res = validate(load_song(d), spec["voice"])
    except Exception as e:  # noqa: BLE001
        res = {"blocking": {"schema": [f"unreadable file: {e!r}"]}, "warnings": [], "seconds": None}
    res["pass"] = passes(res); res["failed"] = failed_checks(res); res["genre"] = spec["genre"]
    out[sid] = res
json.dump(out, open(run / "_report.json", "w"), indent=1)
by = collections.defaultdict(lambda: [0, 0]); fails = collections.Counter()
for sid, r in out.items():
    by[r["genre"]][1] += 1; by[r["genre"]][0] += r["pass"]
    for f in r["failed"]: fails[f] += 1
for g, (p, n) in by.items(): print(f"{g:14s} {p}/{n}")
print("TOTAL", sum(r['pass'] for r in out.values()), "/", len(out)); print("failing checks:", dict(fails))
