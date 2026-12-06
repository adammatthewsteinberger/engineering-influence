# ADR 0022: Voices come from a licence-checked registry, and casting fails closed

Status: accepted

## Context

Only four English-capable DiffSinger banks allow free commercial release, and their terms differ (religious content,
political use, credit lines, the licence of the vocoder behind them) and change over time. Sources:
`docs/research/singing-voicebank-licences.md`.

## Decision

- The registry is metadata only. The package never downloads, bundles or mirrors a voicebank; `ei voices install <id>`
  prints the terms URL and the folder to place files in, then verifies checksums. The user accepts the terms.
- Each entry records the terms URL, a sha256 of the terms page at review, who reviewed it and when, the commercial status
  (`free`, `paid_license`, `permission`, `forbidden`), the vocoder and whether its *output* may be used commercially, the
  credit template, content restrictions, and a sha256 for every checkpoint. Users add catalogs through `EI_VOICE_CATALOGS`.
- A voice is castable for a release only when its commercial status is `free` (or `paid_license` with a recorded
  attestation), its vocoder's output status is `yes` or signed off by a person, and no content restriction conflicts with
  the album. A worship, hymn or gospel genre, or a religious concept, excludes banks marked `no_proselytizing` or `banned`;
  a political concept excludes Lotte V banks.
- A changed terms hash marks the voice "needs re-review" and removes it from release casting until a person re-attests.
- Casting is deterministic: eligible voices that match the requested part and style, preferring one lead voice per album.
  Melody is composed inside the cast voice's safe range. Credit lines flow into the release metadata.
- Failures: `VOICEBANK_LICENSE_UNVERIFIED` and `NO_ELIGIBLE_VOICE`. Commands: `ei voices list|show|install|add|attest`.

## Consequences

- Counting each bank's singing modes gives 10 castable free voices; three paid banks make 13; a later `ei voices train`
  recipe lets users grow the bank from openly licensed corpora.
- The registry is a record of what was true on the review date, not legal advice; the docs tell the user to read the terms.
