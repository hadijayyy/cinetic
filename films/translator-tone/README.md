# Same invitation · a 20-second feature film

**[Watch: tonal-same-invitation.mp4](tonal-same-invitation.mp4)** · 20.00 s · 1920 × 1080 · 60 fps · H.264 Rec.709 · AAC 48 kHz stereo · −14.5 LUFS, −1.8 dBTP

One English invitation goes into the translator. For a new client it comes out formal (“Haben Sie am Freitag Zeit?”). Switch the recipient to a friend and the same message is rewritten informally (“Hast du am Freitag Zeit?”). The tone words change and the plan words (Freitag, Kaffee, Konzept) stay. The friendly message is sent, the reply is translated back, and the mark locks on the music's final chord.

![Hero frame](poster.png)

## Script

| Time | Frames | On screen | Read |
| --- | --- | --- | --- |
| 0.0 s | 0–157 | The formal German translation streams in word by word next to the English source. | “One invitation.” |
| 2.6 s | 157–318 | Formal words get navy underlines on the eighth notes: *Guten Tag, Frau Berger · Haben Sie · lade Sie gern · zeige Ihnen · Mit freundlichen Grüßen*. | “Formal for a new client.” |
| 5.3 s | 318–469 | The pointer switches the recipient from Frau Berger (New client) to Jonas (Friend). The tone pill flips to Friendly. | “Now write to a friend.” |
| 7.8 s | 469–640 | Zoom into the question. *Haben Sie* tints, drops away, and *Hast du* lands on the beat while *am Freitag Zeit?* holds perfectly still. | the line itself |
| 10.7 s | 640–723 | Zoom out. The rest of the message retypes line by line, and the plan words are highlighted in both languages. | “The tone changes. The plan stays.” |
| 12.1 s | 723–826 | The formal version slides in beside the friendly one, and the eye is led down the changed pairs. | (caption continues) |
| 13.8 s | 826–1032 | Send. The card becomes a chat bubble. Jonas replies “Klar! Um 10?”, translated back as “Sure! At 10?” | “Sounds like you, in German.” |
| 17.2 s | 1032–1200 | The bubble becomes the mark on the final chord. Wordmark, tagline and music credit follow. The last 2 s are a still hold. | “Translate for the person.” |

The edit is cut to a 70 BPM grid. Bars fall on frames 3, 209, 414, 620, 826 and 1032. `edit.json` is the edit map and `cues.json` is the sound cue sheet for `review.py`.

## Rebuild

Requires Python 3.10+, FFmpeg with libx264, and `pip install numpy scipy skia-python uharfbuzz opencv-python-headless`. On a bare Linux machine, Skia also needs `libegl1`.

```sh
cd films/translator-tone
./fetch_music.sh                        # downloads the score and checks its SHA-256
python sfx.py                           # synthesizes audio/sfx/*.wav
python film.py picture out/picture.mp4  # about 1 min on 4 cores; resumable via work/parts
python mix.py                           # out/tonal-same-invitation.mp4 + out/cues.json
```

To work on one moment, run `python film.py still 594 work/still.png` for a single frame (594 is where “Hast du” lands) or `python film.py proof 460 700 work/proof.mp4` for a section. All timing lives at the top of `film.py`: the beat grid `B`, `SWAP`, `ZOOM_IN`/`ZOOM_OUT`, `RETYPE`, `PAIRS` and `CAPTIONS`. The words are in `SOURCE`, `FORMAL` and `FRIEND`, and the register spans are in `FORMAL_TONE` and `FRIEND_TONE`. To rename the product, change `BRAND`. Effects are placed in `mix.py` by the same frame constants, so retiming the picture moves the sound with it.

Review the master:

```sh
python ../../skills/cinetic-studio/scripts/review.py out/tonal-same-invitation.mp4 --fps 60 --size 1920x1080 \
  --seconds 20 --max-peak -1 --web --auto --html --launch --edit edit.json --cues out/cues.json --out work/review
```

## What was checked

- Decoded master: 1200 frames at constant 60 fps, progressive, yuv420p, Rec.709 tags in both the container and the stream, audio starting at 0 ms, no review errors.
- Rebuilding the picture from the committed source gives a pixel-identical decode (same MD5) to the delivered picture.
- Pace: `tempo.py` flagged 1.8–3.2 s, 5.2–6.6 s and 12.3–13.8 s on the first cut. I moved the underlines and the recipient switch up a beat, added the anticipation tint before the swap, the pair-by-pair comparison and the reply gloss. What remains flagged is the deliberate reading time on the formal message.
- Contact sheets and strips around the zoom, the swap, the retype, the cut to the cards and the mark lock (`contact-sheet.png`). Retyped words were delayed so the old and new greeting no longer overlap.
- **Not done:** listening. The mix was placed by measured beat positions, effect contacts and loudness. Nobody has heard it on speakers or headphones, so give it one listen before publishing, especially the swap at 9.9 s and the final chord at 17.2 s.

See [credits.md](credits.md) for music, font and content notes. “Tonal” and its interface are a concept, staged in code.
