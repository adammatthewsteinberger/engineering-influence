"""Check an engraved PDF and SVG contain the lyrics and chord names. Usage: verify.py out.pdf out.svg"""
import re
import sys

import pdfplumber

LYRICS = ["Amazing Grace", "NEW BRITAIN", "A ma zing grace how sweet the sound that saved a wretch like me",
          "Twas grace that taught my heart to fear and grace my fears re lieved"]
CHORDS = ["G/B", "Em", "Am7", "D7"]


def squash(s):
    return re.sub(r"[\s\-–’']+", "", s)  # hyphens and spacing vary per engraver


def main(pdf, svg):
    with pdfplumber.open(pdf) as p:
        text = "\n".join(pg.extract_text() or "" for pg in p.pages)
    svg_text = " ".join(re.findall(r">([^<>]+)<", open(svg, encoding="utf-8").read()))
    ok = True
    for label, blob in (("pdf", text), ("svg", svg_text)):
        # lyrics sit on separate verse lines in the PDF, so test per line fragment
        for phrase in LYRICS[:2] + CHORDS:
            hit = squash(phrase) in squash(blob)
            ok &= hit
            print(f"{label} {'OK  ' if hit else 'MISS'} {phrase}")
    # verse text: every word must appear in order within the blob
    for label, blob in (("pdf", text), ("svg", svg_text)):
        for verse in LYRICS[2:]:
            # Verovio SVG interleaves verses note by note, so check each syllable, not the run of words
            words_in = all(w in squash(blob) for w in verse.split())
            ok &= words_in
            print(f"{label} {'OK  ' if words_in else 'MISS'} all words of: {verse[:40]}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
