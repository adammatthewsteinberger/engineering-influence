# Audiobooks

For a non-fiction book or a novel, `ei book create` makes the audiobook for you. After the book is built and passes,
the run reads it aloud on this machine, with no cloud service and no model call, and leaves the audio beside the book. There is no extra command. A
run that cannot make the audio (the narrator is not set up yet) still makes the book, and says exactly what to install
or download. `--no-audiobook` leaves the phase out. A screenplay or an album has no audiobook phase.

```bash
ei book create --kind nonfiction "how to keep bees" --budget-usd 5 --out ./bees --profile author.toml
```

Before anything is spent it prints one line, so you know what will happen:

```text
audiobook: Kokoro (ONNX), voice am_michael, models in /Users/you/.cache/engineering-influence/kokoro
audiobook: skipped, the kokoro-onnx package is not installed (uv sync --extra audiobook, ...); kokoro-v1.0.onnx and voices-v1.0.bin are missing from ... : download ...
```

## Set it up once

The narrator is Kokoro-82M (Apache-2.0 weights) run through ONNX Runtime, on the CPU or the GPU it finds. It needs two
things, and neither is fetched for you:

1. **The package.** `uv sync --extra audiobook` (or `pip install 'engineering-influence[audiobook]'`). It brings
   `kokoro-onnx` and a bundled `ffmpeg` (`imageio-ffmpeg`). An `ffmpeg` on the PATH is used when the bundled one is not
   there.
2. **Two model files**, `kokoro-v1.0.onnx` and `voices-v1.0.bin`, in one folder. Download them from
   <https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0> into
   `~/.cache/engineering-influence/kokoro/`, or into any folder and point `EI_NARRATOR_MODELS` at it. `ei` never
   downloads model files itself, so nothing leaves your machine without you asking.

When either is missing the run is **not** failed. The audiobook phase records one `AUDIOBOOK_NARRATOR_UNAVAILABLE`
issue (non-blocking, so the exit code is unchanged) whose text is the exact fix above, writes the ACX text files, and the
book is complete. Narrate it later without writing it again, with one chapter per file in `DIR`:

```bash
ei book create --kind nonfiction --mode audiobook "how to keep bees" --source DIR \
  --budget-usd 1 --out ./bees-audio --profile author.toml
```

`--kind`, the idea, `--budget-usd`, `--out` and the author profile are needed as for any run. `--source` is needed in
practice: an audiobook run without it is accepted, then stops at its first stage with `STAGE_INPUT_MISSING`, because
there is no chapter to read.

| Setting | Meaning |
|---|---|
| `EI_NARRATOR` | unset, `auto` or `kokoro-onnx`: Kokoro through ONNX Runtime (above). `kokoro`: the same model through mlx-audio (the `audio` extra, Apple Silicon only). `none`, `off`, `false`, `0` or `no`: no audiobook. Any other name is refused with `NARRATOR_UNAVAILABLE` |
| `EI_NARRATOR_MODELS` | the folder with the two model files (default `~/.cache/engineering-influence/kokoro`) |
| `EI_NARRATOR_VOICE` | the voice (default `am_michael` for ONNX, `af_heart` for `kokoro`) |
| `EI_NARRATOR_SPEED` | the reading speed of the ONNX narrator, default `0.97`; the `kokoro` (mlx-audio) narrator does not read it. A value that is not a number is refused with `NARRATOR_UNAVAILABLE` |
| `EI_NARRATOR_PRONUNCIATIONS` | a TOML file of respellings, below |
| `EI_AUDIOBOOK_GROUP_MINUTES` | group short chapters into one MP3 of up to this many minutes, below |

## What a run leaves

Everything goes under `run/` in the output folder, with the same names it has in the run:

| File | What it is |
|---|---|
| `run/audiobook/chapters/NN-title.mp3` | one retail MP3 per chapter (or per group), 44.1 kHz mono, 192 kbps, levelled to about -20 LUFS with true peaks under -3.5 dB, tagged, with the cover attached. Opening and closing credits are files of their own |
| `run/audiobook/retail-sample.mp3` | the retail sample (the first 300 words of chapter 1) |
| `run/audiobook/<title>.m4b` | the whole book as one chaptered M4B (mono AAC, 64 kbps, a chapter mark for each title, the cover attached). Made only when every chapter was narrated, so a gap is never mistaken for a chapter |
| `run/acx/audio/*.wav`, `run/narration/*.wav` | the levelled audio the files are made from |
| `run/acx/*.txt`, `run/acx/cover.jpg`, `run/acx-export.json` | the ACX text for each part, the square cover and the manifest (below) |
| `run/narration.json`, `run/audiobook-report.json` | how each chapter came out, and the audiobook phase's report |
| `run/quality-report.json` | the book's quality report, with an `audiobook` block merged in when the export is written |

**It resumes.** Each chapter's audio and each output file is stored in the run as soon as it is made. A run that is
killed and continued with `--resume` narrates only the chapters not done and encodes only the files not stored.

**It narrates once.** The ACX stage and the narration stage share one set of chapter audio, so a book is not read twice.

**It never fails the book.** A chapter the audio gate refuses (silence for more than two seconds, a pace outside 90 to
220 words a minute, samples that are not numbers) is not kept and is reported as `NARRATION_REJECTED`. A narrator that
fails on a chapter is `NARRATION_FAILED`. A file ffmpeg cannot make, or an ffmpeg that is missing, is
`AUDIOBOOK_PACKAGE_FAILED` with the reason. All are non-blocking issues printed at the end of the run; the book is
still written and the exit code is the book's: a narrator that is not ready, a chapter that is refused and a file that
cannot be encoded do not fail the run.

## Reading it so it sounds right

Text goes through a speech normalizer before it reaches the voice, so the narrator says what a person would:

