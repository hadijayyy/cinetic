"""Score and sound design for the film. Run after film.py picture and sfx.py.

    python mix.py                      -> out/tonal-same-invitation.mp4, out/cues.json
    python mix.py --premix work/premix.wav   (inspect the mix without encoding)

The music is "Wonderful" by Scott Buckley (CC BY 4.0). It is not stored in the repository:
fetch it with fetch_music.sh, which checks the SHA-256 recorded in credits.md.
"""

import sys
from pathlib import Path

import numpy as np

import film
from film import (B, CLICK_CHIP, CLICK_FRIEND, COMPARE, FORMAL_MARKS, FORMAL_TOK, LOCK, OUTRO,
                  PAIRS, PLAN_AT, REPLY_AT, RETYPE, SEND, SWAP, ZOOM_IN, ZOOM_OUT, st)

HERE = Path(__file__).resolve().parent
MUSIC = HERE / "audio" / "music" / "wonderful.mp3"
SFX = HERE / "audio" / "sfx"

# Beat j of the recording sits at 1.680385 s + j * 60/70 s (measured with rhythm.py at 140 BPM).
# Film beat j sits at 0.05 s + j * 60/70 s. The outro starts on source beat 144, film beat 16,
# so the final chord (source beat 148) lands on film beat 20 = frame 1032, where the mark locks.
FIRST = 1.680385 - 0.05
OUTRO_SRC = OUTRO / 60 + (1.680385 + 128 * 60 / 70 - 0.05)

# Contact of each synthesized effect inside its file, in milliseconds (see sfx.py).
HIT = {"tick": 0.6, "click": 1.0, "pop": 3.0, "bubble": 4.0, "swipe": 40, "whoosh_in": 420,
       "whoosh_out": 100, "drop": 45, "flip": 1.5, "slide": 160, "send": 210, "bloom": 4.0}
LENGTH = {"tick": .03, "click": .06, "pop": .12, "bubble": .2, "swipe": .16, "whoosh_in": .6,
          "whoosh_out": .7, "drop": .22, "flip": .9, "slide": .45, "send": .32, "bloom": 1.6}


def cue(name, frame, db, action, pan=0.0, speed=1.0):
    return st.Cue(str(SFX / f"{name}.wav"), int(frame), HIT[name], 0.0, LENGTH[name], db, action,
                  pan=pan, speed=speed)


def x_pan(x):
    return round(0.6 * (2 * x / 1920 - 1), 3)


def cues():
    out = []
    # The formal translation arrives word by word in the right-hand column.
    n = 0
    for line in FORMAL_TOK:
        for _ in line:
            f = round(4 + n * 3.6 + 2)
            out.append(cue("tick", f, -35, f"word {n + 1} appears", pan=x_pan(1180),
                           speed=(0.92, 1.0, 1.08)[n % 3]))
            n += 1
    out.append(cue("pop", B[2], -27, "Formal pill", pan=x_pan(1510)))
    for i, f in sorted(FORMAL_MARKS.items(), key=lambda kv: kv[1]):
        out.append(cue("swipe", f + 4, -30, f"formal underline, line {i + 1}", pan=x_pan(1150)))
    out += [
        cue("click", CLICK_CHIP, -17, "open the recipient menu", pan=x_pan(770)),
        cue("pop", CLICK_CHIP + 2, -33, "menu opens", pan=x_pan(870), speed=1.3),
        cue("click", CLICK_FRIEND, -15, "choose Jonas, a friend", pan=x_pan(838)),
        cue("pop", CLICK_FRIEND + 5, -26, "Friendly pill", pan=x_pan(1510)),
        cue("whoosh_in", ZOOM_IN[1] - 3, -21, "zoom into the question"),
        cue("drop", SWAP - 9, -27, "Haben Sie falls away", pan=-0.15),
        cue("flip", SWAP, -11, "Hast du lands, Zeit? holds"),
        cue("whoosh_out", ZOOM_OUT[0] + 6, -23, "back to the whole message"),
    ]
    for k, (i, f) in enumerate(sorted(RETYPE.items(), key=lambda kv: kv[1])):
        out.append(cue("pop", f + 9, -29, f"line {i + 1} retyped", pan=x_pan(1150),
                       speed=(1.25, 1.4, 1.3, 1.15)[k]))
    for k, f in enumerate(PLAN_AT):
        out.append(cue("swipe", f + 4, -31, f"plan word {k + 1} highlighted", speed=0.85))
    slide = cue("slide", COMPARE + 8, -22, "formal card slides in beside the friendly one")
    out.append(slide.follow([(COMPARE, -300), (COMPARE + 22, 600)], width=1920, reach=0.6))
    for k, (i, f) in enumerate(PAIRS):
        out.append(cue("tick", f + 3, -31, f"pair {k + 1} compared", speed=0.8 + 0.06 * k))
    leave = cue("slide", OUTRO + 8, -25, "formal card leaves", speed=1.1)
    out.append(leave.follow([(OUTRO, 600), (OUTRO + 20, -380)], width=1920, reach=0.6))
    out += [
        cue("click", SEND, -15, "Send", pan=x_pan(1500)),
        cue("send", SEND + 16, -21, "the message becomes a chat bubble", pan=x_pan(1200)),
        cue("bubble", REPLY_AT + 2, -16, "Jonas replies", pan=x_pan(700)),
        cue("pop", REPLY_AT + 26, -33, "English gloss under the reply", pan=x_pan(700), speed=1.5),
        cue("drop", 992, -31, "chat clears", pan=x_pan(700)),
        cue("bloom", LOCK, -14, "mark locks on the final chord"),
        cue("swipe", LOCK + 12, -35, "wordmark arrives", speed=0.7),
    ]
    return out


DUCKS = [(SWAP, 0.12, 0.35, 3.5), (CLICK_FRIEND, 0.06, 0.25, 1.5)]


def bed():
    return st.music_cut(str(MUSIC), [(0, FIRST), (OUTRO, OUTRO_SRC)], film.SECONDS, film.FPS)


def main():
    if not MUSIC.exists():
        sys.exit("Run fetch_music.sh first.")
    cs = cues()
    music = bed()
    if "--premix" in sys.argv:
        from scipy.io import wavfile
        out = Path(sys.argv[sys.argv.index("--premix") + 1])
        mix = st.mix_audio(film.SECONDS, film.FPS, music, cs, DUCKS)
        out.parent.mkdir(parents=True, exist_ok=True)
        wavfile.write(out, 48000, np.asarray(mix, "f4"))
        print(out)
        return
    late = [(c.action, c.contact(fps=film.FPS)["peak_ms"]) for c in cs
            if c.contact(fps=film.FPS)["status"] == "isolated"]
    print("isolated contacts, peak ms after the picture mark:",
          max(late, key=lambda x: abs(x[1])))
    st.finish(str(HERE / "out" / "picture.mp4"), str(HERE / "out" / "tonal-same-invitation.mp4"),
              film.SECONDS, film.FPS, bed=music, cues=cs, ducks=DUCKS,
              log=str(HERE / "out" / "cues.json"))
    print("out/tonal-same-invitation.mp4")


if __name__ == "__main__":
    main()
