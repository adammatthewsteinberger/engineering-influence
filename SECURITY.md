# Security policy

Do not report vulnerabilities in public issues. Send a private report to the
maintainer listed in the repository profile. Never include secrets, private
manuscript contents, or production credentials in a report.

Uploads, webhook payloads, LLM output, and generated files are untrusted data.

## What you install runs as you

Some things the pipeline uses are chosen by you, not shipped here. They run, or
are read, with your user's permissions, so install only ones you trust:

- voicebanks and vocoders for an album, and the DiffSinger checkout or the
  ONNX interpreter that sing with them (`EI_VOICEBANKS`, `EI_VOCODERS`,
  `EI_SINGER_PYTHON`, `EI_DIFFSINGER_HOME`, `EI_DIFFSINGER_PYTHON`);
- extra genre profile and voice catalog folders (`EI_GENRE_PROFILES`,
  `EI_VOICE_CATALOGS`);
- the vocal polish and vocal checks programs (`EI_VOCAL_POLISH`, `EI_VOCAL_QC`).

These programs get an allow-listed environment, not a copy of yours. So does
the screenplay canon check (`EI_SCREENPLAY_CANON_CHECK`), which runs in
`EI_SCREENPLAY_CANON_FOLDER` with no shell: it is given the path, the home
folder, the locale and a temporary folder, and no API key. It still runs with
your rights and can read your files, so name only a command you trust.
