import sys, time
sys.path.insert(0, '/home/user/cinetic/wtc-film/film')
import numpy as np, cv2 as cv
from scenes import *
times = [float(x) for x in sys.argv[2:]]
out = []
t0 = time.time()
for t in times:
    f = int(round(t * FPS))
    out.append(cv.resize(frame(f), (640, 360), interpolation=cv.INTER_AREA))
print('per frame', (time.time() - t0) / len(times))
cols = 3
while len(out) % cols: out.append(np.zeros_like(out[0]))
rows = [np.concatenate(out[i:i + cols], 1) for i in range(0, len(out), cols)]
cv.imwrite(sys.argv[1], cv.cvtColor(np.concatenate(rows, 0), cv.COLOR_RGB2BGR))
