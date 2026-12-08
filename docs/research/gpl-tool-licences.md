# Licences of the audio and notation tools

BLUF: the repo is MIT, so tools whose licence is GPL (or that need a GPL package) run as subprocesses only. Retrieved
2026-12-06 from each project's own page; this is a position, not legal advice. Re-read the licence before relying on a row.

| Tool | Licence as found | Source (primary) | Treatment |
|---|---|---|---|
| cmudict (PyPI package) | GPL-3 | <https://pypi.org/project/cmudict/> | never import; vendor the cmusphinx data instead |
| pronouncing | MIT/BSD itself, depends on `cmudict` | <https://github.com/aparrish/pronouncingpy> | banned import because of the dependency |
| pedalboard | GPL-3 | <https://github.com/spotify/pedalboard> | never import |
| matchering | GPL-3 | <https://github.com/sergree/matchering> | never import |
| DawDreamer | GPL-3 | <https://github.com/DBraun/DawDreamer> | never import |
| phonemizer | GPL-3 | <https://github.com/bootphon/phonemizer> | never import |
| espeak-ng | GPL-3 | <https://github.com/espeak-ng/espeak-ng> | never import; subprocess only if ever needed |
| abjad | PyPI classifiers list more than one licence; treated as GPL until confirmed | <https://pypi.org/project/abjad/> | never import |
| MuseScore | GPL-3 | <https://github.com/musescore/MuseScore/blob/master/LICENSE.txt> | subprocess only |
| DiffSinger | Apache-2.0 | <https://github.com/openvpi/DiffSinger> | own venv, subprocess |
| ffmpeg | LGPL or GPL depending on how it was built | not re-checked | subprocess only |

The `mingus` and `ly` licences were not re-checked. They stay on the ban list as a precaution.
