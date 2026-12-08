# Mastering and release hygiene for streaming

BLUF: master to about -14 LUFS integrated with true peak at or below -1 dBTP, measured with ffmpeg `ebur128`. That
number is Spotify's playback reference, not a rule, so the gate warns outside a +/-1 LU band and never squashes dynamics
to hit it. Retrieved 2026-12-06.

## Loudness

- -14 LUFS and -1 dBTP are the common streaming targets (ITU-R BS.1770 measurement). No dated link was kept for the
  per-platform numbers; treat them as conventions and re-verify before changing defaults. Env: `EI_MASTER_LUFS`, `EI_MASTER_TRUE_PEAK`.
- Hard failures: true peak above -1 dBTP, NaN samples, clipping, long silence. Warnings: integrated off target, album
  spread above 1.5 LU, short-term maximum above -8 LUFS (over-compressed).

## Disclosure and identifiers

- Spotify requires AI disclosure and filters spam: <https://newsroom.spotify.com/2025-09-25/spotify-strengthens-ai-protections/>, retrieved 2026-12-06 (primary).
- DistroKid asks for AI disclosure at upload (the visible credits come from a Spotify beta): <https://www.digitalmusicnews.com/2026/05/14/distrokid-ai-credit-disclosure-what-it-looks-like/>, retrieved 2026-12-06 (trade press).
- Platform rules overview: <https://digitalmusicnews.com/2026/03/06/ai-rules-at-major-streaming-platforms>, retrieved 2026-12-06 (trade press).
- Bandcamp prohibits music made wholly or substantially with AI: <https://www.engadget.com/entertainment/streaming/bandcamp-prohibits-music-made-wholly-or-in-substantial-part-by-ai-130050593.html>, retrieved 2026-12-06 (trade press). The package output is therefore not suited to Bandcamp.
- UMG v DistroKid suit (2026-09-15): <https://www.musicbusinessworldwide.com/universal-music-group-sues-distrokid/>, retrieved 2026-12-06 (trade press). Distributor policy is moving; the manifest records everything and uploads nothing.
- ISRC, ISWC and UPC are never invented; the manifest leaves them null for the human to fill.

## Copyright position of fully automatic output

- US Copyright Office AI report, copyrightability: <https://www.hoganlovells.com/en/publications/us-copyright-office-issues-report-on-copyrightability-of-ai-assisted-and-generated-works> and <https://copyright.gov/newsnet/2025/1060.html>, retrieved 2026-12-06 (primary and law-firm summary).
- Supreme Court denied review in the AI authorship case (*Thaler*) on 2026-03-02: <https://www.mayerbrown.com/en/insights/publications/2026/03/supreme-court-denies-review-in-ai-authorship-case>, retrieved 2026-12-06 (law-firm summary).

Fully automatic output has a weak copyright position and the docs must say so plainly. Not legal advice.