- a heading `Chapter 3: Water` is read `Chapter 3. Water.`, so the voice stops after the number; callout tags are dropped;
- acronyms are spelled letter by letter (`CEO` is "C E O"), a few are said as words, and a shouted word (`CHAIRMAN`) is
  read as a word;
- number ranges are read "to" (`10-20`), `%` is "percent", abbreviations (`Dr.`, `e.g.`) and units are spoken out;
- scripture references are read as a person reads them (`1 John 2:2` is "First John 2, verse 2");
- tables are read row by row with their headers, list items are sentences, and fenced code and rules are skipped.

**Pronunciations.** A name the voice gets wrong is fixed once, for every book, in a TOML file named by
`EI_NARRATOR_PRONUNCIATIONS`:

```toml
[pronunciations]
Kokoro = "ko ko ro"
```

Respellings apply to whole words, ignore case, and win over every other rule. A file that is missing or is not a table
of text to text stops the run before anything is spent, with `PRONUNCIATIONS_INVALID`.

**Grouping for ACX.** ACX takes files of up to 120 minutes, and a book of hundreds of very short chapters is awkward as
hundreds of files. With `EI_AUDIOBOOK_GROUP_MINUTES=90`, consecutive chapters are packed into one MP3 of up to 90
minutes (named `NN-first-title-and-K-more.mp3`). Credits always stand alone, a chapter longer than the limit is its own
file, and with the default of `0` every chapter is a file. The M4B keeps a chapter mark for every chapter either way.

## For Audible (ACX): text and audio for each part

The `audiobook` stage writes the four parts ACX asks for, each as text and as audio:

| ACX upload | Text | Audio |
|---|---|---|
| Opening credits | `acx/opening-credits.txt` | `acx/audio/opening-credits.wav` |
| Chapters (one per chapter) | `acx/chapter_NN.txt` | `acx/audio/chapter_NN.wav` |
| Closing credits | `acx/closing-credits.txt` | `acx/audio/closing-credits.wav` |
| Retail sample (first 300 words of chapter 1) | `acx/retail-sample.txt` | `acx/audio/retail-sample.wav` |

`acx-export.json` records each part's outcome. When a narrator reads the book, the opening credits say so, in the
listener's first seconds: the audio is made by a synthetic voice.

**Virtual Voice is not assumed.** Amazon's Virtual Voice is available only after you apply for access inside ACX. The
text files are the script for it, to paste into ACX if access is granted. Nothing here assumes you have that access.

**Check ACX's terms first.** ACX prohibits unauthorized text-to-speech. This pipeline does not upload anything, and the
audio it writes is for your review. Read ACX's current terms on synthetic narration, and its upload format, before you
upload any of it. The credit wording and the sample length are drafts: ACX's own credit and sample rules are not checked
here.

A part whose audio the gate refuses is reported as `ACX_AUDIO_REJECTED`, and one whose narrator fails as
`ACX_AUDIO_FAILED`. Both are reported without stopping the run, and a chapter with no speakable words is reported as
`ACX_EMPTY_CHAPTER`.

### Cover art for ACX

ACX asks for a square cover, 2400 by 2400 pixels, in RGB, as JPEG, PNG or TIFF at 72 dpi or more, with the title and
the author's name on it and no price or store logo. Check ACX's current rules before you upload.

The `audiobook` stage makes `acx/cover.jpg` from the ebook cover the build stage made (`book/<slug>-ebook.jpg`). A
portrait cover is scaled to the full height of the square and centred, so its title and author are kept whole. The
square around it is the same cover, enlarged, blurred and dimmed. Nothing is cropped. The file is an RGB JPEG at
2400 by 2400 pixels, tagged 300 dpi, and `acx-export.json` records it under `cover`. The same cover is attached to the
MP3s and the M4B.

A run that only narrates a finished manuscript has no build and so no ebook cover. It reports `ACX_COVER_MISSING`
without stopping, and the author supplies the art. The cover is not checked against ACX's own review, which is
subjective: look at it before you upload.

## For other stores: a locally narrated audiobook

The `narration` stage reads each chapter and packages the result as above. The manifest, `narration.json`, carries an
AI-narration disclosure. Store listings for these audiobooks must carry the same disclosure, which this release does
not yet add to the listing.

Do not upload the narrated audiobook to Audible. Google Play Books, Kobo and Spotify accept disclosed AI narration;
confirm each store's current rule before you upload.

The narration stage also refuses a chapter with no speakable text (`AUDIO_NO_TEXT`) or a narrator that changes its
sample rate mid-chapter (`AUDIO_RATE_CHANGED`); both are reported without stopping the run.

## Novels as well as non-fiction

The audiobook phase closes the plan of a novel as it closes a non-fiction one: after `build`, a novel run has the
`audiobook` stage (the ACX text, audio and cover) and then `narration`. Both cost no model call, and are left out when a
run runs out of money. The chapters are read from the assembled manuscript, and a novel keeps the dashes its prose has,
so a spoken dash is a pause the narrator takes as written.

A finished novel can be narrated on its own, without writing it again: `ei book create --kind novel --mode audiobook
IDEA --source DIR --budget-usd N --out DIR --profile FILE`, with one chapter per file. A screenplay or an album is
refused in audiobook mode (`RUN_KIND_UNSUPPORTED`): a screenplay is not read aloud as one voice, and an album has no
chapters to read.

## What has not been listened to

ADR 0014 asked for a listening test before an engine shipped; it has not been run, and the maintainer chose to ship the
engine first. The speech normalizer's rules were proven on one author's books, and the pronunciation list that author
keeps is not part of this release: add your own names to `EI_NARRATOR_PRONUNCIATIONS`. Listen to a chapter and the
sample before you publish any of it.
