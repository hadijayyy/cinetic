# NSP Law Firm — 30 s brand film (9:16, Bahasa Indonesia)

`out/nsp-law-firm-30s-9x16.mp4` is 1080×1920, 60 fps, H.264 High, Rec.709, with AAC 48 kHz audio at −14.5 LUFS and −1.8 dBTP. It is made for Reels, TikTok, Shorts and WhatsApp Status.

## The edit
All on-screen copy is taken from lawfirmnsp.com/id. The visual rule is **the diagonal of the N in the logo**: every stroke, wipe, highlight and tick is that slash at the same angle.

| Time | Beat |
|---|---|
| 0:00–3.9 | Strokes draw in under the question "Tantangan hukum?", then "Hadapi dengan percaya diri." The red stroke floods the frame. |
| 3.9–7.5 | The flood folds into the N, and the logo appears with the name and tagline. |
| 7.5–11.2 | "Mitra hukum yang dapat diandalkan bagi" followed by *individu / perusahaan / organisasi*, each in the red slash. |
| 11.2–20.5 | Five practice areas with two details each, cut on the bar line. |
| 20.5–22.3 | Founder: Nikodemus Silaban, Managing Partner & Founder; PERADI · AKPI · INSOL International. |
| 22.3–30 | "Konsultasi awal tanpa biaya." and the contacts. On the last downbeat (26 s) the mark returns, followed by the music credit. |

The picture is cut to the score at 130.05 BPM. `film.py` holds the beat grid (`J(j)`), and `mix.py` aligns the music to it.

## Rebuild
Requirements: Python 3.11+ with numpy, scipy, skia-python, uharfbuzz and opencv-python-headless, plus ffmpeg with libx264.

```bash
./fetch_assets.sh                      # music + logo + portrait, SHA-256 checked
python3 sfx.py                         # writes audio/sfx/*.wav
python3 film.py picture out/picture.mp4   # about 1 min on 4 cores
python3 mix.py                         # writes out/nsp-law-firm-30s-9x16.mp4 and out/cues.json
```

Other commands:
- `python3 film.py still 1500 work/f1500.png` renders one frame.
- `python3 film.py proof 1338 1800 work/cta.mp4` renders a section.

## Changing the copy
All text is in the constants at the top of `film.py` (`FIRM`, `TAGLINE`, `SERVICES`, `PHONE`, `EMAIL` and the rest). `check_layout()` runs on every build and fails if a line would leave the 9:16 safe area. To change a service, edit its entry in `SERVICES`. Keep five entries, or change `SERVICE_AT` to match.

## Review
`edit.json` maps each section of the edit. Run the delivery check with:
```bash
python3 ../../skills/cinetic-studio/scripts/review.py out/nsp-law-firm-30s-9x16.mp4 --fps 60 --size 1080x1920 \
  --seconds 30 --max-peak -1 --web --auto --html --launch --edit edit.json --cues out/cues.json --out work/review
```
