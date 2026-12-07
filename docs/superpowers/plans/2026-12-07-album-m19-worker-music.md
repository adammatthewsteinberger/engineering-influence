# Album Kind, M19 Music Worker Image Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** A `worker-music` Docker target holds the programs an album runs as separate programs, a CI job runs the album toolchain tests and the image for real, and the docs say what is and is not in the image.

**Architecture:** A new `Dockerfile` stage before the unnamed default `runtime` stage, a `toolchain-music` CI job (the album installs move out of the TeX `toolchain` job), a notice file for the licences, and tests that tie the Dockerfile, the CI job and `WORKER_IMAGE.md` together as they already do for the TeX image.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` (Docker paragraph, milestone M19)

## Global Constraints

- `runtime` stays the last stage and the default target. The image runs as uid 10001, read-only, `HOME=/tmp`.
- The GPL and LGPL programs are installed, never imported.
- The image and the CI job install the same packages, and `WORKER_IMAGE.md` names each.

## Review Focus

- A skipped album toolchain test must fail the music job, not pass it.
- The TeX `toolchain` job must not silently run (and skip) the album tests, nor keep the album installs.
- The image's programs start with the filesystem read-only (LilyPond and fontconfig want a cache under `HOME`).
- Nothing in the docs claims a song was made inside the image, or that DiffSinger is in it.

## Rulings

- Ruling: the SoundFont is Debian's `fluid-soundfont-gm`, not the MuseScore_General SF2 the spec names with a sha256. A pinned download needs a URL and hash read from the maker's page, and this session has no way to fetch and verify one; the Debian package carries its licence in its copyright file and is what the toolchain tests already use. Swapping in a hashed download is a later change.
- Ruling: "GPL license texts and source offer" is a notice file (`deploy/docker/music-notice.txt`, installed at `/usr/share/doc/engineering-influence-music/NOTICE`) that points at each package's own copyright file and at Debian's source. It sits outside `docs/` because `.dockerignore` excludes `docs` and `*.md`. It says it is not legal advice.
- Ruling: DiffSinger and ACE-Step stay out of the image, as the spec says ("host-run"). The image alone therefore runs an album only with `--no-release`; the docs say so.
- Ruling: the image is built by CI but not added to the release workflow. Publishing it needs the release job, its stand-in `docker` tests and a decision about distributing GPL binaries in a registry image; that is the user's call.
- Ruling: the album installs moved from the TeX `toolchain` job to `toolchain-music`, and the TeX job ignores `tests/toolchain/test_album_*`, so each job installs what it uses and the tests run once. The music job greps its own log for ` SKIPPED` because the album tests skip a missing program by design.
- Ruling: the image was built here with Docker. It is about 2.4 GB, every program starts in it read-only with all capabilities dropped, LilyPond engraved a one-line score and ffmpeg encoded a FLAC in it. A whole album was not made inside it.
- Ruling: the review found the image cannot make a release as a worker (only `ei book create` starts one) and cannot sing (no DiffSinger), so the docs no longer say it "can make an album": as a worker it engraves only, and a release needs `ei` run where DiffSinger is. It also found the in-image smoke script passed with a missing program (pipes in dash without pipefail); it now sets pipefail and engraves, plays and encodes. The notice states GPL-2+, LGPL-2.1+, GPL-3+, names Ghostscript and points at snapshot.debian.org. The music job reads its pytest log with `--color=no` and no longer writes a 2.4 GB build cache.
- Deferred minors: Trivy does not scan the music image; the image is not published; a whole album is not made inside the image.

## Tasks

- [x] The `worker-music` stage and the notice file.
- [x] The `toolchain-music` CI job; the TeX job narrowed.
- [x] Tests that tie Dockerfile, CI and `WORKER_IMAGE.md` together.
- [x] Docs (`WORKER_IMAGE.md`, `ALBUMS.md`, `TESTING.md`, `THREAT_MODEL.md`, `llms.txt`), changelog.
- [ ] Gates, review, push, open the PR stacked on #316.
