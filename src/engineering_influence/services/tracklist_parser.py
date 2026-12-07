# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Reads the tracklist a model wrote."""

from typing import Any

from engineering_influence.models.music.key_signature import KeySignature
from engineering_influence.models.music.song_plan import SongPlan
from engineering_influence.models.music.tracklist import Tracklist
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.models.music.voice_request import VoiceRequest
from engineering_influence.services.interfaces.model_json_interface import ModelJsonInterface
from engineering_influence.services.interfaces.tracklist_parser_interface import (
    TracklistParserInterface,
)


class TracklistParser(TracklistParserInterface):
    """The answer is a JSON object with a ``songs`` list. Each song has ``title``, ``premise``, ``form`` (a number),
    ``key`` (such as ``Bb minor``), ``bpm``, ``meter``, ``seconds`` and ``arousal``, and may have a ``voice`` of
    ``part`` and ``style``. Songs are numbered in the order given."""

    def __init__(self, document: ModelJsonInterface) -> None:
        """Read the JSON with `document`."""
        self._document = document

    def parse(self, text: str) -> Tracklist:
        """The tracklist in the answer. Raise ValueError naming the song and the field that is wrong."""
        songs = self._document.load(text).get("songs")
        if not isinstance(songs, list) or not songs:
            raise ValueError("the tracklist needs a 'songs' list with at least one song")
        plans = []
        for number, item in enumerate(songs, 1):
            try:
                plans.append(self._song(number, item))
            except (TypeError, ValueError) as error:
                raise ValueError(f"song {number}: {error}") from error
        return Tracklist(tuple(plans))

    def _song(self, number: int, item: Any) -> SongPlan:
        if type(item) is not dict:
            raise ValueError("a song is a JSON object")
        key = str(self._field(item, "key")).split()
        if len(key) != 2:
            raise ValueError("the key is a tonic and a mode, such as 'Bb minor'")
        tonic = key[0].replace("♭", "b").replace("♯", "#")
        return SongPlan(
            number=number,
            title=self._field(item, "title"),
            premise=self._field(item, "premise"),
            form=self._field(item, "form"),
            key=KeySignature(tonic[:1].upper() + tonic[1:], key[1].lower()),
            bpm=self._field(item, "bpm"),
            meter=self._field(item, "meter"),
            seconds=self._field(item, "seconds"),
            arousal=self._field(item, "arousal"),
            request=self._request(item.get("voice")),
        )

    @staticmethod
    def _field(item: dict[str, Any], name: str) -> Any:
        if name not in item:
            raise ValueError(f"{name} is missing")
        return item[name]

    @staticmethod
    def _request(voice: Any) -> VoiceRequest:
        if voice is None:
            return VoiceRequest()
        if type(voice) is not dict:
            raise ValueError("voice is an object with a part and a style, either may be left out")
        part = voice.get("part")
        return VoiceRequest(VoicePart(part) if part else None, voice.get("style") or None)
