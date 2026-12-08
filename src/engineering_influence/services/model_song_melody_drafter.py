# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Drafts the tune of one song of an album, a sung section at a time, from its words, its chords and the voice."""

import json
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.note import Note
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.song_plan import SongPlan
from engineering_influence.models.music.sung_section import SungSection
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.services.interfaces.album_melody_check_interface import (
    AlbumMelodyCheckInterface,
)
from engineering_influence.services.interfaces.melody_parser_interface import (
    MelodyParserInterface,
)
from engineering_influence.services.interfaces.metric_grid_interface import MetricGridInterface
from engineering_influence.services.interfaces.model_song_call_interface import (
    ModelSongCallInterface,
)
from engineering_influence.services.interfaces.model_song_melody_drafter_interface import (
    ModelSongMelodyDrafterInterface,
)
from engineering_influence.services.interfaces.score_assembler_interface import (
    ScoreAssemblerInterface,
)
from engineering_influence.services.interfaces.song_chart_interface import SongChartInterface
from engineering_influence.services.interfaces.song_sections_interface import (
    SongSectionsInterface,
)
from engineering_influence.services.interfaces.spend_guard_interface import SpendGuardInterface
from engineering_influence.services.interfaces.syllable_rhythm_interface import (
    SyllableRhythmInterface,
)


