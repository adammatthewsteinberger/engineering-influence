#!/usr/bin/env bash
# Spike B: generate .ly + MusicXML from score.json, engrave with LilyPond (PDF, subprocess) and Verovio (SVG), verify.
# Usage: run.sh [outdir]   Needs: lilypond on PATH, a venv with `verovio pdfplumber` (VENV=path).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="${1:-${TMPDIR:-/tmp}/album-engraving-out}"
py="${VENV:-.venv}/bin/python"
python3 "$here/generate.py" "$out"
lilypond -o "$out/ly" "$out/amazing-grace.ly"
"$py" -I "$here/render_verovio.py" "$out/amazing-grace.musicxml" "$out/verovio.svg"
"$py" -I "$here/verify.py" "$out/ly.pdf" "$out/verovio.svg"
