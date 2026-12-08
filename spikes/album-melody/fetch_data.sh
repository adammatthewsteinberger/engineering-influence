#!/bin/sh
# CMUdict *data* (unrestricted licence); never the GPL-3 PyPI package.
mkdir -p "$(dirname "$0")/data"
curl -fsS -o "$(dirname "$0")/data/cmudict.dict" https://raw.githubusercontent.com/cmusphinx/cmudict/master/cmudict.dict
