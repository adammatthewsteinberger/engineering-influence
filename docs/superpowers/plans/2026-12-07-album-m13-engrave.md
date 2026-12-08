# Album Kind, M13 Engrave Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** The `engrave` stage runs: every stored `score/song_NN.json` becomes a LilyPond lead sheet, a PDF and an SVG preview, and the PDFs are bound into one songbook. An album run can now be created (with `--no-release`), so it runs from the idea to the sheet music.

**Architecture:** `AlbumEngraveStageExecutor` reads each stored score, writes its source with `LilyPondSource`, and asks an `EngraverInterface` for the PDF and the SVG. `LilyPondEngraver` is the adapter: it runs the `lilypond` binary as a subprocess under limits (never imported, GPL). `PypdfSongbookBinder` joins the song PDFs, in tracklist order, with an outline entry for each song. `CreateRun` opens the album plan and takes an `AlbumPreflight` that refuses, before any money is spent, an unknown genre, a casting that cannot succeed and a missing LilyPond.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` (stage plan row 7, ports and adapters, milestones M13)

## Global Constraints

- Onion layering, one class per file, two `move_map.toml` entries per class (one, `interface_style = "port"`, for a class behind a port in `interfaces/`); 100% branch coverage under the exact CI command.
- LilyPond runs only as a subprocess through `ProcessRunnerInterface` with `ToolLimits`; no GPL library is imported.
- Everything after `melody` reads only `score/song_NN.json`.
- Tests inject fakes; no `monkeypatch.setattr` on production code.

## Review Focus

- A song whose LilyPond run fails stops the stage, naming the song and quoting the log's tail, and stores nothing for it.
- A resume after a stop keeps every sheet already stored and engraves only the rest; the songbook is written once, after every song has its PDF.
- LilyPond not installed is a clear error (`ENGRAVER_NOT_FOUND`) before any subprocess runs, and `CreateRun` refuses the album first.
- An album in another language is refused when the brief is built, in every entry point.
- `release=True` is refused until the release stages exist; `release=False` runs to `engrave` and stops.
- The lead sheet's quotes, backslashes and non-ASCII words reach LilyPond escaped (real LilyPond, `toolchain` marker).
- A multi-page song gives one songbook with every page, and an SVG of the first page.

## Rulings

- Ruling: the SVG is the first page of the song only (a preview); the PDF holds every page. LilyPond cannot write a PDF and an SVG in one run (`-dbackend=svg` ignores the PDF format), so the adapter runs it twice, and names the SVG `preview.svg` or, for a longer song, `preview-1.svg`.
- Ruling: the songbook is the song PDFs joined with pypdf, not one LilyPond `\book`. Each song stays its own file and its own failure; a bound book needs no second layout engine.
- Ruling: PDFs from LilyPond differ byte for byte between runs even with `SOURCE_DATE_EPOCH` set. The artifact store is write-once, so a resume keeps the first PDF; nothing compares two runs' PDFs.
- Ruling: a failed engraving is returned by the adapter as a status and a log tail (the typesetter's shape) and the stage raises `STAGE_OUTPUT_INVALID`, the code the screenplay render stage uses, so no new failure code is added. A missing binary is the one new code, `ENGRAVER_NOT_FOUND`.
- Ruling: albums are English. The lyric rules read the English dictionary, so a brief whose language is not English is refused when the brief is built (`BookBrief`), which covers the CLI, the API, MCP and ACP at once. This closes the M11 deferral by refusing, not by skipping the dictionary rules.
- Ruling: `CreateRun` refuses an album with `release=True` until the release stages exist (`CreateRun(album_release=...)`, False until M18), saying to pass `--no-release`. The plan stays the spec's fifteen stages.
- Ruling: the pre-flight replaces `CreateRun`'s `genres` argument (one hook for the checks only an album needs) and is wired where the run executes on this machine (`LocalBookRuntime`). The API, MCP, ACP and broker CLI cannot see the worker's genre folders, voice catalogs or LilyPond, so they leave the checks to the stages; a failure there costs time, not money, because the run resumes from its stored artifacts.
- Ruling: the casting pre-flight asks whether any voice may sing under the album's need (release, religious genre, explicit); it does not resolve the brief's `voice` preference, which the cast stage still does.
- Ruling: deferred. `ei book create --kind album` still demands `--profile` (the author's details), because `LocalBookRuntime` checks the profile for every kind of book when it is built, before the brief's kind is known, and on a resume there is no brief at all. An album has no use for it. Making the check kind-aware touches the CLI's refusal order for every kind, so it is its own change; `docs/ALBUMS.md` says so.
- Ruling: a plan with the release stages (`arrange` to `package`) is the spec's fifteen stages, and the gate is a constructor flag (`CreateRun(album_release=...)`, False in every build until M18), not a constant on the recipes, so a test can build both without patching production code.
- Ruling: CI installs LilyPond in its own step, not in the TeX package list, because `WORKER_IMAGE.md` documents the TeX image as holding exactly that list (a test holds the two together). The `worker-music` image (M19) is where LilyPond joins an image.
- Ruling: engraving has no price: it is local CPU, so the cost estimate gains nothing.

## Tasks

- [x] `SheetEngraving`, `EngraverInterface`, `LilyPondEngraver`, `SongbookBinderInterface`, `PypdfSongbookBinder`, tests first.
- [x] `AlbumEngraveStageExecutor`, runtime wiring, tests first.
- [x] `AlbumPreflight`, `CreateRun` opens the plan, the English-only brief, tests first.
- [x] A `toolchain` test with real LilyPond; error code, docs, snapshots, registration, changelog.
- [ ] Gates under the CI command, review, push, open the PR stacked on #310.
