# Security policy

Do not report vulnerabilities in public issues. Send a private report to the
maintainer listed in the repository profile. Never include secrets, private
manuscript contents, or production credentials in a report.

Uploads, webhook payloads, LLM output, and generated files are untrusted data.

## What you install runs as you

Some things the pipeline uses are chosen by you, not shipped here. They run, or
are read, with your user's permissions, so install only ones you trust:

- voicebanks for an album, and the DiffSinger checkout and interpreter that sing
  with them (`EI_DIFFSINGER_HOME`, `EI_DIFFSINGER_PYTHON`);
- extra genre profile and voice catalog folders (`EI_GENRE_PROFILES`,
  `EI_VOICE_CATALOGS`);
- the vocal polish and vocal checks programs (`EI_VOCAL_POLISH`, `EI_VOCAL_QC`).

These programs get an allow-listed environment, not a copy of yours. The
screenplay canon check (`EI_SCREENPLAY_CANON_CHECK`) is different: it runs in
`EI_SCREENPLAY_CANON_FOLDER` with no shell, but it inherits the whole
environment of the process that starts it, API keys included. Name only a
command you trust, and do not start it from a shell that holds secrets it
should not see.
