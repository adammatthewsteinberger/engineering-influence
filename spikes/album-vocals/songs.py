"""Ten public-domain songs as syllabic scores (melody simplified; the score is the ground truth, not the tune).

Each song: (title, bpm, [W(word, "pitch:beats [pitch:beats]", ...)]) with one note-group per syllable.
Pitch is a scientific name (D4) or R for a rest. Melismas: several notes in one syllable group.
"""
import re

NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi(name):
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", name)
    n = NOTE[m.group(1)] + {"#": 1, "b": -1, "": 0}[m.group(2)]
    return 12 * (int(m.group(3)) + 1) + n


def W(word, *syllables):
    groups = []
    for s in syllables:
        notes = []
        for tok in s.split():
            p, b = tok.split(":")
            notes.append((p, float(b)))
        groups.append(notes)
    return (word, groups)


def R(beats):
    return ("_", [[("R", float(beats))]])


SONGS = {
 # 1. golden score (New Britain), 3/4, melody as commonly notated in G
 "amazing_grace": ("Amazing Grace", 80, [
  W("a", "D4:1"), W("amazing", "G4:2", "B4:.5 G4:.5", "B4:2"), W("grace", "A4:1 G4:1"), W("how", "E4:2"), W("sweet", "D4:1"),
  W("the", "D4:2"), W("sound", "G4:3"), R(1),
  W("that", "D4:1"), W("saved", "G4:2"), W("a", "B4:.5 G4:.5"), W("wretch", "B4:2"), W("like", "A4:1"), W("me", "D5:3"), R(1),
  W("i", "D5:1"), W("once", "B4:2"), W("was", "D5:.5 B4:.5"), W("lost", "G4:2"), W("but", "E4:1"), W("now", "D4:2"), W("am", "D4:1"), W("found", "G4:3"),
 ]),
 "auld_lang_syne": ("Auld Lang Syne", 88, [
  W("should", "D4:1"), W("old", "G4:1.5"), W("acquaintance", "G4:.5", "G4:1", "B4:1"), W("be", "A4:1.5"), W("forgot", "G4:.5", "A4:1"), W("and", "B4:1"), W("never", "G4:1", "G4:1"), W("brought", "B4:1"),
  W("to", "D5:1"), W("mind", "E5:3"), R(1), W("should", "E5:1"), W("old", "D5:1.5"), W("acquaintance", "B4:.5", "B4:1", "G4:1"), W("be", "A4:1.5"), W("forgot", "G4:.5", "A4:1"), W("and", "B4:1"), W("days", "A4:1"), W("of", "G4:1"), W("auld", "E4:1"), W("lang", "D4:1"), W("syne", "G4:3"),
 ]),
 "greensleeves": ("Greensleeves", 96, [
  W("alas", "A4:1", "C5:2"), W("my", "D5:1"), W("love", "E5:1.5"), W("you", "F5:.5"), W("do", "E5:1"), W("me", "D5:2"), W("wrong", "B4:1"),
  W("to", "G4:1"), W("cast", "A4:1"), W("me", "B4:1"), W("off", "C5:2"), W("discourteously", "A4:1", "A4:1.5", "G#4:.5", "A4:1", "B4:1"), W("for", "G#4:2"),
  W("i", "E4:1"), W("have", "A4:1.5"), W("loved", "C5:.5"), W("you", "A4:2"), W("so", "C5:1"), W("long", "A4:1"), W("delighting", "G4:1", "A4:1", "B4:1"), W("in", "C5:1"), W("your", "A4:1"), W("company", "G4:1", "F#4:.5 G4:.5", "E4:2"),
 ]),
 "danny_boy": ("Danny Boy", 72, [
  W("oh", "G4:1"), W("danny", "C5:2", "C5:1"), W("boy", "D5:1"), W("the", "E5:1"), W("pipes", "G5:2"), W("the", "E5:1"), W("pipes", "D5:2"), W("are", "C5:1"),
  W("calling", "D5:2", "E5:1"), W("from", "D5:1"), W("glen", "C5:1"), W("to", "A4:1"), W("glen", "G4:3"), R(1),
  W("and", "G4:1"), W("down", "C5:2"), W("the", "C5:1"), W("mountain", "D5:1", "E5:1"), W("side", "G5:3"), W("the", "E5:1"), W("summer", "D5:1.5", "C5:.5"), W("is", "D5:1"), W("gone", "E5:3"),
 ]),
 "scarborough_fair": ("Scarborough Fair", 84, [
  W("are", "D4:1"), W("you", "D4:1"), W("going", "A4:1.5", "A4:.5"), W("to", "E4:1"), W("scarborough", "A4:1", "B4:.5 C5:.5", "B4:1"), W("fair", "A4:2"), R(1),
  W("parsley", "E5:1", "E5:1"), W("sage", "E5:1"), W("rosemary", "D5:1", "E5:.5 D5:.5", "C5:1"), W("and", "A4:1"), W("thyme", "B4:3"), R(1),
  W("remember", "D4:1", "A4:1", "A4:1"), W("me", "E4:1"), W("to", "A4:1"), W("one", "B4:1"), W("who", "C5:1"), W("lives", "D5:1"), W("there", "A4:3"),
 ]),
 "shenandoah": ("Shenandoah", 66, [
  W("oh", "D4:1"), W("shenandoah", "G4:2", "G4:1", "G4:1", "B4:2"), W("i", "D5:1"), W("long", "D5:1"), W("to", "B4:1"), W("hear", "A4:2"), W("you", "G4:2"), R(1),
  W("away", "D4:1", "G4:2"), W("you", "B4:1"), W("rolling", "D5:2", "E5:1"), W("river", "D5:2", "B4:1"), W("oh", "A4:1"), W("shenandoah", "G4:2", "G4:1", "E4:1", "D4:3"),
 ]),
 "swing_low": ("Swing Low Sweet Chariot", 76, [
  W("swing", "D4:2"), W("low", "F4:2"), W("sweet", "A4:1"), W("chariot", "A4:1", "A4:1"), R(1),
  W("coming", "A4:1", "G4:1"), W("for", "F4:1"), W("to", "F4:1"), W("carry", "D4:1", "F4:1"), W("me", "D4:2"), W("home", "D4:3"), R(1),
  W("swing", "D4:2"), W("low", "F4:2"), W("sweet", "A4:1"), W("chariot", "A4:1", "A4:1"), R(1),
  W("coming", "A4:1", "A4:1"), W("for", "C5:1"), W("to", "A4:1"), W("carry", "G4:1", "F4:1"), W("me", "D4:2"), W("home", "F4:3"),
 ]),
 "oh_susanna": ("Oh Susanna", 112, [
  W("i", "C4:.5"), W("come", "D4:.5"), W("from", "E4:1"), W("alabama", "G4:1", "G4:1", "A4:.5 G4:.5", "E4:1"), W("with", "C4:.5"), W("my", "D4:.5"), W("banjo", "E4:1", "E4:1"), W("on", "D4:1"), W("my", "C4:1"), W("knee", "D4:2"), R(1),
  W("oh", "E5:1"), W("susanna", "G5:1", "G5:1", "E5:1"), W("oh", "E5:1"), W("don't", "D5:1"), W("you", "C5:1"), W("cry", "C5:2"), W("for", "D5:1"), W("me", "C5:1"), W("for", "D5:1"), W("i", "E5:1"), W("come", "G5:1"), W("home", "A5:2"),
 ]),
 "silent_night": ("Silent Night", 60, [
  W("silent", "G4:1.5", "A4:.5"), W("night", "G4:1"), R(1), W("holy", "E4:1.5", "G4:.5"), W("night", "E4:1"), R(1),
  W("all", "D5:2"), W("is", "D5:1"), W("calm", "B4:1"), R(1), W("all", "C5:2"), W("is", "C5:1"), W("bright", "G4:1"), R(1),
  W("round", "A4:2"), W("yon", "A4:1"), W("virgin", "C5:1.5", "B4:.5"), W("mother", "A4:1.5", "G4:.5"), W("and", "A4:1"), W("child", "G4:1.5"),
 ]),
 "home_on_the_range": ("Home on the Range", 80, [
  W("oh", "D4:1"), W("give", "G4:2"), W("me", "G4:1"), W("a", "G4:1"), W("home", "B4:2"), W("where", "A4:1"), W("the", "G4:1"), W("buffalo", "A4:1", "B4:1", "G4:1"), W("roam", "G4:3"), R(1),
  W("where", "D5:1"), W("the", "D5:1"), W("deer", "D5:2"), W("and", "B4:1"), W("the", "A4:1"), W("antelope", "G4:1", "A4:1", "B4:1"), W("play", "G4:3"),
 ]),
}
