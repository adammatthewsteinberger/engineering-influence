# Spike A: the vocal chain on Apple Silicon

Status: brief (throwaway; results appended below)

**Questions.** (1) Do the four free-for-commercial English DiffSinger banks sing a golden score correctly from `.ds`
files, and how long does a song take? (2) Do the Lotte V banks render with the OpenVPI vocoder, so their vocoder's
unstated output terms stop mattering? (3) Does ACE-Step 1.5 cover mode keep the notes, words and voice of the guide?

**Method.** Use a public-domain golden score (*Amazing Grace*, New Britain). Render each bank and mode; record wall
time. Run ACE-Step on 10 songs x 3 seeds. Measure notes within 50 cents, Whisper WER, and speaker-embedding drift.

**Pass bar.** At least 85% of notes within 50 cents and WER at most 15% in at least 70% of tries. Otherwise polish is
deferred and the DiffSinger take ships (ADR 0021).

**Rules.** Voicebanks are downloaded by the person running the spike, who accepts each bank's terms. Nothing is bundled or committed.

## Results

Run 2026-12-06 on the dev Mac (Apple silicon, CPU onnxruntime for DiffSinger, MLX for ACE-Step). Scripts are in
`spikes/album-vocals/`. Weights and voicebanks stayed in a scratch folder and are not committed. All numbers are **single
runs**: Whisper WER on sung audio is noisy (one CHiAKi voice scored 0.095 and 0.286 on repeat runs), so read WER to
about ±0.15 and note accuracy to about ±0.05.

### Verdicts

| Question | Verdict |
|---|---|
| Q1: do the four banks sing the golden score from `.ds`? | **Yes, with caveats.** All 10 voices hit 81–100% of notes within 50 cents. |
| Q2: do the Lotte V banks render with the OpenVPI vocoder? | **Yes.** Hanami and LEONA render intelligibly, so their bundled-vocoder output terms are not needed. |
| Q3: does ACE-Step 1.5 cover keep notes, words and voice? | **No. The gate fails: 0 of 30 tries pass (bar: 70%).** Polish is deferred and the DiffSinger take ships (ADR 0021). |

### Q1 and Q2: golden score (Amazing Grace, 31.1 s of audio, 20 diffusion steps, CPU)

Notes = share of 27 scored notes whose median pitch is within 50 cents. WER = Whisper medium.en against the lyrics.
Render time includes the variance model where the bank needs one.

| Bank / voice | Vocoder | Notes | WER | Render s |
|---|---|---|---|---|
| CHiAKi | own (Apache) | 1.00 | 0.29 | 15.3 |
| CHiAKi | OpenVPI PC-NSF 2025.02 | 1.00 | 0.52 | 15.5 |
| Lem Civet / Phascogale / Quoll (-12 st) | OpenVPI PC-NSF 2025.02 (the bank's own) | 1.00 | 0.05 each | 9.8–10.7 |
| Hanami Root | own (AiDolGAN) | 1.00 | 0.10 | 17.4 |
| Hanami Root | OpenVPI 2024.02 / PC-NSF 2025.02 | 1.00 / 1.00 | 0.10 / 0.05 | 16.2 / 16.7 |
| Hanami Fragrance | own / 2024.02 / 2025.02 | 1.00 / 0.85 / 1.00 | 0.10 each | 15.9–17.4 |
| Hanami Nectar | own / 2024.02 / 2025.02 | 1.00 each | 0.05 / 0.86 / 0.05 | 14.9–16.1 |
| LEONA Core | own (meowcoder) / 2024.02 / 2025.02 ln10 | 0.85 each | 0.05–0.10 | 9.2–10.2 |
| LEONA CatNip | own / 2024.02 | 0.85 each | 0.29 / 0.14 | 9.7 |
| LEONA CatNap | own / 2024.02 | 0.81 each | 0.10 each | 10.0–10.6 |

Ten guide songs (16–32 s) rendered with Hanami Root and OpenVPI PC-NSF 2025.02 take **7.9–15.9 s each**, about 0.5x real time.
No CoreML or GPU provider was tried, so this is a ceiling.

Findings:
- **Variance model needed.** CHiAKi and Lem produce garbage if voicing, breathiness and tension are fed as zeros. They must
  be predicted by the bank's variance model, using the *variance module's own* speaker embedding (CHiAKi:
  `dsvariance/embeds/chiaki.emb`). Hanami and LEONA need no variance stage.
- **LEONA** tops out at 81–85% notes with every vocoder, so the cause is the bank, not the vocoder. The ln10 mel
  correction (meowcoder uses log10 mels) mostly hurt.
- **CHiAKi** sounded worse with the OpenVPI vocoder (WER 0.52) than with its own Apache vocoder (0.29); keep its own.
- **Phoneme gaps:** `hh` is missing from CHiAKi's English set (rendered as SP); `ax` is missing from LEONA's.
- **Terms mismatch to resolve before shipping:** CHiAKi's credit line differs between sources ("Vocal: Chiaki" vs
  "Vocal: CHiAKi (DiffSinger)"). Use the one the bank's own terms page gives.

