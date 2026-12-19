#!/usr/bin/env bash
# Download the score ("Wonderful" by Scott Buckley, CC BY 4.0) and verify it is the edited recording.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p audio/music
curl -fsSL -o audio/music/wonderful.mp3 https://www.scottbuckley.com.au/wp-content/audio/sb_wonderful.mp3
echo "b1ae020dc9c45060f4ef282878b4a474b7216419f98d7c1ab3bbc0fec4451ea1  audio/music/wonderful.mp3" | sha256sum -c -
