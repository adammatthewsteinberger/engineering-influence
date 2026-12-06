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
- Trainable corpora for a later `ei voices train`: Lem Singing Corpus (CC BY 4.0) and Project AI❤dol English (CC-BY-SA 4.0).

## Rules this implies

No bank is bundled or mirrored by this package. Most passing banks forbid re-upload; Lem's newer terms (`/lem-voicebank-tos` on its page) allow redistributing the whole bank unmodified, which we still do not do, so users accept the terms themselves. Lem's terms also ban NFT and crypto use. Torch checkpoints are pickles, so the registry
refuses a checkpoint without a pinned sha256.
