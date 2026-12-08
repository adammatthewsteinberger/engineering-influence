"""Descriptive melody stats (not gating): mean |interval|, step share, repeated-note share, chorus-minus-verse mean pitch."""
import json, sys, statistics as st
from pathlib import Path
from checks import parse_pitch
run = Path(sys.argv[1]); rows = []
for d in sorted(p for p in run.iterdir() if p.is_dir()):
    m = json.loads((d / "melody.json").read_text())["sections"]; iv = []; means = {}
    for sid, s in m.items():
        ps = [parse_pitch(n[0]) for n in sorted(s["notes"], key=lambda n: n[1])]
        iv += [abs(b - a) for a, b in zip(ps, ps[1:])]; means[sid] = st.mean(ps)
    ch = [v for k, v in means.items() if k.startswith("chorus")]; vs = [v for k, v in means.items() if k.startswith("verse")]
    rows.append((d.name, round(st.mean(iv), 2), round(sum(i <= 2 for i in iv) / len(iv), 2), round(sum(i == 0 for i in iv) / len(iv), 2),
                 round((st.mean(ch) - st.mean(vs)), 1) if ch and vs else None, max(iv)))
print("song mean|int| step<=2 repeat chorus-verse maxleap")
for r in rows: print(*r)
print("MEAN", [round(st.mean(r[i] for r in rows if r[i] is not None), 2) for i in (1, 2, 3, 4, 5)])
