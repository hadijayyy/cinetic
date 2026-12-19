#!/usr/bin/env bash
# Download the score and the firm's own brand files, then verify each is the exact file the edit was cut to.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p audio/music assets
curl -fsSL -o audio/music/timeandspace.mp3 http://www.scottbuckley.com.au/library/wp-content/uploads/2018/02/sb_timeandspace.mp3
curl -fsSL -o assets/LOGO.png https://lawfirmnsp.com/wp-content/uploads/2025/01/LOGO.png
curl -fsSL -o assets/NIKO-HEADER.webp https://lawfirmnsp.com/wp-content/uploads/2025/01/NIKO-HEADER.webp
sha256sum -c - <<'SUMS'
e8b26a4b9d895f4b19f00935a525d4079e3bad5a1938616f0aea31ca1a663992  audio/music/timeandspace.mp3
f12a699433d7f113c029629ee50a1712d08afd5e3f1a3472b7c595425b292769  assets/LOGO.png
c243e397b3f4b56628284177b4f75a0a43fdec493b6c689c166097619ee17550  assets/NIKO-HEADER.webp
SUMS
