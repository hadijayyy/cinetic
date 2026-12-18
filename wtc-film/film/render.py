"""Render the picture: python render.py [first_frame last_frame] -> out/seg_*.mp4 then out/picture.mp4"""
import sys, os, subprocess, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
CH = 150


def seg(i):
    from scenes import frame, W, H, FPS
    path = f"{OUT}/seg_{i:03d}.mp4"
    if os.path.exists(path):
        return i
    tmp = path + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                          "-c:v", "libx264", "-preset", "fast", "-crf", "13", "-g", "60", "-colorspace", "bt709",
                          "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", tmp],
                         stdin=subprocess.PIPE)
    for f in range(i * CH, min((i + 1) * CH, N)):
        p.stdin.write(frame(f).tobytes())
    p.stdin.close(); p.wait()
    os.rename(tmp, path)
    return i


if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 3600
    globals()["N"] = N
    os.makedirs(OUT, exist_ok=True)
    n = -(-N // CH)
    t0 = time.time()
    with Pool(4) as pool:
        for i in pool.imap_unordered(seg, range(n)):
            print(f"seg {i} done  {time.time() - t0:.0f}s", flush=True)
    with open(f"{OUT}/list.txt", "w") as fh:
        for i in range(n):
            fh.write(f"file 'seg_{i:03d}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{OUT}/list.txt",
                    "-c", "copy", f"{OUT}/picture.mp4"], check=True)
    print("picture ready", time.time() - t0)
