from lib import *

# Серия 4 «Последний пассажир»: 23:40, дочь у двери, палец на кнопке, двойник в салоне.
rain = Rain(41, n=220, speed=(1100, 1700), length=(20, 40), slant=0.2)
drops_r = np.random.default_rng(7)
DROPS = drops_r.uniform(0, 1, (70, 3))


def glass_drops(img, t, strength=1.0):
    for i, (x, y, s) in enumerate(DROPS):
        r = int(3 + s * 7)
        yy = int((y * H + (20 + 120 * s) * t * (1 if s > 0.6 else 0.15)) % H)
        xx = int(x * W)
        cv2.circle(img, (xx, yy), r, mix(PAL['rain'], (255, 255, 255), 0.2), 1, AA)
        cv2.circle(img, (xx - r // 3, yy - r // 3), max(1, r // 3), (235, 230, 245), -1, AA)


def s1(t, d):  # 0–3.5 часы 23:40 и ладонь на стекле
    img = night_bg(4, horizon=900, moon=None)
    rain.draw(img, t + 10, 0.9)
    dash = np.array([[0, 820], [W, 880], [W, H], [0, H]], np.int32)
    cv2.fillPoly(img, [dash], C('#141019'), AA)
    cv2.rectangle(img, (190, 960), (530, 1110), C('#07060a'), -1, AA)
    blink = (t % 1.0) < 0.55
    txt = '23:40' if blink else '23 40'
    cv2.putText(img, txt, (215, 1075), cv2.FONT_HERSHEY_DUPLEX, 3.0, PAL['red'], 7, AA)
    glow(img, (360, 1035), 150, PAL['red'], 0.35)
    hit = t > 0.55
    shake = 0
    if hit:  # ладонь
        k = ease((t - 0.55) / 0.12)
        hx, hy = 360, 470
        palm = C('#4a3436')
        cv2.ellipse(img, (hx, hy), (int(95 * k), int(115 * k)), 0, 0, 360, palm, -1, AA)
        for j, (ox, ln) in enumerate([(-70, 120), (-28, 160), (14, 170), (54, 150), (100, 90)]):
            ang = -0.25 + j * 0.12
            x2 = hx + int((ox + math.sin(ang) * ln) * k)
            y2 = hy - int((60 + math.cos(ang) * ln) * k) + (60 if j == 4 else 0)
            cv2.line(img, (hx + int(ox * k), hy - int(40 * k)), (x2, y2), palm, int(34 * k) + 1, AA)
        shake = 14 * math.exp(-(t - 0.55) * 7) * math.sin((t - 0.55) * 60)
    glass_drops(img, t)
    return camera(img, 1.04, W / 2, H / 2, dx=shake, dy=shake * 0.5)


STOP = None


def s2(t, d):  # 3.5–15 остановка под фонарём, Мадина с зонтом
    global STOP
    if STOP is None:
        STOP = night_bg(5, horizon=720, moon=(180, 210), moon_r=48)
        cv2.rectangle(STOP, (0, 900), (W, H), C('#1b1722'), -1)
        cv2.line(STOP, (560, 300), (560, 960), C('#0e0c12'), 12, AA)
        cv2.line(STOP, (560, 305), (470, 305), C('#0e0c12'), 10, AA)
        cone = np.zeros_like(STOP)
        cv2.fillPoly(cone, [np.array([[470, 315], [250, 960], [690, 960]], np.int32)], C('#ffc98a'), AA)
        cone = cv2.GaussianBlur(cone, (0, 0), 25)
        cv2.addWeighted(STOP, 1, cone, 0.35, 0, dst=STOP)
        cv2.circle(STOP, (470, 318), 14, C('#fff1d0'), -1, AA)
        glow(STOP, (470, 318), 90, PAL['warm'], 0.6)
        # навес остановки и скамейка
        cv2.rectangle(STOP, (60, 600), (330, 620), C('#0e0c12'), -1)
        cv2.line(STOP, (80, 620), (80, 940), C('#0e0c12'), 8)
        cv2.line(STOP, (310, 620), (310, 940), C('#0e0c12'), 8)
        cv2.rectangle(STOP, (110, 850), (290, 866), C('#0e0c12'), -1)
    img = STOP.copy()
    sway = math.sin(t * 1.7) * 3
    person(img, 470, 960, 1.05, PAL['sil'], 'woman', head_dx=0.05)
    umbrella(img, int(470 + sway), 690, 110, C('#3b2c4a'), C('#0e0c12'))
    # рамка двери трамвая — смотрим изнутри
    frame = np.zeros_like(img)
    cv2.rectangle(frame, (0, 0), (W, H), (255, 255, 255), -1)
    cv2.rectangle(frame, (70, 140), (W - 70, H - 140), (0, 0, 0), -1, AA)
    img[frame[..., 0] > 0] = PAL['tram_dark']
    cv2.rectangle(img, (70, 140), (W - 70, H - 140), C('#5a2a32'), 10, AA)
    cv2.line(img, (W // 2, 140), (W // 2, H - 140), C('#5a2a32'), 10, AA)
    glass_drops(img, t)
    return camera(img, lerp(1.0, 1.12, ease(t / d)), 470, 700)


def s3(t, d):  # 15–29.5 палец над кнопкой, два письма
    img = vgrad(H, W, [(0, C('#100d15')), (1, C('#1d1822'))])
    cv2.rectangle(img, (0, 640), (W, H), C('#2a2532'), -1)
    cv2.rectangle(img, (0, 640), (W, 660), C('#3a3446'), -1)
    beat = 0.5 + 0.5 * math.cos(t * 2 * math.pi * 1.15) ** 8
    bx, by = 360, 930
    glow(img, (bx, by), 160, PAL['green'], 0.25 + 0.35 * beat)
    cv2.circle(img, (bx, by), 92, C('#1a1d1c'), -1, AA)
    cv2.circle(img, (bx, by), 74, mix(PAL['green'], (0, 0, 0), 0.35 - 0.3 * beat), -1, AA)
    cv2.circle(img, (bx, by), 74, C('#9ee8bf'), 3, AA)
    # стрелки «двери» на кнопке
    cv2.arrowedLine(img, (bx - 10, by), (bx - 50, by), C('#e9fff2'), 5, AA, tipLength=0.4)
    cv2.arrowedLine(img, (bx + 10, by), (bx + 50, by), C('#e9fff2'), 5, AA, tipLength=0.4)
    envelope(img, 130, 760, 150, 96)
    envelope(img, 600, 770, 150, 96)
    # дрожащий палец
    tremble = math.sin(t * 31) * 3 + math.sin(t * 17) * 2
    fy = int(lerp(420, 690, ease(t / 6)) + tremble)
    skin = PAL['skin']
    cv2.rectangle(img, (bx - 34 + int(tremble), -10), (bx + 34 + int(tremble), fy), skin, -1, AA)
    cv2.ellipse(img, (bx + int(tremble), fy), (34, 40), 0, 0, 180, skin, -1, AA)
    cv2.ellipse(img, (bx + int(tremble), fy - 10), (20, 22), 0, 0, 180, mix(skin, (255, 255, 255), 0.25), -1, AA)
    z = 1.0 + 0.05 * beat + 0.12 * ease(t / d)
    return camera(img, z, bx, 820)


def s4(t, d):  # 29.5–44.5 Мадина у стекла
    img = vgrad(H, W, [(0, C('#1a1424')), (0.5, C('#3a2638')), (1, C('#141018'))])
    glow(img, (560, 260), 300, PAL['warm'], 0.45)
    rain.draw(img, t + 30, 0.6)
    breath = math.sin(t * 1.2) * 6
    hx, hy, hr = person(img, 330, 1400, 3.1, PAL['sil'], 'woman', head_dx=0.0)
    cv2.circle(img, (hx, hy), hr, C('#6b4a3f'), 4, AA)
    # ладонь на стекле
    px, py = 560, int(820 + breath)
    cv2.ellipse(img, (px, py), (70, 85), 0, 0, 360, C('#4a3436'), -1, AA)
    for j in range(4):
        cv2.line(img, (px - 45 + j * 30, py - 50), (px - 55 + j * 34, int(py - 160 + abs(j - 1.5) * 18)), C('#4a3436'), 26, AA)
    # запотевшее стекло: мягкая белая дымка в углу
    fog = np.zeros_like(img)
    cv2.circle(fog, (int(px - 20), int(py - 40)), 170, (60, 58, 66), -1, AA)
    fog = cv2.GaussianBlur(fog, (0, 0), 40)
    img = cv2.add(img, fog)
    glass_drops(img, t)
    return camera(img, lerp(1.08, 1.0, ease(t / d)), W / 2, 700)


INTERIOR = None


def interior(lit=1.0):
    img = vgrad(H, W, [(0, C('#251c28')), (0.5, C('#3c2a32')), (1, C('#1c1519'))])
    vx, vy = W // 2, 520
    cv2.fillPoly(img, [np.array([[0, H], [vx - 60, vy + 60], [vx + 60, vy + 60], [W, H]], np.int32)], C('#2d2226'), AA)
    for k in range(1, 7):  # ряды сидений в перспективе
        f = 1 / (1 + k * 0.55)
        y = int(vy + 60 + (H - vy) * f * 0.9)
        sw, sh = int(260 * f), int(260 * f)
        for side in (-1, 1):
            x = int(vx + side * (90 + 520 * f) * 0.75)
            cv2.rectangle(img, (x - sw // 2, y - sh), (x + sw // 2, y), C('#7f3a44'), -1, AA)
            cv2.rectangle(img, (x - sw // 2, y - sh), (x + sw // 2, y - sh + max(3, sh // 6)), C('#9b4a52'), -1, AA)
    for k in range(5):  # лампы на потолке
        f = 1 / (1 + k * 0.6)
        y = int(vy - 40 - 420 * f)
        cv2.rectangle(img, (vx - int(160 * f), y), (vx + int(160 * f), y + int(16 * f) + 2), C('#ffe9c0'), -1, AA)
        glow(img, (vx, y), 160 * f, PAL['warm'], 0.25 * lit)
    # последнее сиденье в глубине
    cv2.rectangle(img, (vx - 110, vy - 60), (vx + 110, vy + 60), C('#6b3039'), -1, AA)
    return img


def s5(t, d):  # 44.5–55.5 зеркало: салон уже не пустой
    global INTERIOR
    if INTERIOR is None:
        INTERIOR = interior()
    img = night_bg(6, horizon=860, moon=(160, 200), moon_r=50)
    rain.draw(img, t + 50, 0.9)
    glass_drops(img, t)
    mw, mh = 560, 300
    mir = cv2.resize(INTERIOR[340:340 + 600, :], (mw, mh))
    mir = cv2.flip(mir, 1)
    a = clamp01((t - 3.0) / 5.0)
    if a > 0:
        fig = mir.copy()
        person(fig, mw // 2, 210, 0.55, C('#120e16'), 'old')
        mir = cv2.addWeighted(mir, 1 - a, fig, a, 0)
    mask = np.zeros((mh, mw), np.uint8)
    cv2.rectangle(mask, (20, 0), (mw - 20, mh), 255, -1)
    cv2.circle(mask, (20, 20), 20, 255, -1)
    x0, y0 = (W - mw) // 2, 260
    cv2.rectangle(img, (x0 - 14, y0 - 14), (x0 + mw + 14, y0 + mh + 14), C('#0c0a10'), -1, AA)
    paste(img, mir, x0, y0)
    cv2.line(img, (W // 2, 0), (W // 2, y0 - 14), C('#0c0a10'), 14)
    z = lerp(1.0, 1.55, ease((t - 2.5) / 7))
    return camera(img, z, W / 2, y0 + mh * 0.6)


def s6(t, d):  # 55.5–60 двойник на последнем сиденье качает головой
    global INTERIOR
    if INTERIOR is None:
        INTERIOR = interior()
    img = INTERIOR.copy()
    flick = 1.0 if int(t * 7) % 9 else 0.55
    shake = math.sin(t * 9) * 0.9 if 0.8 < t < 3.2 else 0
    person(img, W // 2, 620, 0.9, C('#120e16'), 'old', head_dx=shake)
    img = fade(img, flick)
    z = lerp(1.2, 2.2, ease(t / 3.0))
    img = camera(img, z, W / 2, 520)
    return fade(img, 1 - ease((t - 4.1) / 0.4))


SCENES = [(0, 3.5, s1), (3.5, 15, s2), (15, 29.5, s3), (29.5, 44.5, s4), (44.5, 55.5, s5), (55.5, 60, s6)]
RAIN_ON = {s2}
