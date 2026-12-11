import sys, importlib, os, time
from lib import *

ep = importlib.import_module(sys.argv[1])
mode = sys.argv[2]
out = sys.argv[3]
os.makedirs(out, exist_ok=True)
DIP = 0.18  # короткий провал в чёрное на стыке сцен


def frame(scene, t, d, gt):
    start, end, fn = scene
    img = fn(t, d)
    if fn in getattr(ep, 'RAIN_ON', set()):
        ep.rain.draw(img, gt, 0.8)
    img = vignette(img)
    f = min(1.0, (t + 1 / FPS) / DIP if start > 0 else 1.0, (d - t) / DIP if end < 60 else 1.0)
    return fade(img, f)


if mode == 'stills':
    for s in sys.argv[4].split(','):
        gt = float(s)
        sc = next(x for x in ep.SCENES if x[0] <= gt < x[1])
        cv2.imwrite(f'{out}/t{gt:05.1f}.png', frame(sc, gt - sc[0], sc[1] - sc[0], gt))
else:
    parts = []
    for i, sc in enumerate(ep.SCENES):
        f0, f1 = round(sc[0] * FPS), round(sc[1] * FPS)
        path = f'{out}/scene{i}.mp4'
        parts.append(path)
        w = Writer(path)
        t0 = time.time()
        for n in range(f0, f1):
            gt = n / FPS
            w.write(frame(sc, gt - sc[0], sc[1] - sc[0], gt))
        w.close()
        print(sys.argv[1], 'scene', i, f1 - f0, 'frames', round(time.time() - t0, 1), 's', flush=True)
    with open(f'{out}/list.txt', 'w') as fh:
        fh.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
