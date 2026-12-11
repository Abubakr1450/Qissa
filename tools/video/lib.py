import math, subprocess, os
import numpy as np, cv2

W, H, FPS = 720, 1280, 30
AA = cv2.LINE_AA


def C(hexs):
    h = hexs.lstrip('#')
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (b, g, r)


PAL = dict(
    ink=C('#111018'), sky_top=C('#16121f'), sky_mid=C('#2b2138'), sky_low=C('#4d2d45'),
    moon=C('#dcbf9f'), gold=C('#f5ca79'), cream=C('#f3e3c4'), paper=C('#e9d6b0'),
    bld1=C('#352e4a'), bld2=C('#282237'), win=C('#e8b765'), tram=C('#b4565a'), tram_dark=C('#7f3a44'),
    sil=C('#1a1524'), sil2=C('#241d30'), seal=C('#b2414a'), rain=C('#9d93b8'), wood=C('#2e221f'),
    metal=C('#3b4257'), warm=C('#ffb86b'), skin=C('#6e4f46'), green=C('#59c48a'), red=C('#e0564f'),
)


def lerp(a, b, t):
    return a + (b - a) * t


def clamp01(x):
    return max(0.0, min(1.0, x))


def ease(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def mix(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def vgrad(h, w, stops):
    """stops: list of (pos 0..1, bgr)."""
    ys = np.linspace(0, 1, h)
    img = np.zeros((h, w, 3), np.uint8)
    col = np.zeros((h, 3), np.float32)
    for ch in range(3):
        col[:, ch] = np.interp(ys, [s[0] for s in stops], [s[1][ch] for s in stops])
    img[:] = col[:, None, :].astype(np.uint8)
    return img


def glow(img, center, radius, color, strength=0.6):
    """Soft additive radial glow (drawn small, upscaled)."""
    h, w = img.shape[:2]
    s = 4
    small = np.zeros((h // s, w // s, 3), np.uint8)
    cv2.circle(small, (int(center[0] / s), int(center[1] / s)), max(1, int(radius / s)), color, -1, AA)
    k = max(3, int(radius / s) | 1)
    small = cv2.GaussianBlur(small, (0, 0), k / 1.5)
    big = cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
    cv2.addWeighted(img, 1.0, big, strength, 0, dst=img)
    return img


def stars(img, seed, n, ymax):
    r = np.random.default_rng(seed)
    for _ in range(n):
        x, y = int(r.uniform(0, img.shape[1])), int(r.uniform(0, ymax))
        v = int(r.uniform(90, 200))
        cv2.circle(img, (x, y), 1, (v, v, v), -1, AA)


def city(img, seed, base_y, color, wincolor, hmin=120, hmax=360, lit=0.25):
    r = np.random.default_rng(seed)
    x = -20
    w = img.shape[1]
    while x < w + 20:
        bw = int(r.uniform(60, 130))
        bh = int(r.uniform(hmin, hmax))
        cv2.rectangle(img, (x, base_y - bh), (x + bw, base_y + 400), color, -1)
        for wy in range(base_y - bh + 18, base_y - 10, 30):
            for wx in range(x + 12, x + bw - 14, 24):
                if r.random() < lit:
                    cv2.rectangle(img, (wx, wy), (wx + 9, wy + 13), wincolor, -1)
        x += bw + int(r.uniform(-10, 8))


def night_bg(seed=1, horizon=760, moon=(530, 250), moon_r=70):
    img = vgrad(H, W, [(0, PAL['sky_top']), (0.35, PAL['sky_mid']), (0.62, PAL['sky_low']), (1, PAL['ink'])])
    stars(img, seed, 90, horizon - 200)
    if moon:
        glow(img, moon, moon_r * 2.2, PAL['moon'], 0.25)
        cv2.circle(img, moon, moon_r, PAL['moon'], -1, AA)
    city(img, seed + 10, horizon, PAL['bld1'], mix(PAL['win'], PAL['bld1'], 0.35), 160, 420, 0.15)
    city(img, seed + 20, horizon + 60, PAL['bld2'], PAL['win'], 100, 300, 0.22)
    return img


class Rain:
    def __init__(self, seed, n=160, speed=(900, 1500), length=(16, 34), slant=0.18, color=None, thick=1):
        r = np.random.default_rng(seed)
        self.x = r.uniform(-100, W + 100, n)
        self.y = r.uniform(0, H, n)
        self.v = r.uniform(*speed, n)
        self.l = r.uniform(*length, n)
        self.slant = slant
        self.color = color or PAL['rain']
        self.thick = thick

    def draw(self, img, t, alpha=1.0):
        col = tuple(int(c * alpha) for c in self.color)
        ys = (self.y + self.v * t) % (H + 80) - 40
        xs = self.x + self.slant * ys
        for x, y, l in zip(xs, ys, self.l):
            cv2.line(img, (int(x), int(y)), (int(x + self.slant * l), int(y + l)), col, self.thick, AA)


def person(img, cx, base_y, scale, color, kind='man', head_dx=0.0, rim=None):
    """Flat silhouette in the series' style: round head, bell body. base_y = bottom of body."""
    s = scale
    head_r = int(34 * s)
    body_w = int(120 * s)
    body_h = int(170 * s)
    if kind == 'child':
        head_r, body_w, body_h = int(26 * s), int(80 * s), int(105 * s)
    top = base_y - body_h
    pts = np.array([[cx - body_w // 2, base_y], [cx - body_w // 3, top + body_h * 0.35],
                    [cx - body_w // 5, top], [cx + body_w // 5, top],
                    [cx + body_w // 3, top + body_h * 0.35], [cx + body_w // 2, base_y]], np.int32)
    cv2.fillPoly(img, [pts], color, AA)
    hx, hy = int(cx + head_dx * head_r), int(top - head_r * 0.85)
    if kind == 'woman':  # long hair
        hair = np.array([[hx - head_r * 1.15, hy], [hx - head_r * 1.1, hy + head_r * 2.2],
                         [hx + head_r * 1.1, hy + head_r * 2.2], [hx + head_r * 1.15, hy]], np.int32)
        cv2.fillPoly(img, [hair], color, AA)
    cv2.circle(img, (hx, hy), head_r, color, -1, AA)
    if kind == 'old':  # cap brim
        cv2.ellipse(img, (hx, hy - int(head_r * 0.55)), (int(head_r * 1.25), int(head_r * 0.35)), 0, 180, 360, color, -1, AA)
    if rim:
        cv2.circle(img, (hx, hy), head_r, rim, max(1, int(2 * s)), AA)
    return (hx, hy, head_r)


def umbrella(img, cx, cy, r, color, handle_color):
    cv2.ellipse(img, (cx, cy), (r, int(r * 0.75)), 0, 180, 360, color, -1, AA)
    for k in range(-2, 3):
        cv2.ellipse(img, (cx + int(k * r * 0.4), cy), (int(r * 0.2), int(r * 0.12)), 0, 0, 180, color, -1, AA)
    cv2.line(img, (cx, cy), (cx, cy + int(r * 1.1)), handle_color, 4, AA)


def envelope(img, cx, cy, w, h, color=None, seal=True, shade=None):
    color = color or PAL['paper']
    shade = shade or mix(color, (0, 0, 0), 0.22)
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    cv2.rectangle(img, (x0, y0), (x0 + int(w), y0 + int(h)), color, -1, AA)
    flap = np.array([[x0, y0], [cx, cy + h * 0.12], [x0 + w, y0]], np.int32)
    cv2.fillPoly(img, [flap], shade, AA)
    cv2.line(img, (x0, y0 + int(h)), (int(cx), int(cy + h * 0.05)), shade, 2, AA)
    cv2.line(img, (x0 + int(w), y0 + int(h)), (int(cx), int(cy + h * 0.05)), shade, 2, AA)
    if seal:
        cv2.circle(img, (int(cx), int(cy + h * 0.1)), int(h * 0.11), PAL['seal'], -1, AA)
        cv2.circle(img, (int(cx), int(cy + h * 0.1)), int(h * 0.07), mix(PAL['seal'], (255, 255, 255), 0.2), 2, AA)


def scribble(img, x, y, width, progress, color, seed=0, amp=9, thick=3, period=18):
    """Handwriting-like line, drawn up to progress (0..1)."""
    r = np.random.default_rng(seed)
    n = max(2, int(width / 3 * clamp01(progress)))
    pts = []
    ph = r.uniform(0, 6)
    for i in range(n):
        xx = x + i * 3
        loop = math.sin(i * 3 / period * 2 * math.pi + ph)
        yy = y + amp * loop * (0.6 + 0.4 * math.sin(i * 0.21 + ph)) - (amp * 0.9 if (i // 11) % 5 == 2 and loop > 0.6 else 0)
        pts.append((xx, yy))
        if (i % 37) == 36:  # word gap
            pts.append(None)
    seg = []
    for p in pts:
        if p is None:
            if len(seg) > 1:
                cv2.polylines(img, [np.array(seg, np.int32)], False, color, thick, AA)
            seg = []
        else:
            seg.append(p)
    if len(seg) > 1:
        cv2.polylines(img, [np.array(seg, np.int32)], False, color, thick, AA)


def paste_scaled_x(dst, src, cx, cy, sx):
    """Paste src scaled horizontally by sx (0..1) centered at cx,cy (card flip)."""
    h, w = src.shape[:2]
    nw = max(2, int(w * abs(sx)))
    part = cv2.resize(src, (nw, h), interpolation=cv2.INTER_AREA)
    x0, y0 = int(cx - nw / 2), int(cy - h / 2)
    x1, y1 = x0 + nw, y0 + h
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(dst.shape[1], x1), min(dst.shape[0], y1)
    dst[dy0:dy1, dx0:dx1] = part[dy0 - y0:dy1 - y0, dx0 - x0:dx1 - x0]


def paste(dst, src, x0, y0, mask=None):
    h, w = src.shape[:2]
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(dst.shape[1], x0 + w), min(dst.shape[0], y0 + h)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    s = src[dy0 - y0:dy1 - y0, dx0 - x0:dx1 - x0]
    if mask is None:
        dst[dy0:dy1, dx0:dx1] = s
    else:
        m = mask[dy0 - y0:dy1 - y0, dx0 - x0:dx1 - x0]
        region = dst[dy0:dy1, dx0:dx1]
        np.copyto(region, s, where=m[..., None] > 0)


def camera(img, zoom=1.0, cx=None, cy=None, dx=0.0, dy=0.0, rot=0.0):
    cx = W / 2 if cx is None else cx
    cy = H / 2 if cy is None else cy
    M = cv2.getRotationMatrix2D((cx, cy), rot, zoom)
    M[0, 2] += (W / 2 - cx) + dx
    M[1, 2] += (H / 2 - cy) + dy
    if zoom >= 1 and rot == 0:  # не выходим за край картинки
        M[0, 2] = min(0, max(W - W * zoom, M[0, 2]))
        M[1, 2] = min(0, max(H - H * zoom, M[1, 2]))
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


_vig = None


def vignette(img, strength=0.55):
    global _vig
    if _vig is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)
        m = np.clip(1 - strength * d ** 2.2, 0, 1)
        _vig = (np.dstack([m] * 3) * 255).astype(np.uint8)
    return cv2.multiply(img, _vig, scale=1 / 255)


def fade(img, f):
    if f >= 0.999:
        return img
    return cv2.convertScaleAbs(img, alpha=max(0.0, f))


class Writer:
    def __init__(self, path):
        self.tmp = path[:-4] + '.part.mp4'
        self.path = path
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}',
                                   '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24',
                                   '-pix_fmt', 'yuv420p', '-g', '60', '-tune', 'animation', self.tmp], stdin=subprocess.PIPE)

    def write(self, img):
        self.p.stdin.write(img.tobytes())

    def close(self):
        self.p.stdin.close()
        if self.p.wait() == 0:
            os.replace(self.tmp, self.path)
        else:
            raise RuntimeError('ffmpeg failed ' + self.path)
