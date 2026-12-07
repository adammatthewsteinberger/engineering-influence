# The worker image and the TeX toolchain

**BLUF:** There are three images. The slim `runtime` image runs the API and the worker. The `worker-tex` image adds
the TeX toolchain a book's last stage, `build`, needs to make the PDF and EPUB. The `worker-music` image adds the
programs an album's stages run, for `ei book create` run inside it: a worker never receives an album run. A slim worker
still writes every chapter; only `build` fails, naming the missing tool, and what the earlier stages wrote stays in the run.

## A kitchen with no oven

> **Daniel:** I started the stack, a run went through every writing stage, and then it failed at `build`.
> Everything before it looked fine. What did I do wrong?
>
> **Professor Feynman:** Imagine a kitchen that can chop, mix and season, but has no oven. What can it make?
>
> **Daniel:** Everything up to the baking. And then it stops.
>
> **Professor Feynman:** That is the slim worker. It does every writing stage. The `build` stage typesets the book
> with LaTeX and packs an EPUB, which needs the tools in the TeX image. Without them it fails with `BUILD_FAILED`
> and names the missing tool, and the earlier work stays in the run.
>
> **Daniel:** So I lose nothing, I just cannot finish.
>
> **Professor Feynman:** You lose nothing you wrote: every chapter is stored with the run. But a failed run is
> final, so you cannot run `build` again on it. Start a new run on the `worker-tex` image, or build the exported
> files with `ei book build`. One limit: the TeX image is about 2.9 GB, and only a short test book has been built
> in it. A full-length book has not.
>
> **Daniel:** Slim for writing, TeX for building, and a failed build does not cost me the chapters.


The `Dockerfile` has three images, and `docker build` without a target makes the slim one.

| Target | Command | Size (measured once, not in CI) | For |
|---|---|---|---|
| `runtime` (default) | `docker build -t engineering-influence:local .` | about 1.2 GB | the API and the worker, as `examples/docker-compose.yml` runs them. It adds `procps`, which provides `ps`: the worker measures each tool's memory with it, and the slim base image does not include it |
| `worker-tex` | `docker build --target worker-tex -t engineering-influence:tex .` | about 2.9 GB | a worker that can build books: LuaLaTeX, latexmk, tex4ebook, pdftoppm, epubcheck, a Java runtime, zip and tidy |
| `worker-music` | `docker build --target worker-music -t engineering-influence:music .` | about 2.4 GB | the album's programs: `ffmpeg`, `fluidsynth`, `fluid-soundfont-gm`, `lilypond` and `procps`, for `ei book create` run in the image. As a worker it gets no album run (see below) |

The TeX image has the same packages the CI toolchain job installs, plus `zip` and `tidy` (the CI runners already have
`zip`, but `tex4ebook` needs it to pack an EPUB). Recommended TeX packages are not installed.

## The music image

`worker-music` runs the programs of an album as separate programs, and never imports them: LilyPond engraves the sheet
music, FluidSynth plays the band with the `fluid-soundfont-gm` SoundFont, and ffmpeg mixes, masters and encodes. It
also has `procps`, as the slim image does. LilyPond and fontconfig keep caches under the home directory, so the image
sets `HOME=/tmp` and runs read-only like the TeX image.

**What is not in it.** DiffSinger, which sings, and the programs `EI_VOCAL_POLISH` and `EI_VOCAL_QC` name. They need a
GPU or an Apple chip and a Python environment of their own, and a voicebank is a file its licence forbids the package to
download or mirror. `ei` runs them as programs of its own process, so they have to be where `ei` runs.

