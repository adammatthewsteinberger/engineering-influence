# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The documents that travel with an album release."""

from collections.abc import Mapping, Sequence
from typing import Any, ClassVar

from engineering_influence.services.interfaces.release_papers_interface import (
    ReleasePapersInterface,
)


class ReleasePapers(ReleasePapersInterface):
    """**No identifier is invented.** The UPC of the album, the ISRC of a recording and the ISWC of a composition are
    issued by someone else, so they are null for a person to fill in, as are the artist, the label and the release date.

    The disclosure says plainly that the words, the music, the voice and the cover were made by programs, and that no
    person has listened to it: a distributor asks, and some refuse such music. It also says that a work made this way
    may have little or no copyright protection. That is the state of the law and not legal advice.

    Nothing is uploaded: the manifest says so, and that a person must still listen.
    """

    COPYRIGHT_NOTE: ClassVar[str] = (
        "Music made entirely by programs, without a person's creative control over the result, may have little or no "
        "copyright protection in some countries, the United States among them. This is not legal advice."
    )

    def metadata(
        self, title: str, genre: str, explicit: bool, songs: Sequence[tuple[int, str, float, str]]
    ) -> dict[str, Any]:
        """The album's and each song's details."""
        return {
            "album": {
                "title": title,
                "artist": None,
                "label": None,
                "release_date": None,
                "upc": None,
                "genre": genre,
                "language": "en",
                "explicit": explicit,
                "songs": len(songs),
                "cover": "release/cover.jpg",
            },
            "tracks": [
                {
                    "number": number,
                    "title": name,
                    "seconds": seconds,
                    "voice": voice,
                    "isrc": None,
                    "iswc": None,
                    "explicit": explicit,
                    "files": {
                        "flac": f"release/audio/song_{number:02d}.flac",
                        "wav16": f"release/audio/song_{number:02d}_16bit.wav",
                        "preview": f"release/preview/song_{number:02d}.mp3",
                    },
                }
                for number, name, seconds, voice in songs
            ],
        }

    def disclosure(
        self, version: str, voices: Sequence[tuple[int, str]], credits: Sequence[str]
    ) -> dict[str, Any]:
        """What was made by a program."""
        return {
            "generated_by": f"engineering-influence {version}",
            "contributions": {
                "lyrics": "ai_generated",
                "music": "ai_generated",
                "vocals": "ai_generated",
                "artwork": "ai_generated",
                "mixing_and_mastering": "automated",
            },
            "voices": [{"song": number, "voice": voice} for number, voice in voices],
            "credits": list(credits),
            "human_listen_through": False,
            "copyright_note": self.COPYRIGHT_NOTE,
        }

    def manifest(
        self,
        version: str,
        tools: Mapping[str, str],
        files: Mapping[str, str],
        qc: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Everything the release is made of."""
        return {
            "generated_by": f"engineering-influence {version}",
            "tools": dict(sorted(tools.items())),
            "files": dict(sorted(files.items())),
            "qc": dict(sorted(qc.items())),
            "uploaded": False,
            "human_listen_through": False,
        }
