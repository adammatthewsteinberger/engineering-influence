# Spike B: which engraver draws the lead sheet?

Status: run 2026-12-06 (throwaway; results below)

**What shipped (2026-12-07).** LilyPond makes both the PDF and the first-page SVG preview (`infrastructure/engraving/lilypond_engraver.py` runs it twice, once with `-dbackend=svg`). Verovio is not used: the package has no `verovio` dependency and no `music` extra. The recommendation below is kept as the spike wrote it.

**Question.** Which of LilyPond 2.24, LilyPond 2.26 and Verovio handles each feature a lead sheet needs, and how is each installed on Debian stable and on arm64 Linux?

**Method.** Hand-build one lead sheet in each, with chord names, syllable hyphens and extenders, multiple verses, and
repeats with endings. Record a feature-by-engraver table and the install steps. LilyPond is run as a subprocess only (ADR 0020).

**Pass bar.** One engraver produces a correct PDF and one produces an SVG preview, both from the same score data.

## Results

**Verdict: pass.** LilyPond makes the PDF and Verovio makes the SVG preview, both from one `score.json`. No `.ly` came from
`musicxml2ly`. Run `spikes/album-engraving/run.sh` to repeat it; it exits 0 only if the lyrics and chord names are
found in both outputs.

**Recommendation.** Use LilyPond (subprocess only, ADR 0020) for print PDFs, and Verovio (the LGPL wheel the ADR already
allows) for SVG previews. Write the `.ly` for the 2.24 floor, because the same file also built on 2.26.

### What was built

- `score.json`: Amazing Grace / New Britain (public domain), G major, 3/4, pickup bar, two verses, chord symbols
  (`G/B`, `Em`, `Am7`, `D7`), one repeat with first and second endings, a hyphenated word (`re-lieved`), and
  extenders (`me __`, `lieved __`).
- `generate.py`: pure code, `score.json` to `.ly` and MusicXML 4.0 (this matches the score-first design). Deviation from the
  brief: the two files are generated from the one JSON, not typed by hand, so "same score data" is literally true.
- `render_verovio.py` (MusicXML to SVG), `verify.py` (pdfplumber and SVG text check), `run.sh` (all of it).
- Checked: PDF text and SVG text contain every chord name, both titles, and every lyric syllable. I also looked at the
  PNG of each. The MusicXML was well-formed (`xmllint`) but not validated against the XSD (no network for it).

### Feature by engraver

| Feature | LilyPond 2.24.4 (Debian 13 arm64, tested) | LilyPond 2.26.0 (macOS arm64, tested) | Verovio 6.4.1 (macOS and Debian arm64 wheel, tested) |
| --- | --- | --- | --- |
| Chord names | Yes. `ChordNames`; `G/B`, `Em`, `Am7`, `D7` correct, and the `7` prints raised | Same output | Yes, from `<harmony>`; mid-bar change placed right. Plain text, `7` is not raised |
| Syllable hyphens | Yes | Yes | Yes. Words under an eighth-note pair crowd (`a wretch like`) |
| Extenders (melisma) | Yes, but drawn as a short underscore; it does not carry into the volta endings | Same | Drawn, but the continuation lands as a bare line under the endings on the next system |
| Multiple verses | Yes; `1.` and `2.` stanza numbers print | Same | Yes; stanza numbers are not printed (not tried: a `<text>` verse label) |
| Repeat with endings | Yes; `1.` `2.` brackets, repeat barlines | Same | Yes; brackets labelled `1` `2` |
| Pickup bar | Yes (`\partial 4`) | Same | Yes (`implicit="yes"`) |
| Title and subtitle | Yes (`\header`) | Same | Only from `<credit>` elements; with any credit present, `<work-title>` is ignored |
| PDF out | Native | Native | None. Convert the SVG (`rsvg-convert` works) |
| SVG out | Possible (`-dbackend=svg`), not tried | Not tried | Native |
| Text extractable from output | PDF yes, but note numbers and clefs come out as `(cid:N)` and `saved a wretch` can lose a space | Same | SVG `<text>` yes; lyrics come note by note, interleaved across verses, so test syllables, not verse runs |
| Same `.ly` source | Built clean | Built clean (`\version "2.24.0"` accepted) | n/a |

### Install steps

- **macOS arm64:** `brew install lilypond` installs 2.26.0 (450 files, 30.8 MB). On this Mac it also installed `python@3.15` (79.7 MB) as a
  dependency. 2.24 has no Homebrew formula. Verovio: `pip install verovio` (6.4.1 wheel, imports as `verovio.toolkit()`); there
  is also a `verovio` Homebrew formula (a CLI, not used).
- **Debian stable (13, trixie) and arm64 Linux:** tested in `debian:stable` on aarch64 under Docker.
  `apt-get install --no-install-recommends lilypond` gives 2.24.4-5 (`/usr/share/lilypond` is 9.6 MB). `verovio` is not in apt;
  `python3 -m venv` plus `pip install verovio pdfplumber` pulled a working aarch64 wheel. The full `run.sh` passed there.
- **Not tested:** LilyPond 2.26 on Linux (it needs the upstream tarball or a newer distro), and Debian oldstable.
- Sandboxed runs needed `UV_CACHE_DIR` set and a writable fontconfig cache; LilyPond printed fontconfig cache warnings and still succeeded.

### Notes for the design

- The score JSON drives both writers, so adding a feature means touching `to_ly` and `to_musicxml`; keep the two in one module and test them
  against each other with this same text check.
- Verovio is only a preview: its extender and lyric-only note handling is the weakest part. Do not use it for the print PDF.
- Fit with the design spec: it plans `LilyPondSource` and `MusicXmlWriter` as pure writers, `verovio` in the `music` extra, and `lilypond` in the `worker-music` image. This spike agrees: Debian `apt` gives 2.24.4 and the `.ly` is 2.24-safe. Add `music` extra and image checks for `verovio` as a pip wheel on arm64.
