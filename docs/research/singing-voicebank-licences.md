# Singing voicebank licences for release-grade vocals

BLUF: of the English-capable DiffSinger banks we checked (a list of 26 kept in the research session, not in this repo), only four allow free commercial release. Counting each bank's singing modes
gives 10 castable voices; three paid banks bring it to 13. Terms drift, so the registry stores a hash of the terms page
and marks a voice "needs re-review" when it changes. This is research, not legal advice; read each bank's terms before release.
Retrieved 2026-12-06.

## The four free-for-commercial banks

| Bank | Voices | Terms that matter | Sources |
|---|---|---|---|
| Lem the Shapeshifter DS 2.5 (male baritone) | 3 modes | commercial OK, credit the voicebank, religious and political allowed | <https://wik-wav.neocities.org/lem-utau-voicebank> |
| Hoshino Hanami DS v1.0 (Lotte V) | 3 modes | credit "Lotte V"; no political use; religious allowed but not proselytizing | <https://lottev.moe/category/vocal-synth/diffsinger/>, <https://github.com/lottev1991/LotteV-Voicebank-Update-Repo> |
| LEONA DS beta (Lotte V) | 3 modes | same terms as Hanami | same as above |
| CHiAKi v1.7 | 1 | commercial OK with credit "Vocal: CHiAKi (DiffSinger)"; terms page shows two November 2026 revisions (v1.5 and v1.7) | <https://huggingface.co/chiakic/chiaki-diffsinger>, <https://chiaki.ch/en/character/chiaki> |

All retrieved 2026-12-06 (primary: the developer's own pages).

## Vocoders have their own licence

- OpenVPI vocoders: output explicitly usable commercially, <https://openvpi.github.io/vocoders/>, retrieved 2026-12-06 (primary).
- Lotte V's bundled vocoder: <https://raw.githubusercontent.com/lottev1991/LotteV-Voicebank-Update-Repo/master/LICENSE-vocoder>, retrieved 2026-12-06 (primary). Commercial terms for *output* are unstated, so the registry marks `output_commercial = unstated` and fails closed until Spike A shows the banks render with the OpenVPI vocoder or a person signs off.

## Carried without a verified link

- Paid banks worth listing behind an attestation: TIGER v106, Miyo, Peiton.
- Banks that ban religious content and are therefore excluded for worship albums: Laru Mine, KYANN, Nishiren Gard, AI星音ユウ.
- Trainable corpora for `ei voices train`: the Lem Singing Corpus is listed on its maker's page (<https://wik-wav.neocities.org/lem-utau-voicebank>, retrieved 2026-12-07, primary) as English and Japanese, 9,090 takes and 10.04 hours, "CC BY 4.0 — train on it, remix it, use it commercially; credit wik_wav", at <https://huggingface.co/datasets/wik-wav/lem-singing-corpus>. The same page lists a synthetic extension as CC BY-NC-SA 4.0. The Hugging Face dataset card was not read, and neither page says whether a model trained from the corpus falls under the Lem voicebank's terms. **Project AI❤dol English (CC-BY-SA 4.0) could not be confirmed on any primary page** (two searches and a request to find its repository found none), so the package does not offer it.
- DiffSinger's training steps (<https://github.com/openvpi/DiffSinger>, `docs/GettingStarted.md` and `docs/BestPractices.md`, read 2026-12-07): `python scripts/binarize.py --config my_config.yaml`, then `python scripts/train.py --config my_config.yaml --exp_name my_experiment --reset`, checkpoints in `checkpoints/my_experiment/`. Not documented in the pages read: the command that trains a variance model, and where an ONNX export lands.

## Rules this implies

No bank is bundled or mirrored by this package. Most passing banks forbid re-upload; Lem's newer terms (`/lem-voicebank-tos` on its page) allow redistributing the whole bank unmodified, which we still do not do, so users accept the terms themselves. Lem's terms also ban NFT and crypto use. Torch checkpoints are pickles, so the registry
refuses a checkpoint without a pinned sha256.

## What the shipped catalog does (2026-12-07)

- **The terms hash is empty.** No snapshot of a terms page was taken, so `terms_sha256` is empty for every bank in the
  shipped catalog, and a person attests a terms review (`ei voices attest <bank> terms_review`) after reading the live
  page. The package never fetches the page. A catalog entry whose hash or retrieval date changes needs a new review: an
  older attestation stops counting.
- **The vocoder attestation is still needed.** Spike A ([its results](album-spike-a-vocal-chain.md)) showed the Lotte V
  banks render with the OpenVPI vocoder, whose output may be used commercially, but the catalog still records their
  bundled vocoder, whose output terms are unstated. Until that changes, `hoshino_hanami_v1` and `leona_ds_beta` (and
  `chiaki_v1_7`) need a `vocoder` attestation before a release.
- **Checkpoint hashes are recorded, not checked.** The registry refuses a checkpoint listed without a sha256, but the
  singer does not compare the files against it, and no shipped bank lists a checkpoint.
- **The paid banks are not in the catalog.** Only the four free banks ship.
