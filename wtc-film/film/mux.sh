#!/bin/bash
# usage: mux.sh picture.mp4 score.wav out.mp4   (delivery encode: limiter for -1 dBTP, H.264 crf 17)
set -e
ffmpeg -y -loglevel error -i "$1" -i "$2" -map 0:v -map 1:a \
  -c:v libx264 -vf setsar=1 -preset medium -crf 18 -maxrate 26M -bufsize 52M -g 60 -pix_fmt yuv420p \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -af "alimiter=limit=0.65:attack=5:release=100:level=false" -c:a aac -b:a 320k -ar 48000 \
  -movflags +faststart -shortest "$3"
