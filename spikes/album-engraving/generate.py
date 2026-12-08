"""Write LilyPond and MusicXML 4.0 lead sheets from score.json (pure code, no engraver imported)."""
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

LY_DUR = {1: "8", 2: "4", 4: "2", 6: "2."}
XML_TYPE = {1: ("eighth", 0), 2: ("quarter", 0), 4: ("half", 0), 6: ("half", 1)}
KINDS = {"": ("major", ""), "m": ("minor", "m"), "7": ("dominant", "7"), "m7": ("minor-seventh", "m7")}
LY_KIND = {"": "", "m": ":m", "7": ":7", "m7": ":m7"}


def parse_chord(sym):
    m = re.fullmatch(r"([A-G])(m7|m|7)?(?:/([A-G]))?", sym)
    return m.group(1), m.group(2) or "", m.group(3)


def ly_pitch(p):
    step, octave = p[0].lower(), int(p[1:])
    return step + ("'" * (octave - 3) if octave >= 3 else "," * (3 - octave))


def bars(score):
    """Yield (measure dict, is_pickup) in written order, endings last."""
    yield score["pickup"], True
    yield from ((m, False) for m in score["measures"])
    yield from ((e, False) for e in score["endings"])


def ly_chords(m, total):
    out, cs = [], m["chords"]
    for i, (at, sym) in enumerate(cs):
        end = cs[i + 1][0] if i + 1 < len(cs) else total
        root, kind, bass = parse_chord(sym)
        out.append(f"{root.lower()}{LY_DUR[end - at]}{LY_KIND[kind]}" + (f"/{bass.lower()}" if bass else ""))
    return " ".join(out)


def to_ly(score):
    total = score["beats"] * score["divisions"]
    notes = lambda m: " ".join(ly_pitch(n["p"]) + LY_DUR[n["d"]] for n in m["notes"])
    body = " |\n    ".join(notes(m) for m in score["measures"])
    e1, e2 = (notes(e) for e in score["endings"])
    ch = " |\n    ".join(ly_chords(m, total) for m in score["measures"])
    c1, c2 = (ly_chords(e, total) for e in score["endings"])

    def lyr(v):
        toks = []
        for m, _ in bars(score):
            for n in m["notes"]:
                lv = n["l"][v]
                if "t" not in lv:
                    continue
                t = lv["t"]
                toks.append(f'"{t}"' if not t.isalpha() else t)
                if lv["s"] in ("begin", "middle"):
                    toks.append("--")
                if lv.get("x") == "start":
                    toks.append("__")
        return " ".join(toks).replace("-- --", "--")

    lyrics = "\n".join(
        f'    \\new Lyrics \\lyricsto "melody" {{ \\set stanza = "{v}." {lyr(v)} }}' for v in score["verses"])
    return f'''\\version "2.24.0"
\\header {{ title = "{score['title']}" subtitle = "{score['tune']}" tagline = ##f }}
\\score {{
  <<
    \\new ChordNames {{ \\chordmode {{
      s4 |
      \\repeat volta 2 {{ {ch} }}
      \\alternative {{ {{ {c1} }} {{ {c2} }} }}
    }} }}
    \\new Staff {{ \\new Voice = "melody" {{
      \\key g \\major \\time {score['beats']}/{score['beat_type']} \\partial 4
      {ly_pitch(score['pickup']['notes'][0]['p'])}{LY_DUR[score['pickup']['notes'][0]['d']]} |
      \\repeat volta 2 {{
    {body} }}
      \\alternative {{ {{ {e1} }} {{ {e2} \\bar "|." }} }}
    }} }}
{lyrics}
  >>
  \\layout {{ }}
}}
'''


def xml_note(n, verses, first_in_bar):
    step, octave = n["p"][0], n["p"][1:]
    typ, dots = XML_TYPE[n["d"]]
    lyr = ""
    for v in verses:
        lv = n["l"][v]
        inner = ""
        if "t" in lv:
            inner += f"<syllabic>{lv['s']}</syllabic><text>{escape(lv['t'])}</text>"
        if lv.get("x"):
            inner += f'<extend type="{lv["x"]}"/>'
        lyr += f'<lyric number="{v}">{inner}</lyric>'
    return (f"<note><pitch><step>{step}</step><octave>{octave}</octave></pitch><duration>{n['d']}</duration>"
            f"<type>{typ}</type>{'<dot/>' * dots}{lyr}</note>")


def xml_harmony(at, sym, divisions):
    root, kind, bass = parse_chord(sym)
    k, txt = KINDS[kind]
    off = f"<offset>{at}</offset>" if at else ""
    b = f"<bass><bass-step>{bass}</bass-step></bass>" if bass else ""
    return f'<harmony><root><root-step>{root}</root-step></root><kind text="{txt}">{k}</kind>{b}{off}</harmony>'


def to_musicxml(score):
    d, vs = score["divisions"], score["verses"]
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" '
           '"http://www.musicxml.org/dtds/partwise.dtd">',
           '<score-partwise version="4.0">',
           f"<work><work-title>{escape(score['title'])}</work-title></work>",
           f"<movement-title>{escape(score['title'])}</movement-title>",
           f'<credit page="1"><credit-type>title</credit-type><credit-words>{escape(score["title"])}</credit-words></credit>',
           f'<credit page="1"><credit-type>subtitle</credit-type><credit-words>{escape(score["tune"])}</credit-words></credit>',
           '<identification><creator type="composer">Traditional</creator></identification>',
           '<part-list><score-part id="P1"><part-name>Melody</part-name></score-part></part-list>',
           '<part id="P1">']
    attrs = (f"<attributes><divisions>{d}</divisions><key><fifths>1</fifths></key>"
             f"<time><beats>{score['beats']}</beats><beat-type>{score['beat_type']}</beat-type></time>"
             '<clef><sign>G</sign><line>2</line></clef></attributes>')
    n_meas = 0
    for i, (m, pickup) in enumerate(bars(score)):
        is_end = "number" in m
        if pickup:
            out.append('<measure number="0" implicit="yes">' + attrs)
        else:
            n_meas += 1
            num = n_meas
            out.append(f'<measure number="{num}">' + (attrs if False else ""))
            left = ""
            if num == 1:
                left += '<barline location="left"><bar-style>heavy-light</bar-style><repeat direction="forward"/></barline>'
            if is_end:
                left += (f'<barline location="left"><ending number="{m["number"]}" type="start"/></barline>')
            out.append(left)
        for at, sym in m.get("chords", []):
            if at == 0:
                out.append(xml_harmony(0, sym, d))
        # mid-measure chords: emitted before the note at that offset
        pos = 0
        for n in m["notes"]:
            for at, sym in m.get("chords", []):
                if at == pos and at != 0:
                    out.append(xml_harmony(0, sym, d))
            out.append(xml_note(n, vs, pos == 0))
            pos += n["d"]
        if is_end and m["number"] == "1":
            out.append('<barline location="right"><ending number="1" type="stop"/><repeat direction="backward"/></barline>')
        elif is_end:
            out.append('<barline location="right"><bar-style>light-heavy</bar-style>'
                       '<ending number="2" type="discontinue"/></barline>')
        out.append("</measure>")
    out.append("</part></score-partwise>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    here = Path(__file__).parent
    outdir = Path(sys.argv[1])
    outdir.mkdir(parents=True, exist_ok=True)
    s = json.loads((here / "score.json").read_text(encoding="utf-8"))
    (outdir / "amazing-grace.ly").write_text(to_ly(s), encoding="utf-8")
    (outdir / "amazing-grace.musicxml").write_text(to_musicxml(s), encoding="utf-8")
    print("wrote", outdir)
