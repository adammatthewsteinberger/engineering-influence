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

(not run)
