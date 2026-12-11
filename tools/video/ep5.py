from lib import *
import ep3, ep4

# Серия 5 «Открытые двери»: двойник, решение, двери открываются, конверт на имя Мадины.
rain = Rain(51, n=200, speed=(1100, 1700), length=(20, 40), slant=0.2)


def s1(t, d):  # 0–3.5 лицо двойника, полоса света
    img = vgrad(H, W, [(0, C('#120e16')), (1, C('#1e1620'))])
    hx, hy, hr = person(img, W // 2, 1500, 4.2, C('#231b26'), 'old')
    # полоса света проходит по лицу
    sx = int(lerp(-300, W + 300, ease(t / 3.2)))
    band = np.zeros_like(img)
    cv2.fillPoly(band, [np.array([[sx - 90, 0], [sx + 30, 0], [sx + 230, H], [sx + 110, H]], np.int32)], C('#ffcf96'), AA)
    band = cv2.GaussianBlur(band, (0, 0), 30)
    face = np.zeros(img.shape[:2], np.uint8)
    person(face, W // 2, 1500, 4.2, 255, 'old')
    lit = cv2.multiply(band, np.dstack([face] * 3), scale=1 / 255)
    img = cv2.addWeighted(img, 1, lit, 0.7, 0)
    # контровой свет по краю головы и плеч
    edge = cv2.Canny(face, 50, 150)
    edge = cv2.GaussianBlur(edge, (0, 0), 2)
    rim = np.dstack([edge] * 3)
    img = cv2.add(img, cv2.multiply(rim, np.full_like(rim, PAL['warm']), scale=0.6 / 255))
    return camera(img, lerp(1.0, 1.08, t / d), hx, hy)


DOORS = None


def door_view(open_k=0.0, madina_k=0.0, blur=0):
    """Вид изнутри на двери: за стеклом остановка с Мадиной."""
    global DOORS
    if DOORS is None:
        ep4.s2(0, 1)  # строит фон остановки
        DOORS = ep4.STOP.copy()
    out = DOORS.copy()
    mx = 470
    if madina_k > 0:  # Мадина подходит к двери
        sc = lerp(1.05, 2.0, madina_k)
        mx = int(lerp(470, W // 2, madina_k))
    else:
        sc = 1.05
    person(out, mx, int(lerp(960, 1250, madina_k)), sc, PAL['sil'], 'woman')
    if madina_k < 0.8:  # у двери зонт опускается
        umbrella(out, mx, int(lerp(690, 560, madina_k) + madina_k * 300), int(110 * sc / 1.05), C('#3b2c4a'), C('#0e0c12'))
    if blur:
        out = cv2.GaussianBlur(out, (0, 0), blur)
    # створки
    gap = int(open_k * (W // 2 - 40))
    for side in (-1, 1):
        x_in = W // 2 + side * gap
        x_out = 0 if side < 0 else W
        lo, hi = min(x_in, x_out), max(x_in, x_out)
        if hi - lo < 4:
            continue
        panel = out[:, lo:hi].copy()
        frame = np.full_like(panel, PAL['tram_dark'])
        inner = (slice(140, H - 140), slice(40 if side < 0 else 10, (hi - lo) - (10 if side < 0 else 40)))
        frame[inner] = panel[inner]
        if open_k > 0:  # створка уезжает, за ней снова улица
            pass
        out[:, lo:hi] = frame
        cv2.rectangle(out, (lo + (40 if side < 0 else 10), 140), (hi - (10 if side < 0 else 40), H - 140), C('#5a2a32'), 8, AA)
    if open_k > 0:
        cv2.rectangle(out, (W // 2 - gap, 0), (W // 2 + gap, H), (0, 0, 0), 0)
    return out


def s2(t, d):  # 3.5–15 двойник на переднем плане, Мадина за стеклом
    img = door_view(0, 0, blur=5)
    rain.draw(img, t, 0.5)
    ep4.glass_drops(img, t)
    nod = math.sin(t * 0.9) * 0.05
    person(img, 150, 1520, 3.6, C('#100c14'), 'old', head_dx=nod)
    return camera(img, lerp(1.0, 1.06, ease(t / d)), W / 2, H / 2)


PH = None


def s3(t, d):  # 15–29.5 фото в руке → фокус на Мадину
    global PH
    if PH is None:
        PH = ep3.photo_card(340, 440, False)
    k = ease((t - 6) / 3)
    img = door_view(0, 0, blur=int(lerp(9, 0, k)) or 0)
    ep4.glass_drops(img, t)
    ph = PH if k < 0.5 else cv2.GaussianBlur(PH, (0, 0), lerp(0, 7, k))
    y0 = int(lerp(700, 860, k))
    cv2.ellipse(img, (210, y0 + 430), (120, 70), 0, 0, 360, PAL['skin'], -1, AA)  # рука
    paste(img, ph, 40, y0)
    cv2.ellipse(img, (200, y0 + 400), (70, 40), -20, 0, 360, mix(PAL['skin'], (0, 0, 0), 0.1), -1, AA)
    return camera(img, lerp(1.0, 1.1, ease(t / d)), lerp(210, 470, k), lerp(900, 700, k))


def s4(t, d):  # 29.5–44.5 нажатие, двери открываются, Мадина входит, объятие
    press = ease((t - 0.8) / 0.4)
    open_k = ease((t - 1.4) / 2.5)
    walk = ease((t - 4.0) / 4.0)
    img = door_view(open_k, walk, 0)
    rain.draw(img, t, 0.9 * (1 - 0.5 * walk))
    warm = ease((t - 8.0) / 4.0)
    if warm > 0:  # кондуктор выходит навстречу, объятие
        cx = int(lerp(W + 250, W // 2 + 120, ease((t - 8.0) / 2.5)))
        hx, hy, hr = person(img, cx, 1500, 2.6, C('#2a2030'), 'man', head_dx=-0.35)
        cv2.circle(img, (hx, hy), hr, mix(PAL['warm'], (0, 0, 0), 0.3), 3, AA)
        # руки обнимают
        hug = ease((t - 10.0) / 1.2)
        if hug > 0:
            cv2.ellipse(img, (W // 2 - 10, 960), (int(170 * hug), 46), -8, 180, 360, C('#2a2030'), 40, AA)
        glow(img, (W // 2 + 40, 760), 380, PAL['warm'], 0.45 * warm)
    if t < 1.6:  # вспышка кнопки
        glow(img, (W // 2, 1100), 220, PAL['green'], 0.6 * press)
    return camera(img, lerp(1.0, 1.08, ease(t / d)), W / 2, 760)


def s5(t, d):  # 44.5–55.5 пустое сиденье, конверт
    img = ep4.interior()
    vx, vy = W // 2, 520
    k = ease((t - 1.0) / 2.0)
    glow(img, (vx, vy + 10), 120 * (0.4 + k), PAL['gold'], 0.6 * (0.4 + 0.6 * k))
    envelope(img, vx, vy + 15, 90, 58)
    z = lerp(1.0, 2.6, ease(t / d))
    return camera(img, z, vx, vy + 15)


def s6(t, d):  # 55.5–60 руки Мадины, конверт с её именем
    img = vgrad(H, W, [(0, C('#2a1e26')), (1, C('#140f14'))])
    glow(img, (W // 2, 560), 420, PAL['warm'], 0.35)
    for side in (-1, 1):  # кисти за конвертом
        cv2.ellipse(img, (W // 2 + side * 250, 860), (95, 150), side * 20, 0, 360, PAL['skin'], -1, AA)
        cv2.line(img, (W // 2 + side * 300, 960), (W // 2 + side * 380, H + 50), PAL['skin'], 120, AA)
    envelope(img, W // 2, 640, 520, 340)
    ink = C('#3a2a52')
    scribble(img, W // 2 - 150, 520, 300, clamp01(t / 2.2), ink, 77, amp=12, thick=5, period=22)  # «Мадина»
    pulse = 0.5 + 0.5 * math.sin(t * 6)
    glow(img, (W // 2, 674), 50, PAL['seal'], 0.4 * pulse)
    for side in (-1, 1):  # большие пальцы поверх конверта
        cv2.ellipse(img, (W // 2 + side * 236, 650), (24, 58), side * -12, 0, 360, mix(PAL['skin'], (255, 255, 255), 0.08), -1, AA)
    img = camera(img, lerp(1.0, 1.35, ease(t / 4.0)), W // 2, 600)
    return fade(img, 1 - ease((t - 4.1) / 0.4))


SCENES = [(0, 3.5, s1), (3.5, 15, s2), (15, 29.5, s3), (29.5, 44.5, s4), (44.5, 55.5, s5), (55.5, 60, s6)]
RAIN_ON = set()
