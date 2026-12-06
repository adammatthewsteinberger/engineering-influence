# Vocal ranges, tessitura and singability

BLUF: the cast voice defines two ranges. The **hard range** is the union across sources and is a blocking limit; the
**safe range** is the intersection and is a warning band. Melody is composed inside the safe range. Retrieved 2026-12-06.

## Sources

- Yale vocal-range reference, <https://web.library.yale.edu/cataloging/music/vocal-ranges>, retrieved 2026-12-06 (secondary, library reference).
- Titze, quantifying tessitura, <https://www.vocology.utah.edu/_resources/documents/quantifying_tessitura_titze.pdf>, retrieved 2026-12-06 (peer-reviewed): tessitura as a duration-weighted mean pitch with a one-standard-deviation band.
- NATS, evolution of the female belt voice, <https://www.nats.org/_Library/Science_Informed_Voice_Pedagogy_Resource/Article_Evolution_of_the_Female_Broadway_Belt_Voice-_Implications_for_Teachers_and_Singers.pdf>, retrieved 2026-12-06 (professional body).
- Congregational singing range, <https://reformedworship.org/resource/highs-and-lows-singing> and <https://praytellblog.com/index.php/2015/07/31/non-solum-pitch-of-congregational-music/>, retrieved 2026-12-06 (secondary, practitioner).
- Soprano acoustics, <https://www.phys.unsw.edu.au/jw/soprane.html>, retrieved 2026-12-06 (primary, university).

## Ranges used as starting values

Soprano C4 to A5; mezzo A3 to F5; alto F3 to E5; tenor C3 to G4; baritone G2 to E4; bass E2 to C4. Singalong songs:
B-flat3 to D5 hard, G3 to B4 preferred. Female belt ceiling C5 (E5 only with an explicit flag). Exact per-source edges
differ by a semitone or two, which is why the code keeps both the union and the intersection.

## Findings carried without a verified link

- Pop hooks sit in a 5 to 7 semitone band and mean melodic interval is about 2 semitones (Hamilton & Pearce 2024).
- Outward leaps far from the tessitura centre are rare and tiring (von Hippel & Huron).
- Open vowels suit high notes (formant tuning); /i u ʊ/ held high get a warning.

## Honest limits

A voicebank's real range is what the model renders well, not what a human of that part sings. Spike A measures it per
bank; until then `safe_range` in the catalog is the vendor's stated range, flagged unmeasured.