**What that means for a worker.** Only `ei book create` can start an album. The REST API, the SDK, the MCP and ACP
servers and `ei run create` refuse every album brief with `RUN_KIND_UNSUPPORTED` (see [ALBUMS.md](ALBUMS.md)), so a
worker started from any image, this one included (its default command is `serve worker`), never receives an album run,
and its LilyPond, FluidSynth, SoundFont and ffmpeg sit unused. The programs in this image are for `ei book create` run
inside it. A whole album is made by `ei book create` where a singer is set up: the ONNX singer (`EI_SINGER=onnx`, with
`EI_VOICEBANKS`, `EI_VOCODERS` and an `EI_SINGER_PYTHON` that has `onnxruntime`), or DiffSinger (`EI_DIFFSINGER_HOME`
and `EI_DIFFSINGER_PYTHON`): on the host, or in an image of your own built on this one. Without them that command
is refused up front (`SINGER_NOT_FOUND`); `--no-release` still works in this image.

**Licences.** Debian builds ffmpeg with GPL options (GPL-2+); FluidSynth is LGPL-2.1+ and LilyPond is GPL-3+ (it brings Ghostscript, AGPL-3+).
The licence text of each is in `/usr/share/doc/<package>/copyright`, and `/usr/share/doc/engineering-influence-music/NOTICE`
says where the source of each is (Debian publishes it). The SoundFont is Debian's FluidR3 package, not a download this
repository pins by hash. This image is not published with a release: build it yourself.

**Checked in CI.** The `toolchain-music` job runs the album's toolchain tests against the real programs (Ubuntu's packages), fails if any
was skipped, builds this image, and in it, with `--read-only --tmpfs /tmp --cap-drop ALL`, engraves a score to PDF and MIDI,
plays the MIDI with the SoundFont and encodes the result as FLAC (Debian's packages). A whole album has not been made inside the image.
Unlike the runtime image, neither this image nor `worker-tex` is scanned by Trivy in CI, and neither runs `apt-get upgrade`
when it is built, so each has the Debian packages of its base image and the archive on the day it is built.

## Running it

The container's filesystem is read-only. Only `/tmp` is writable, and the image points TeX's cache there (`HOME`,
`TEXMFVAR` and `TEXMFCACHE` are all `/tmp`). Run it with `--read-only --tmpfs /tmp`, and mount the book project where
the build can write it:

```bash
docker run --rm --read-only --tmpfs /tmp --cap-drop ALL \
  -v "$PWD/my-book:/work" -w /work engineering-influence:tex \
  book build demo
```

## What was verified, and what was not

Verified in the image, with the read-only filesystem and all capabilities dropped: every tool runs; `ei book build`
produces `output/demo.pdf` and `ei book epub` produces `output/demo.epub`, and both pass the built-in checks (the EPUB
through epubcheck); `ei book covers` builds the covers. The test book was one short chapter.

A run's own book was built in this image too: the scripted rehearsal of the whole non-fiction plan ends in the `build`
stage, which produced the interior PDF, the EPUB (checked by epubcheck), the ebook, paperback and hardcover covers, the
listing and the release manifest. That check is `tests/toolchain/test_run_builds_book.py`, which the CI toolchain job runs.

Not verified: a full-length book. The release `images` job has run: it built this target for v1.0.2, checked that
`ei --version` reports the release, and published it to GHCR as `1.0.2-tex`. The other workflow that builds it,
`nightly-eval.yml`, has never run.

## Running a stack whose worker builds books

A run's last stage, `build`, calls the TeX tools, so the worker that runs it needs this image. The default compose file
keeps the slim one. Add the override to switch only the worker:

```bash
docker compose -f examples/docker-compose.yml -f examples/docker-compose.tex.yml \
  --env-file examples/.env up -d --build --wait
```

The worker also needs `EI_AUTHOR_PROFILE` pointing at a profile file mounted into the container, and neither compose
file provides one: without it the assembled book does not build.

A slim worker still does every writing stage of a book. Only `build` fails (`BUILD_FAILED`), naming the missing tool, and
what the earlier stages wrote stays in the run. No worker, slim or not, is given an album run.

## The TeX cache

LuaTeX's font loader (luaotfload) stops with "no writeable cache path" unless `TEXMFCACHE` points at a directory it can
use. Pointing it at `/tmp` works. Pointing it at a subfolder of `/tmp`, or at a separate tmpfs, did not. The reason is
not understood, so the image uses the working setting and says so in the `Dockerfile`.
