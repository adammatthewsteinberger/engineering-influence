# Research: turning a screenplay into video, locally on a Mac or through an API

Date: 2026-11-25 · Status: research complete, decision proposed in
[ADR 0015](../adr/0015-screenplay-video-uses-hosted-models-with-local-previs.md)

## Bottom line

**Local generation on the maintainer's MacBook works only for previsualisation, not for a
finished film.** The only model that fits a 24 GB M5 is LTX-2.3 in a low-memory mode. It
makes about five seconds of 704×512 video in a few minutes, and it sits near the bottom of
the quality leaderboard.

**For the finished film, use hosted models through one API key (OpenRouter's video API):**

| Role | Model | Why |
|---|---|---|
| Default shots | **MiniMax H3** | #3 on the blind-vote leaderboard at about a third of the #1 price; up to 9 reference images for character consistency; dialogue in 11 languages |
| Hero scenes | **Wan 3.0** | #1 on the leaderboard; single shots up to 30 s |
| Dialogue-heavy scenes | **Gemini Omni Flash 1.2** | Near the top; supports voice design and voice replication, which keeps a character's voice the same across shots |
| Lowest-cost drafts | **HeyGen Video 1** | Within 26 Elo of #1 at $2.40 a minute |

Avoid Seedance 2.5 and Veo 3.1 on value (see section 4). **Sora 2 no longer exists:** OpenAI
shut its API down on 2026-09-24, so the pipeline skill that names it is out of date.

## 1. Question

| | |
|---|---|
| Population | Screenplays produced by the `screenplay` stage of engineering-influence |
| Intervention | A model that turns screenplay scenes into video shots with synchronized audio |
| Comparison | (a) open-weight models run on the maintainer's Mac; (b) hosted models behind an API key |
| Outcome | Quality (blind human preference), cost per finished minute, generation speed, character consistency, licence fit for selling the result |

### The machine

Read from the Mac on 2026-11-25: **MacBook Pro (Mac17,2), Apple M5 (10 cores), 24 GB unified
memory, macOS 27.2.1, about 60 GB of free disk.** Both the memory and the free disk limit
what can run locally.

### Inclusion criteria

1. Text-to-video or image-to-video with native audio, or a clear way to add it.
2. Commercial use of the output allowed.
3. For local use: runs on Apple Silicon in 24 GB, and the weights fit the free disk.
4. For API use: generally available now, priced per second, reachable from the US.

## 2. Method

Same method as the TTS report (`research-methodology` skill: PICO framing, search log, CRAAP
and SIFT screening). The quality signal is one source used consistently: the **Artificial
Analysis Video Arena**, which ranks models by blind pairwise human votes. Its methodology
judges every model at 1080p, and public votes do not count toward the benchmark. Prices come
from the same leaderboard (per minute of video at benchmark settings) and were checked against
OpenRouter's listings. Mac performance comes from published runs. **Nothing was generated on
this Mac for this report.**

### Search log

| # | Query or page | Used for |
|---|---|---|
| 1 | `Artificial Analysis video arena leaderboard text-to-video November 2026` | Finding the leaderboard and its methodology |
| 2 | `run Wan 2.2 LTX-2 video generation locally Apple Silicon Mac MLX 2026` | MLX ports, Mac timings |
| 3 | fetch artificialanalysis.ai/video/leaderboard/text-to-video | Elo and $/min for 38 models |
| 4 | `MiniMax H3 open weights video model parameters license Hugging Face` + fetch of the NYU RITS article | H3 size and licence territory |
| 5 | fetch huggingface.co/PocketAiHub/LTX-2.3-Distilled-MLX | Memory, disk, LTX licence |
| 6 | `Wan 3.0 Alibaba video model open source weights API pricing duration` | Wan 3.0 is closed, 2–30 s |
| 7 | `LTX-2.5 MLX … benchmark` + fetch modelfit.io/blog/ltx-2-5-on-mac | The 24 GB Mac run |
| 8 | `OpenRouter video generation models MiniMax H3 Gemini Omni Flash price per second` | One-key API route and prices |
| 9 | `Sora 2 API status November 2026` | Sora shutdown |
| 10 | Shell on the Mac: `sysctl`, `system_profiler`, `df` | Hardware facts |

### Source quality

| Source | Verdict |
|---|---|
| Artificial Analysis leaderboard and methodology | High: blind votes, methodology published, current. Single source, so ties within ±12 Elo are not real differences |
| OpenAI developer docs (Sora 2 shutdown) | High, primary |
| Hugging Face model cards (LTX MLX ports, MiniMax H3) | High for licence and size; community conversions are not official releases |
| OpenRouter model pages | High for price and availability today; prices change |
| modelfit.io (Mac LTX timings) | Medium: aggregates others' runs; the 24 GB row is undated and labelled "LTX-2.3 evidence at best" |
| lilting.ch (Wan 2.2 on M1 Max) | Medium: one person's runs on older hardware, useful as an order of magnitude |
| NYU RITS summary of the H3 licence | Medium: secondary, but specific and consistent with the model card |
| Vendor benchmarks (LTX "10 s in 6.8 s") | Low for this question: measured on 2× GB200, not consumer hardware |

## 3. Local on the Mac

### What fits a 24 GB M5 with 60 GB of free disk

| Model | Fits? | Evidence | Quality (AA Elo, with audio) |
|---|---|---|---|
| **LTX-2.3 distilled**, MLX int4/int8, low-RAM | **Yes, barely** | On a 24 GB M5 Pro: 704×512, 121 frames (about 5 s) in 150 s at 14.5 GB peak. About 26–30 GB of disk | 832–884, ranks 36–37 of 38 |
| LTX-2.5 | No | Text encoder alone is ~24.4 GB in memory; packs are 47–120 GB; no recorded run on a 24 GB Mac | 933–937 |
| Wan 2.2 (Apache-2.0) | Too slow | 5B q8: 41 frames at 720p in ~15 min on a 64 GB Mac; 14B: 82 min for a 2-second clip on an M1 Max | Not on the current board |
| MiniMax H3 open weights | No | 33B parameters, smallest component set 42.5 GB, no Apple Silicon runtime listed; **the licence territory excludes the US** | 1163 (via API) |

Expect the base M5 to be slower than the M5 Pro in that benchmark. At about 2.5 minutes per
5-second shot, plus retakes, a 10-minute film takes days of continuous rendering, and the
result scores well below the API models.

**LTX licence:** the LTX-2 Community License is source-available, not OSI-approved. It is
free below US$10 M a year in revenue and requires generated content to be marked as machine
generated. That suits previsualisation.

**What local is good for:** a free animatic. Render every scene at low resolution with
LTX-2.3 to check the prompt lexicon, shot list and pacing before paying for final shots.

## 4. Hosted APIs

### Quality against cost (Artificial Analysis, text-to-video with audio)

| Rank | Model | Elo | $/min | $/s | Weights | Notes |
|---|---|---|---|---|---|---|
| 1 | Alibaba **Wan 3.0** | 1175 | 12.00 | 0.20 | Closed | 2–30 s clips, 480p–1080p, reference-to-video |
| 3 | **MiniMax H3** (768p) | 1163 | 4.80 | 0.08 | Open (licence excludes the US for weights) | 4–15 s, up to 9 reference images, 11 dialogue languages, 24 fps, 32 kHz stereo |
| 4 | ByteDance Seedance 2.5 | 1155 | 34.12 | 0.57 | Closed | Most expensive in the top ten |
| 6 | Google **Gemini Omni Flash 1.2** | 1153 | 6.26 | 0.10 | Closed | Released 2026-11-05; voice design and replication |
| 9 | **HeyGen Video 1** | 1149 | 2.40 | 0.04 | Closed | Leads the silent board |
| 10 | MiniMax H3 Max (fal) | 1146 | 9.60 | 0.16 | — | OpenRouter lists $0.05–0.08/s; the prices disagree, check before use |
| 25–26 | Kling 3.0 Pro | 1000–1016 | 8.40–10.08 | ~0.15 | Closed | Leaderboard anchor |
| 29 | Google Veo 3.1 | 964 | 24.00 | 0.40 | Closed | Paying more for less |
| 32–34 | LTX-2.5 Fast / Pro | 933–937 | 7.80–10.20 | ~0.15 | Open | Hosted; fastest generation |
| — | OpenAI Sora 2 | — | — | — | — | **Shut down 2026-09-24**, no replacement named |

Utopai X (#2) has no API, and Hyperflow H3 (#5) is "coming soon"; both are excluded.

Price at benchmark settings (1080p where offered). OpenRouter lists H3 at $0.13/s at 2K, and
Gemini Omni 1.2 Flash at $0.023/s (360p) up to $0.21/s (4K).

### What a film costs

Generated minutes × $/min, assuming a **3:1 generation ratio** (three takes generated for
every second kept, a normal ratio for this kind of work):

| Model | 10-minute short (30 min generated) | 90-minute feature (270 min generated) |
|---|---|---|
| HeyGen Video 1 | $72 | $648 |
| MiniMax H3 | $144 | $1,296 |
| Gemini Omni Flash 1.2 | $188 | $1,690 |
| Wan 3.0 | $360 | $3,240 |
| Veo 3.1 | $720 | $6,480 |
| Seedance 2.5 | $1,024 | $9,212 |
| LTX-2.3 on the Mac | $0, about 3–4 days of rendering (estimate) | $0, about a month (estimate) |

A mixed plan: 80% of the minutes on H3, hero scenes (15%) on Wan 3.0, and voice-critical
scenes (5%) on Gemini Omni Flash 1.2. For a 90-minute feature that comes to about
**$1,620** ($1,037 + $486 + $85) before audio post-production and editing.

### Speed

Vendor-reported times for a 10-second image-to-video clip: Gemini Omni Flash 52 s, Veo 3.1
70 s, Kling 3.0 Pro 398 s; LTX's own managed API, 23.7 s. OpenRouter reports H3 Max at a
P50 latency of 13 s. Any of the hosted options is far faster than the Mac.

## 5. Recommendation for engineering-influence

1. **Transport:** OpenRouter's video API (submit, poll, download), one key for every model,
   behind a `VideoGeneratorPort`. It is plain REST, consistent with ADR 0007
   (plain-httpx model transport).
2. **Model routing per shot** from the screenplay's shot list: H3 by default, Wan 3.0 for
   shots marked as hero or longer than 15 s, Gemini Omni Flash 1.2 where a character's voice
   must stay constant.
3. **Local previs adapter:** LTX-2.3 distilled via the MLX port at low resolution, so a
   full animatic costs nothing and iterates offline.
4. **Budget guard:** estimate cost from the shot list before any paid call (ADR 0003, A5),
   and require the maintainer's go-ahead for paid runs.
5. **Disclosure:** mark the output as AI-generated. LTX's licence requires it, and stores and
   the EU AI Act increasingly do too.
6. **Update the `pipeline-ai-film-production` skill:** its tool stack (Sora 2, Veo 3, Kling
   2.0) is out of date.

## 6. Limitations

- One quality signal. Arena Elo measures short, single-prompt clips, not character
  consistency across a 90-minute film. Run a pilot: one scene, the same three characters,
  on H3, Wan 3.0 and Gemini Omni Flash 1.2, and compare.
- No local run was done on this M5. Mac timings come from a 24 GB M5 Pro and older chips.
- Prices change monthly and differ by provider (see the H3 Max discrepancy).
- MiniMax's API terms for US customers were not checked; the US exclusion found applies to
  the open weights licence.

## Sources

- Artificial Analysis. "Text to Video Leaderboard (With Audio)." https://artificialanalysis.ai/video/leaderboard/text-to-video
- Artificial Analysis. "Video Generation Benchmarking Methodology." https://artificialanalysis.ai/video/methodology
- MarkTechPost. "Best AI Video Generation Models 2026," November 13, 2026. https://www.marktechpost.com/2026/11/13/best-ai-video-generation-models-2026/
- modelfit.io. "LTX-2.5 on Mac." https://modelfit.io/blog/ltx-2-5-on-mac/
- PocketAiHub. "LTX-2.3-Distilled-MLX." https://huggingface.co/PocketAiHub/LTX-2.3-Distilled-MLX
- dgrauet. "ltx-2-mlx." https://github.com/dgrauet/ltx-2-mlx
- Blaizzy. "mlx-video." https://github.com/Blaizzy/mlx-video
- lilting.ch. "LTX-2 vs Wan 2.2 on M1 Max 64GB." https://lilting.ch/en/articles/ltx2-wan22-mac-local-video-gen
- Anes1032. "Wan2.2-TI2V-5B-mlx-q8." https://huggingface.co/Anes1032/Wan2.2-TI2V-5B-mlx-q8
- MiniMax. "MiniMax H3." https://huggingface.co/minimaxai/minimax-h3
- NYU Shanghai RITS. "MiniMax Ships H3 Weights, With the US and EU Excluded." https://rits.shanghai.nyu.edu/ai/minimax-ships-h3-weights-with-the-us-and-eu-excluded/
- fal. "Wan 3." https://fal.ai/wan-3 · OpenRouter. "Wan 3.0." https://openrouter.ai/alibaba/wan-3.0
- The Next Web. "Alibaba launches Wan3.0." https://thenextweb.com/news/alibaba-wan3-video-model-after-share-sale
- OpenRouter. "Video Generation Models." https://openrouter.ai/collections/video-models · "MiniMax: H3." https://openrouter.ai/minimax/hailuo-3 · "MiniMax: H3 Max." https://openrouter.ai/minimax/hailuo-3-max · "Gemini Omni 1.2 Flash." https://openrouter.ai/google/gemini-omni-1.2-flash
- ngram. "LTX-2.5 open-weights AI video model." https://www.ngram.com/blog/ltx-2-5-open-weights-ai-video-model
- OpenAI. "Sora 2" model page and deprecations. https://developers.openai.com/api/docs/models/sora-2
