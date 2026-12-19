"""Score and sound design for the NSP film. Run after film.py picture and sfx.py.

    python mix.py   ->  out/nsp-law-firm-30s-9x16.mp4 and out/cues.json

Music: "Time and Space" by Scott Buckley (CC BY 4.0), fetched by fetch_assets.sh.
"""

import sys
from pathlib import Path

import film
from film import (CTA, DRIVE, FOUNDER, J, LOCK, MUSIC_CUT, SERVICE_AT, WIPES, st)

HERE = Path(__file__).resolve().parent
MUSIC = HERE / "audio" / "music" / "timeandspace.mp3"
SFX = HERE / "audio" / "sfx"

# Source beat k of the recording sits at 0.3933 s + k * 60/130.05 s (rhythm.py).
# The drive begins on source beat 276 and its last downbeat is beat 404, 32 bars later.
SRC_BEAT = 60 / 130.05


def src(k):
    return 0.3933 + k * SRC_BEAT


FILM_BEAT0 = DRIVE / 60                             # film beat 0 = source beat 276
START = src(276) - FILM_BEAT0
# At film beat 16 jump to source beat 372, the start of the drive's last 8-bar phrase,
# so source beat 404 lands on film beat 48: the frame where the mark locks.
OUTRO = src(372) + (MUSIC_CUT / 60 - (FILM_BEAT0 + 16 * SRC_BEAT))

HIT = {"stroke": 200, "flood": 550, "impact": 3, "wipe": 160, "tick": 1, "slot": 2,
       "shimmer": 6, "rise": 250}
LENGTH = {"stroke": .55, "flood": .8, "impact": 2.4, "wipe": .4, "tick": .12, "slot": .15,
          "shimmer": 1.5, "rise": .6}


def cue(name, frame, db, action, pan=0.0, speed=1.0):
    return st.Cue(str(SFX / f"{name}.wav"), int(frame), HIT[name], 0.0, LENGTH[name], db, action,
                  pan=pan, speed=speed)


def cues():
    out = [
        cue("stroke", 12, -21, "red stroke draws in", pan=0.35),
        cue("stroke", 24, -28, "gold stroke draws in", pan=-0.4, speed=1.2),
        cue("stroke", 36, -31, "thin gold stroke", pan=0.4, speed=1.4),
        cue("tick", 24, -34, "Tantangan hukum?"),
        cue("tick", 126, -34, "Hadapi dengan percaya diri.", speed=0.9),
        cue("flood", DRIVE - 5, -18, "red floods the frame"),
        cue("impact", DRIVE, -9, "the mark: N stroke locks"),
        cue("shimmer", DRIVE + 30, -27, "NIKODEMUS SILABAN & PARTNERS"),
        cue("tick", J(4), -32, "tagline line 1"),
        cue("tick", J(4.5), -33, "tagline line 2", speed=1.1),
        cue("tick", J(8) + 4, -33, "Mitra hukum yang"),
        cue("slot", J(9) + 4, -24, "individu"),
        cue("slot", J(10), -24, "perusahaan", speed=1.08),
        cue("slot", J(11), -24, "organisasi", speed=1.16),
        cue("tick", J(13) + 4, -33, "di seluruh Indonesia"),
    ]
    for end, dur, direction, color, width in WIPES:
        out.append(cue("wipe", end - 6, -21, "slash wipe", pan=0.3 * direction,
                       speed=1.0 if color == film.RED else 0.9))
    for k, at in enumerate(SERVICE_AT):
        out.append(cue("tick", at + 4, -27, f"service {k + 1} title", speed=0.8))
        for i in range(2):
            out.append(cue("tick", at + 14 + round(film.BEAT / 2) * i, -31,
                           f"service {k + 1} detail {i + 1}", speed=1.0 + 0.1 * i))
    out += [
        cue("rise", FOUNDER + 6, -22, "founder portrait rises"),
        cue("tick", FOUNDER + 10, -31, "Nikodemus Silaban"),
        cue("shimmer", CTA + 8, -27, "tanpa biaya."),
        cue("tick", J(42), -28, "phone"),
        cue("tick", J(43), -29, "email", speed=1.1),
        cue("tick", J(44), -30, "address", speed=1.2),
        cue("shimmer", J(45), -31, "lawfirmnsp.com", speed=1.2),
        cue("impact", LOCK, -11, "mark returns on the last downbeat"),
        cue("shimmer", LOCK + 4, -24, "mark settles"),
    ]
    return out


def bed():
    return st.music_cut(str(MUSIC), [(0, START), (MUSIC_CUT, OUTRO)], film.SECONDS, film.FPS)


def main():
    if not MUSIC.exists():
        sys.exit("Run fetch_assets.sh first.")
    st.finish(str(HERE / "out" / "picture.mp4"), str(HERE / "out" / "nsp-law-firm-30s-9x16.mp4"),
              film.SECONDS, film.FPS, bed=bed(), cues=cues(), ducks=[], fade=0.9,
              log=str(HERE / "out" / "cues.json"))
    print("out/nsp-law-firm-30s-9x16.mp4", round(START, 4), round(OUTRO, 4))


if __name__ == "__main__":
    main()