### Q3: ACE-Step 1.5 cover (turbo, 8 steps, MLX), 10 songs x 3 seeds

Guide = Hanami Root. Cover strength 0.8, caption "a cappella solo singer, clean close-mic studio vocal, no instruments,
no backing vocals, no reverb", lyrics given, no LM. Drift = speaker-embedding cosine distance (Resemblyzer) between guide and cover.

| Measure | Guide (10) | ACE cover (30) |
|---|---|---|
| Notes within 50 cents, mean (min–max) | 1.00 | **0.13** (0.00–0.38) |
| Notes within 50 cents, octave-folded, mean | n/a | 0.40 (0.18–0.65) |
| WER, mean (min–max) | 0.20 | **0.68** (0.33–1.56) |
| Speaker drift, mean (min–max) | n/a | 0.19 (0.11–0.29) |
| Tries with notes >= 85% | 10 | **0** |
| Tries with WER <= 15% | 5 | **0** |
| Tries passing both | n/a | **0 / 30** |

Sensitivity check, strength 1.0, seed 11, all 10 songs: still **0 / 10** (notes 0.00–0.24, WER 0.45–0.94). Output
length matches the guide to within 0.02 s, so the failure is not time-stretch. Notes get no better when scored
octave-folded (mean 0.40), so cover mode is re-writing the melody, not just moving it.

**Decision:** polish via ACE-Step cover does not meet the bar and is deferred. The DiffSinger take is the shipping vocal.
Not tried: the LM path, lower step counts, other covers captions, or a different guide voice. The 0.20 guide WER shows the measuring
method itself is noisy on sung audio.

### Pins (ADR 0021 requires a sha256 for any checkpoint)

OpenVPI vocoders, ONNX `.oudep` archives (no pickles loaded):

| File | sha256 |
|---|---|
| `nsf_hifigan_44.1k_hop512_128bin_2024.02.oudep` | `ab949b2a6a85dd638888d03d8e9566fab5bffe18cc5377ec32a8d264d92feee2` |
| `pc_nsf_hifigan_44.1k_hop512_128bin_2025.02.oudep` | `ba7d43142d41f6900c8264b5662ca7125a50feb8760bb8b9615c61a8f5e6902e` |
| unpacked `nsf_..._2024.02.onnx` | `763faf2f6932b3ac5681225218b009429ef044cfd0aa2f78b0f599b70c926b13` |
| unpacked `pc_nsf_..._2025.02.onnx` | `b297c0c790dbcfe6b2123d87cc20bf8718969f91ffa3170a198c8fb53686155d` |

Voicebanks used (downloaded by the user's approval, never mirrored): CHiAKi v1.7, Lem the Shapeshifter DS 2.5,
Hoshino Hanami DS v1.0, LEONA DS beta. ACE-Step 1.5 weights (about 6 GB) were fetched from the upstream Hugging Face repo and were not committed.
Measurement stack: librosa pyin, faster-whisper medium.en (CPU int8), resemblyzer, jiwer.
