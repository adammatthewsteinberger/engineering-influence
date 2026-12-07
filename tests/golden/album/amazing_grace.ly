\version "2.24.0"

\header { title = "Amazing Grace" tagline = ##f }

\score {
  <<
    \new ChordNames { \chordmode { g2. g2. g2./+b c2. g2. } }
    \new Staff { \new Voice = "melody" {
      \key g \major
      \time 3/4
      \tempo 4 = 84
      \mark "Verse" r2 d'4 |
      g'2 b'8( g'8) |
      b'2 a'4 |
      g'2 e'4 |
      d'2. |
    } }
    \new Lyrics \lyricsto "melody" { "A" -- "maz" -- "ing" __ "grace" "how" "sweet" "the" "sound" }
  >>
  \layout { }
}
