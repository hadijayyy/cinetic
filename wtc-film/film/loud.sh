#!/bin/bash
# usage: loud.sh file.wav -> prints integrated LUFS and true peak
ffmpeg -hide_banner -nostats -i "$1" -af ebur128=peak=true:framelog=quiet -f null - 2>&1 | grep -E "^\s+(I:|Peak:)" 
