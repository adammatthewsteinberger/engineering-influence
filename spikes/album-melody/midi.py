"""Render a song dir (lyrics/harmony/melody JSON) to a Type-1 MIDI file: vocal line (ooh program) + chord pad + bass.
Stdlib only. python midi.py RUN_DIR/SONG_ID out.mid"""
import json, struct, sys
from pathlib import Path
from checks import parse_pitch, chord_pcs, meter_beats, CHORD_RE, PC

PPQ = 480

def vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80); n >>= 7
    return bytes(reversed(out))

def track(events, name):
    events.sort(key=lambda e: (e[0], e[1] != 0x80))  # note-offs first at equal ticks
    data = b"\x00\xff\x03" + bytes([len(name)]) + name.encode()
    t = 0
    for tick, status, d1, d2 in events:
        data += vlq(tick - t) + bytes([status, d1] + ([d2] if status & 0xF0 not in (0xC0, 0xD0) else [])); t = tick
    data += b"\x00\xff\x2f\x00"
    return b"MTrk" + struct.pack(">I", len(data)) + data

def render(song_dir: Path, out: Path):
    har = json.loads((song_dir / "harmony.json").read_text()); mel = json.loads((song_dir / "melody.json").read_text())
    bpb, _ = meter_beats(har.get("meter", "4/4")); bpm = float(har["bpm"])
    voc, pad, bass = [], [], []
    voc.append((0, 0xC0, 54, 0)); pad.append((0, 0xC1, 89, 0)); bass.append((0, 0xC2, 33, 0))
    cursor = 0.0
    for sid in har["form"]:
        sec = har["sections"][sid]; bars = int(sec["bars"])
        for bi, entry in enumerate(sec["chords"]):
            syms = str(entry).replace("|", " ").split()
            for ci, s in enumerate(syms):
                pcs = chord_pcs(s)
                if not pcs: continue
                lo = cursor + bi * bpb + ci * bpb / len(syms); dur = bpb / len(syms)
                root = pcs[0]
                bass.append((int(lo * PPQ), 0x92, 36 + root, 80)); bass.append((int((lo + dur * 0.95) * PPQ), 0x82, 36 + root, 0))
                for pc in pcs:
                    p = 60 + ((pc - 0) % 12)
                    pad.append((int(lo * PPQ), 0x91, p, 45)); pad.append((int((lo + dur * 0.98) * PPQ), 0x81, p, 0))
        for n in mel.get("sections", {}).get(sid, {}).get("notes", []):
            try:
                p = parse_pitch(n[0]); st = float(n[1]); du = float(n[2])
            except Exception: continue
            if p is None: continue
            voc.append((int((cursor + st) * PPQ), 0x90, p, 96)); voc.append((int((cursor + st + du * 0.95) * PPQ), 0x80, p, 0))
        cursor += bars * bpb
    tempo = b"\x00\xff\x51\x03" + int(60_000_000 / bpm).to_bytes(3, "big") + b"\x00\xff\x2f\x00"
    tr0 = b"MTrk" + struct.pack(">I", len(tempo)) + tempo
    out.write_bytes(b"MThd" + struct.pack(">IHHH", 6, 1, 4, PPQ) + tr0 + track(voc, "vocal") + track(pad, "pad") + track(bass, "bass"))
    return cursor * 60 / bpm

if __name__ == "__main__":
    print(f"{render(Path(sys.argv[1]), Path(sys.argv[2])):.0f}s")
