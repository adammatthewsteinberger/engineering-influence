# ADR 0015: Screenplay video uses hosted models, with local previsualisation

Status: proposed

## Context

The `screenplay` stage produces a script; the next step is video. The research is in
[`docs/research/screenplay-to-video.md`](../research/screenplay-to-video.md).

- The maintainer's Mac is an M5 with 24 GB of memory and about 60 GB of free disk. The only
  open model that fits is LTX-2.3 in a low-memory mode, at about 2.5 minutes per 5-second
  704×512 shot, ranked 36th–37th of 38 on the Artificial Analysis Video Arena.
- Hosted models near the top of that leaderboard cost $2.40–$12 a minute of video. MiniMax H3
  ranks third at $4.80 a minute; Wan 3.0 ranks first at $12.
- OpenAI shut down Sora 2 and its Videos API on 2026-09-24.
- ADR 0003 requires budget caps and the maintainer's go-ahead for paid runs; ADR 0007 keeps
  model transport as plain HTTP.

## Decision

- Finished video comes from hosted models through **OpenRouter's video API** (one key,
  submit/poll/download), behind a `VideoGeneratorPort` in `interfaces/` with the adapter in
  `infrastructure/`.
- Per-shot routing: **MiniMax H3** by default; **Wan 3.0** for hero shots and shots longer
  than 15 s; **Gemini Omni Flash 1.2** where a character's voice must stay constant.
- A **local previsualisation adapter** runs **LTX-2.3 distilled** through an MLX port at low
  resolution to make a free animatic before any paid call.
- Not chosen: Seedance 2.5 and Veo 3.1 (poor quality per dollar), Sora 2 (shut down), local
  generation of the final film (too slow and too low in quality on this hardware).

## Consequences

- The video stage needs a cost estimator that prices the whole shot list before the first
  paid call and stops at the budget cap.
- Output carries an AI-generated disclosure (required by the LTX licence for previs output and
  increasingly by stores).
- Before acceptance: a one-scene pilot with the same three characters on H3, Wan 3.0 and Gemini
  Omni Flash 1.2, scored for character and voice consistency, with real cost recorded.
- The `pipeline-ai-film-production` skill names Sora 2 and older models and should be updated.
- Prices and rankings move monthly; re-check them before each production.

## Amendment of 2026-12-07: what is built

Recorded on 2026-12-07. The status stays proposed, and the decision above is left as written.

- **The OpenRouter adapter is built**: `OpenRouterVideoGenerator` in `infrastructure/video/`, behind
  `VideoGeneratorInterface` in `interfaces/` (named `VideoGeneratorPort` above). The screenplay's `video` stage uses it
  when `EI_VIDEO_PROVIDER=openrouter` and `EI_OPENROUTER_API_KEY` is set ([SCREENPLAYS.md](../SCREENPLAYS.md)).
- **The local previsualisation adapter is not built.** There is no LTX-2.3 or MLX video adapter.