class ModelSongMelodyDrafter(ModelSongMelodyDrafterInterface):
    """A whole song's tune is hundreds of notes, more than a small model will write in one answer (gpt-oss:20b judged
    263 of them "not feasible" and answered with none), so each sung section is asked for on its own, counted from its
    own beat 0 and syllable 0. The section's rhythm is set by code from the stress of its syllables (a small model put
    stressed syllables on weak beats inside words more often than the prosody check allows), shown to the model one
    row a syllable, and the model answers with one pitch for each. An answer that cannot be read or gives the wrong
    number of pitches is asked for again with the reason, up to ``SECTION_ATTEMPTS`` times; so is one the
    stage's own prosody, range or harmony check would block, judged on a score of the section alone, so the reason
    counts bars from the section's start as its prompt does (a small model cannot be trusted to keep inside a range it
    was given: gpt-oss:20b called G4 "within range" for a voice that stops at E4). Before that, a section written in
    the wrong octave for the voice is moved to the one that fits. A section
    repeated with the same words over the same chords (a chorus, most often) is sung the same and not asked for again.
    Each section is told how the one before it ended, and a chorus how high the verses went, so the sections join
    into one tune. The title, the premise and the words go into the prompt as untrusted blanks."""

    TEMPLATE: ClassVar[str] = "album_melody_section"
    STAGE: ClassVar[str] = "melody"
    MAX_OUTPUT_TOKENS: ClassVar[int] = 16_000
    SECTION_ATTEMPTS: ClassVar[int] = 3
    STEPWISE: ClassVar[float] = 0.4

    def __init__(
        self,
        call: ModelSongCallInterface,
        chart: SongChartInterface,
        metric: MetricGridInterface,
        sections: SongSectionsInterface,
        melodies: MelodyParserInterface,
        assembler: ScoreAssemblerInterface,
        check: AlbumMelodyCheckInterface,
        rhythm: SyllableRhythmInterface,
    ) -> None:
        """Ask through `call`, lay out a section's words and chords with `chart`, name the strong beats with `metric`,
        cut the song with `sections`, set each section's rhythm with `rhythm` from the syllables `assembler` finds,
        read each answer with `melodies`, and judge it with `check` on a score that `assembler` makes of the
        section."""
        self._call = call
        self._chart = chart
        self._metric = metric
        self._sections = sections
        self._melodies = melodies
        self._assembler = assembler
        self._check = check
        self._rhythm = rhythm

    def draft(
        self,
        run: BookRun,
        guard: SpendGuardInterface,
        album: AlbumSpec,
        plan: SongPlan,
        sheet: LyricSheet,
        harmony: Harmony,
        voice: VoiceProfile,
        profile: GenreProfile,
        try_number: int,
        findings: str = "",
    ) -> str:
        """The song's melody as ``{"notes": [..]}`` counted from its start."""
        sections = self._sections.split(sheet, harmony, plan.time)
        common = {
            "number": str(plan.number),
            "songs": str(album.songs),
            "title": plan.title,
            "premise": plan.premise,
            "genre": album.genre,
            "key": f"{plan.key.tonic} {plan.key.mode}",
            "bpm": str(plan.bpm),
            "meter": plan.meter,
            "beats_per_bar": self._beats(plan.time.ticks_per_bar),
            "strong_beats": self._strong(plan),
            "melody_profile": self._profile(profile),
            "voice_part": voice.part.value,
            "safe_low": voice.safe_low.name,
            "safe_high": voice.safe_high.name,
            "hard_low": voice.hard_low.name,
            "hard_high": voice.hard_high.name,
            "sections": str(len(sections)),
        }
        sung: dict[tuple[LyricSheet, Harmony], tuple[Note, ...]] = {}
        song: list[Note] = []
        verses: Pitch | None = None
        for section in sections:
            key = (section.lyrics, section.harmony)
            if key not in sung:
                syllables = self._assembler.syllables(section.lyrics)
                slots = self._rhythm.set(syllables, plan.time, section.ticks)
                values = {
                    **common,
                    **self._section(plan, section, song, verses, voice),
                    "count": str(len(slots)),
                    "rhythm": self._table(plan, section, syllables, slots),
                }
                previous = song[-1].pitch if song else None
                sung[key] = self._drafted(
                    run, guard, plan, section, slots, voice, previous, values, try_number, findings
                )
            notes = sung[key]
            song.extend(self._sections.placed(notes, section))
            if section.label is SectionLabel.VERSE:
                top = max(notes, key=lambda note: note.pitch.midi).pitch
                verses = top if verses is None or top.midi > verses.midi else verses
        return json.dumps({"notes": [self._written(note) for note in song]}, separators=(",", ":"))

    def _drafted(
        self,
        run: BookRun,
        guard: SpendGuardInterface,
        plan: SongPlan,
        section: SungSection,
        slots: tuple[tuple[int, int], ...],
        voice: VoiceProfile,
        previous: Pitch | None,
        values: dict[str, str],
        try_number: int,
        findings: str,
    ) -> tuple[Note, ...]:
        """The section's notes, a pitch on each slot of its rhythm, moved to the octave that fits the voice, asked for
        until they can stand for it or the tries run out."""
        reasons = ""
        for attempt in range(1, self.SECTION_ATTEMPTS + 1):
            told = "; ".join(part for part in (findings, reasons) if part)
            answer = self._call.ask(
                run,
                guard,
                plan.number,
                values,
                try_number,
                told,
                f"section{section.number}.{attempt}",
            )
            try:
                pitches = self._melodies.pitches(answer)
            except ApplicationError as error:
                reasons = error.message
                continue
            if len(pitches) != len(slots):
                reasons = (
                    f"it gives {len(pitches)} pitch(es) and the section has {len(slots)} syllables; give exactly "
                    f"{len(slots)}, one for each numbered syllable, in order"
                )
                continue
            notes = self._sections.voiced(
                tuple(
                    Note(pitch, start, Duration(length), index)
                    for index, (pitch, (start, length)) in enumerate(
                        zip(pitches, slots, strict=True)
                    )
                ),
                voice,
                previous,
            )
            problems = self._sections.problems(notes, section) or self._blocked(
                plan, section, notes, voice
            )
            if not problems:
                return notes
            reasons = "; ".join(problems)
        raise ApplicationError(
            code="ALBUM_MELODY_INVALID",
            message=f"song {plan.number}: the {self._name(section)} (sung section {section.number}): {reasons}",
            http_status=422,
        )

    def _blocked(
        self, plan: SongPlan, section: SungSection, notes: tuple[Note, ...], voice: VoiceProfile
    ) -> tuple[str, ...]:
        """What the stage's checks would block in a score of this section alone. The notes already sing its
        syllables once in order inside its bars, so the score can be made."""
        score = self._assembler.assemble(
            section.lyrics, section.harmony, notes, plan.key, plan.time, plan.tempo
        )
        return self._check.section_problems(score, voice)

    def _section(
        self,
        plan: SongPlan,
        section: SungSection,
        song: list[Note],
        verses: Pitch | None,
        voice: VoiceProfile,
    ) -> dict[str, str]:
        """The blanks that differ from section to section."""
        return {
            "section": self._name(section),
            "position": str(section.number),
            "lyrics": self._chart.lyrics(section.lyrics),
            "harmony": self._chart.harmony(section.harmony, plan.time),
            "bars": str(section.harmony.form[0].bars),
            "section_beats": self._beats(section.ticks),
            "song_beat": self._beats(section.start_tick),
            "song_syllable": str(section.first_syllable),
            "context": self._context(section, song, verses, voice),
        }

    @staticmethod
    def _context(
        section: SungSection, song: list[Note], verses: Pitch | None, voice: VoiceProfile
    ) -> str:
        """How the section before ended, and for a chorus how high the verses went, how high it may go and where it
        ends."""
        if song:
            text = f"The sung section before this one ended on {song[-1].pitch.name}; start near it so the tune runs on."
        else:
            text = "This is the first sung section of the song."
        if section.label is not SectionLabel.CHORUS:
            return text
        if verses is not None:
            text += (
                f" The verses reach up to {verses.name}; let this chorus reach a little higher, but no higher than "
                f"{voice.hard_high.name}."
            )
        return f"{text} End this chorus on the home note."

    def _table(
        self,
        plan: SongPlan,
        section: SungSection,
        syllables: tuple[Syllable, ...],
        slots: tuple[tuple[int, int], ...],
    ) -> str:
        """One row a syllable: its number, the syllable (capitals where it is stressed), where it starts and how long it
        lasts in beats from the section's start, whether that is a strong beat, and the chord sounding there."""
        rows = []
        for index, (syllable, (start, length)) in enumerate(zip(syllables, slots, strict=True)):
            text = syllable.text.upper() if syllable.stress else syllable.text
            beats = self._beats(length)
            strong = ", a strong beat" if self._metric.weight(plan.time, start) == 2 else ""
            chord = next(
                (
                    span.chord.text
                    for span in section.harmony.chords
                    if span.start_tick <= start < span.start_tick + span.duration.ticks
                ),
                "no chord",
            )
            rows.append(
                f"{index} {text}: beat {self._beats(start)}, {beats} beat{'' if beats == '1' else 's'}{strong}, "
                f"over {chord}"
            )
        return "\n".join(rows)

    @staticmethod
    def _name(section: SungSection) -> str:
        return section.label.value.replace("_", "-")

    @staticmethod
    def _beats(ticks: int) -> str:
        return f"{ticks / Duration.PPQ:g}"

    @staticmethod
    def _written(note: Note) -> dict[str, object]:
        """A note as the melody reader reads it."""
        return {
            "pitch": note.pitch.name,
            "start": note.start_tick / Duration.PPQ,
            "beats": note.duration.ticks / Duration.PPQ,
            "syllable": note.syllable_index,
        }

    def _strong(self, plan: SongPlan) -> str:
        """The strong beats of a bar in quarter notes from its start, as the prosody check counts them."""
        time = plan.time
        ticks = range(0, time.ticks_per_bar, Duration.PPQ // 4)
        strong = [t / Duration.PPQ for t in ticks if self._metric.weight(time, t) == 2]
        return ", ".join(f"{beat:g}" for beat in strong)

    def _profile(self, profile: GenreProfile) -> str:
        habit = (
            "melodies that move mostly by step"
            if profile.step_inertia >= self.STEPWISE
            else "melodies that mix steps and leaps"
        )
        text = (
            f"{habit}; the average move between notes is at most {profile.max_mean_interval:g} "
            f"semitones; the hook of a chorus spans {profile.hook_low} to {profile.hook_high} semitones"
        )
        return f"{text}; easy for a crowd to sing along to" if profile.singalong else text
