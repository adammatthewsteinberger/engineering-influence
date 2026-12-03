# From postulates to a KDP-ready book

**engineering-influence exists to write complete books, fiction and non-fiction, fully
autonomously, and to hand you a package that is ready to upload to Amazon KDP.** Everything
else in this repository (the API, MCP server, CLI, SDK, webhooks, queue and ledger) is the
machinery that makes that run unattended, recoverably and auditably.

You supply a project: a title, governing postulates (the claims and limits the book must
stay inside) and the stages to run. The pipeline does the rest.

```text
postulates ─▶ thesis ─▶ book | novel | screenplay ─▶ hub ─▶ spokes ─▶ distribution ─▶ publish ─▶ audiobook
                              │
                              └─ each stage: runner writes · gate accepts or rejects · ledger records
publish stage   ─▶ audit · interior PDF · EPUB · covers · page QA · release-readiness report
audiobook stage ─▶ spoken-text prep · credits · narration · audio QA · retail sample · package
```

## What "KDP-ready" means here

The publish stage (`ei book publish`) produces, and verifies, the files and decisions KDP asks for:

| KDP requirement | What the toolchain does |
|---|---|
| Paperback interior | 6 × 9 in PDF typeset with LaTeX; margins and the page-count-dependent gutter checked against KDP's table; fonts embedded; page count against KDP's limits |
| Hardcover interior | Compact hardcover build; page limit checked, or an explicit external-provider decision required |
| eBook | EPUB built and validated (structure, links, `epubcheck`) |
| Covers | Front, back and spine/wrap for print at the exact trim and page count, plus the eBook cover; image, quiet-zone and layout checks |
| Listing metadata | Title, subtitle, author, description size, **exactly seven unique keywords** (categories are not checked yet) |
| Pricing | List-price policy, freshness and source of the inputs, estimated print cost and royalty |
| Manuscript quality | Forbidden-content, scaffold-leak, chapter-opening, contents, research-apparatus and formula checks |
| Evidence | A machine-readable release report with file digests, tool versions and git state |

A book is **release-ready** only when every audit passes. The report ends with
`human_review: pending`: a person signs off before anything is published.

## What is built, and what is not

Be exact about today's state (alpha `0.1.0a1`):

| | Status |
|---|---|
| Orchestration: queue, worker, ledger, gates, dead-letter, API, MCP, CLI, SDK, webhooks | Built and tested |
| KDP packaging and verification (`ei book …`): audits, PDF, EPUB, covers, QA, readiness report | Built, tested, used to build ten real books |
| **The writing itself** | **Not yet autonomous.** The runner and gate that ship are deterministic placeholders (`DeterministicRunner` returns fixed text). A model-backed runner and rubric gates implement the same ports and are the next milestone |
| Methodology stages (P1 to P15), autonomy modes, budget guards, automatic job retries | Not built |
| Audiobook stage (Phase 15) | The stage and its six ordered jobs are defined. The narration engine, audio gate and packaging are **not built** here yet; [ADR 0014](adr/0014-audiobook-narration-uses-kokoro-via-mlx-audio.md) proposes the engine |
| Uploading to KDP | Never automatic: KDP has no publishing API. You upload the verified files and paste the verified metadata yourself |

So today you can run the full orchestration end to end and produce KDP-ready packaging from
a manuscript; fully autonomous drafting arrives when a real runner is plugged into the
`RunnerPort`. This page is updated as each row changes.

## Fiction and non-fiction

Both use the same stages and the same publish step. Non-fiction is bounded by its postulates
and research apparatus (claims need sources; the research check enforces it). Fiction adds the
`novel` and `screenplay` stages. Choose the stages in the request, for example
`["thesis", "book"]` or `["novel", "distribution", "publish"]`.

## The audiobook phase

`audiobook` is the final stage (Phase 15) for fiction and non-fiction alike. It runs after
`publish`, so it narrates the manuscript that passed the release audits, in the chapter order
the book configuration gives. Add it last, for example `["thesis", "book", "publish", "audiobook"]`
or `["novel", "publish", "audiobook"]`.

| Job | What it produces |
|---|---|
| `audiobook.prep` | Spoken text per chapter: Markdown removed, scripture and abbreviations expanded, tables and lists made speakable, bibliography and print-only study aids left out |
| `audiobook.credits` | Opening credits (title, subtitle, author, narrator, publisher, edition, dedication) and closing credits (author, narrator, method, rights, website, thanks), both read aloud |
| `audiobook.narrate` | One audio file per section, resumable chapter by chapter |
| `audiobook.audio_qa` | Gate on the audio: no NaN samples or long silences, duration inside the expected words-per-minute band, loudness normalised to the store's specification |
| `audiobook.sample` | The retail audio sample: a title card and the book's opening, one to five minutes, ending at a paragraph boundary |
| `audiobook.package` | Retail-spec MP3s per chapter, the sample MP3, and one chaptered M4B with the cover |

Fiction and non-fiction differ only in what prep reads. Non-fiction leaves out the
bibliography and print-only discussion guides and speaks citations as the author wrote them.
Fiction reads front matter, chapters and epigraphs in order; separate character voices are
out of scope for now.

Two limits to know before you publish an audiobook from this pipeline:

- **The narrator is synthetic and must be disclosed.** The credits say so, and the listing needs
  an AI-narration disclosure.
- **It is not for ACX.** ACX, the route into Audible, prohibits unauthorized text-to-speech.
  Send these audiobooks to stores that accept disclosed AI narration.

## Where to go next

[Getting started](GETTING_STARTED.md) · [Interfaces](INTERACTIONS.md) ·
[Architecture](ARCHITECTURE.md) · [Configuration](CONFIGURATION.md)
