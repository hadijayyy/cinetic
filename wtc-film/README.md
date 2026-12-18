# World Transformation Church — 60 s vision film

`out/wtc_vision_film_60s.mp4` (web, 38 MB) and `out/wtc_vision_film_60s_master.mp4` (110 MB) · 1920 × 1080 · 60 fps · H.264 + AAC stereo · Bahasa Indonesia on-screen text, no voice-over.
Built with the `cinetic-studio` skill. Everything is generated from code in `film/`.

## Idea
One rule: **every light is a person.** About 300 lights gather into the church's flame on 22 Feb 2004, then become the numerals "300".
Photographs resolve out of dot grids (the same dots, one per cell). Seven pillars drain into rings that spread from the flame
(komunitas, kota, bangsa), and 15,000 lights spell "15.000+", "57", and finally the real mark.

## Script (read it alone)
22 Februari 2004 · jemaat berkumpul · di satu mezbah baru · Lahir baru. · Baptis. · Carecell. · Bertumbuh bersama. ·
Pribadi dipulihkan. · Hidup diberkati. · Keluarga bahagia. · Satu per satu, hidup diubahkan. · Tujuh pilar kehidupan. ·
Mengubah komunitas. · Memengaruhi kota. · Berdampak bagi bangsa. · 15.000+ orang percaya · 57 gereja cabang · Hidup diubahkan.

## Facts, all from worldtransformationchurch.org (About / Home pages, read 2026-12-18)
| Claim in film | Source text |
|---|---|
| First service 22 Feb 2004, about 300 people | "ibadah perdana pada 22 Februari 2004 … semula dihadiri oleh sekitar 300 jemaat" |
| 15.000+ believers, 57 branch churches | "15.000 lebih orang percaya dan 57 gereja cabang" |
| Altar / "mezbah" vision | "membangun mezbah baru bagi Tuhan" |
| Lahir baru → Baptis → Carecell | Spiritual Journey section |
| Pribadi / keuangan ("hidup diberkati") / keluarga | Personal, Financial, Family Transformation |
| Seven pillars | Spiritual & Sosial, Keluarga, Bisnis, Pendidikan, Pemerintahan & Politik, Seni & Hiburan, Media |
| Mengubah komunitas, mempengaruhi kota, dampak bagi bangsa | Visi Gereja |
| Sunday services, BSD City, Tangerang Selatan | Home page, Sunday Service |

"Hidup diubahkan." is this film's closing line (paraphrase of "mengalami perubahan hidup"), not an official tagline.
The "300" is "sekitar" (about) on the site; the film shows the round number.

## Material and rights
* Photos (cross, baptism, hands, worship crowd, leaf, sculpture, arches) and the flame / wordmark logo were downloaded from the church's own site and
  are used as supplied by the user. Several are Unsplash-credited stock on that site (file names `nsplsh_*`). **Confirm the church holds usage rights for
  broadcast/paid distribution before publishing.** They are in `assets/` and are git-ignored on purpose.
* Typeface: Inter (OFL). Music and every sound: original, synthesised in `film/audio.py` (no samples, no third-party tracks).
* No real UI is depicted; the leader portraits on the site were not used.

## Rebuild
```
python3 film/render.py 3600          # picture -> out/picture.mp4   (~7 min on 4 cores)
python3 film/audio.py out/score.wav 0.27
film/mux.sh out/picture.mp4 out/score.wav out/wtc_vision_film_60s_master.mp4   # then re-encode the web copy at crf 22
```
Needs Python 3, NumPy, OpenCV (headless), Pillow, FFmpeg, and the cinetic-studio `fx.py` compositor.

## Checks run on the exported master
3600 frames · 60/1 fps · 1920×1080 · yuv420p BT.709 tv · SAR 1:1 · AAC 48 kHz stereo · 60.000 s, audio offset 0 ms ·
−14.2 LUFS integrated, −1.3 dBTP · no doubled frames (review.py --web --strict-cadence, no errors).
Pace review (tempo.py): the only still windows are the closing card (intentional hold, last 3.5 s) and two short holds (23.8–25.2 s, 37.1–38.5 s)
where a column or the first ring is being read.
Not done: no human listening pass was possible in this environment, so the mix is verified by measurement only. Please listen once on speakers and phone.
