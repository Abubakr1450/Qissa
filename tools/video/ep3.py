from lib import *

# Серия 3 «Обратная сторона»: фото, почерк, два противоречащих письма, шкафчик.
rain = Rain(31, n=120, speed=(700, 1100), length=(10, 22), slant=0.12)
dust_r = np.random.default_rng(5)
DUST = dust_r.uniform(0, 1, (40, 4))


def family_photo(w, h, warm=1.0):
    """Снимок: семейный стол, старший кондуктор, взрослая дочь, ребёнок."""
    img = vgrad(h, w, [(0, C('#4a2f35')), (0.6, C('#6b4238')), (1, C('#3a2526'))])
    cv2.rectangle(img, (int(w * 0.62), int(h * 0.12)), (int(w * 0.9), int(h * 0.42)), C('#2a2238'), -1)
    cv2.rectangle(img, (int(w * 0.62), int(h * 0.12)), (int(w * 0.9), int(h * 0.42)), C('#8a5d48'), 4)
    glow(img, (int(w * 0.35), int(h * 0.18)), w * 0.3, PAL['warm'], 0.45 * warm)
    cv2.circle(img, (int(w * 0.35), int(h * 0.18)), int(w * 0.04), C('#ffe0a8'), -1, AA)
    sil = C('#2a1c22')
    person(img, int(w * 0.25), int(h * 0.78), w / 520, sil, 'old')
    person(img, int(w * 0.58), int(h * 0.78), w / 560, sil, 'woman')
    person(img, int(w * 0.8), int(h * 0.8), w / 520, sil, 'child')
    cv2.ellipse(img, (w // 2, int(h * 0.86)), (int(w * 0.55), int(h * 0.12)), 0, 0, 360, C('#8c3d3a'), -1, AA)
    cv2.ellipse(img, (w // 2, int(h * 0.86)), (int(w * 0.55), int(h * 0.12)), 0, 0, 360, PAL['gold'], 3, AA)
    for k, xx in enumerate([0.3, 0.5, 0.7]):
        cv2.ellipse(img, (int(w * xx), int(h * 0.85)), (int(w * 0.07), int(h * 0.025)), 0, 0, 360, PAL['cream'], -1, AA)
    sepia = img.astype(np.float32)
    sepia = sepia * 0.85 + np.array([20, 30, 45], np.float32)
    return np.clip(sepia, 0, 255).astype(np.uint8)


def photo_card(w, h, back=False, write=1.0, seed=3):
    card = np.full((h, w, 3), PAL['cream'], np.uint8)
    if not back:
        inner = family_photo(w - 36, h - 90)
        card[18:18 + inner.shape[0], 18:18 + inner.shape[1]] = inner
    else:
        ink = C('#3a2a52')
        lines = 4
        for i in range(lines):
            p = clamp01(write * lines - i)
            scribble(card, 40, 90 + i * 70, w - 90 - (i == lines - 1) * 140, p, ink, seed + i, amp=10, thick=3)
    return card


TABLE = None


def table_bg():
    global TABLE
    if TABLE is None:
        TABLE = vgrad(H, W, [(0, C('#120e16')), (0.5, PAL['wood']), (1, C('#1c1513'))])
        for y in range(0, H, 46):
            cv2.line(TABLE, (0, y), (W, y + 14), C('#2a1e1b'), 2, AA)
        glow(TABLE, (W // 2, 300), 520, PAL['warm'], 0.35)
    return TABLE.copy()


def s1(t, d):  # 0–3.5 флип фото и почерк
    img = table_bg()
    flip = ease((t - 0.25) / 0.9)
    sx = math.cos(math.pi * flip)
    back = flip > 0.5
    card = photo_card(480, 620, back, write=clamp01((t - 1.1) / 2.2))
    shadow = np.zeros_like(img)
    cv2.rectangle(shadow, (int(W / 2 - 240 * abs(sx)) + 18, 360 + 22), (int(W / 2 + 240 * abs(sx)) + 18, 980 + 22), (1, 1, 1), -1)
    img = cv2.subtract(img, cv2.GaussianBlur(shadow * 60, (0, 0), 14))
    paste_scaled_x(img, card, W / 2, 670, sx)
    z = lerp(1.0, 1.12, ease(t / d))
    return camera(img, z, W / 2, 640)


def s2(t, d):  # 3.5–15 депо на рассвете, сравнение почерков
    img = vgrad(H, W, [(0, C('#2a2140')), (0.45, C('#7a4c58')), (0.62, C('#c08a6a')), (1, C('#1a1414'))])
    for k in range(3):  # арочные окна депо
        x = 70 + k * 220
        cv2.rectangle(img, (x, 180), (x + 150, 560), C('#1d1826'), 10)
        cv2.ellipse(img, (x + 75, 180), (75, 70), 0, 180, 360, C('#1d1826'), 10, AA)
        cv2.line(img, (x + 75, 110), (x + 75, 560), C('#1d1826'), 6)
    tbl = np.array([[0, 700], [W, 660], [W, H], [0, H]], np.int32)
    cv2.fillPoly(img, [tbl], PAL['wood'], AA)
    glow(img, (360, 720), 380, PAL['warm'], 0.25)
    # фото (оборот) и путевой лист
    card = photo_card(260, 330, True, 1.0, seed=3)
    card = cv2.warpAffine(card, cv2.getRotationMatrix2D((130, 165), 6, 1), (260, 330), borderValue=PAL['wood'])
    paste(img, card, 60, 800)
    sheet = np.full((420, 300, 3), C('#e4dccb'), np.uint8)
    for y in range(40, 420, 34):
        cv2.line(sheet, (16, y), (284, y), C('#a8b4c8'), 1, AA)
    for i in range(7):
        scribble(sheet, 26, 52 + i * 34, 240 - (i % 3) * 40, 1.0, C('#3a2a52'), 10 + i, amp=7, thick=2)
    sheet = cv2.warpAffine(sheet, cv2.getRotationMatrix2D((150, 210), -4, 1), (300, 420), borderValue=PAL['wood'])
    paste(img, sheet, 370, 770)
    # лупа ходит от одного почерка к другому
    p = 0.5 - 0.5 * math.cos(t * 2 * math.pi / 4.0)
    mx, my = int(lerp(190, 520, p)), int(lerp(930, 900, p))
    cv2.circle(img, (mx, my), 82, C('#cfd6e0'), 8, AA)
    cv2.line(img, (mx + 58, my + 58), (mx + 120, my + 140), C('#3d3330'), 16, AA)
    glow(img, (mx, my), 70, C('#fff1c8'), 0.25)
    z = lerp(1.0, 1.1, ease(t / d))
    return camera(img, z, W / 2, 880)


FAM = None


def s3(t, d):  # 15–29.5 снимок крупно
    global FAM
    if FAM is None:
        FAM = family_photo(W, H)
    img = FAM.copy()
    glow(img, (int(W * 0.58), int(H * 0.45)), 160, PAL['warm'], 0.25 * (0.5 + 0.5 * math.sin(t * 1.4)))
    for i, (x, y, v, s) in enumerate(DUST):  # пылинки в свете лампы
        xx = int((x * W + 18 * math.sin(t * 0.6 + i)) % W)
        yy = int((y * H * 0.7 - v * 25 * t) % (H * 0.7))
        cv2.circle(img, (xx, yy), 1 + int(s * 2), C('#f2d9a8'), -1, AA)
    cv2.rectangle(img, (0, 0), (W - 1, H - 1), PAL['cream'], 26)
    # медленный наезд на дочь
    z = lerp(1.0, 1.45, ease(t / d))
    return camera(img, z, lerp(W / 2, W * 0.58, ease(t / d)), lerp(H / 2, H * 0.55, ease(t / d)))


def s4(t, d):  # 29.5–44.5 надпись на обороте: завтра 23:40
    img = np.full((H, W, 3), PAL['cream'], np.uint8)
    noise = np.random.default_rng(2).integers(0, 14, (H // 4, W // 4, 1), dtype=np.uint8)
    img = cv2.subtract(img, cv2.resize(np.repeat(noise, 3, 2), (W, H)))
    ink = C('#3a2a52')
    p = clamp01(t / 9.0)
    scribble(img, 70, 330, 520, clamp01(p * 3), ink, 41, amp=14, thick=5, period=24)
    if p > 0.33:
        k = clamp01((p - 0.33) * 4)
        txt = '23:40'[:max(1, int(round(k * 5)))]
        cv2.putText(img, txt, (90, 560), cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 5.0, ink, 9, AA)
    scribble(img, 70, 690, 300, clamp01((p - 0.6) * 3), ink, 42, amp=14, thick=5, period=24)
    if p > 0.85:  # «открой двери» — значок открытой двери
        a = clamp01((p - 0.85) * 7)
        col = mix(PAL['cream'], ink, a)
        cv2.rectangle(img, (420, 640), (560, 860), col, 6, AA)
        door = np.array([[420, 640], [480, 670], [480, 880], [420, 860]], np.int32)
        cv2.polylines(img, [door], True, col, 6, AA)
        cv2.arrowedLine(img, (500, 750), (610, 750), col, 6, AA, tipLength=0.3)
    z = lerp(1.25, 1.05, ease(t / d))
    return camera(img, z, lerp(260, W / 2, ease(t / d)), lerp(470, 600, ease(t / d)))


def note(w, h, door_open, seed):
    card = np.full((h, w, 3), PAL['paper'], np.uint8)
    ink = C('#3a2a52')
    for i in range(3):
        scribble(card, 30, 60 + i * 50, w - 70, 1.0, ink, seed + i, amp=8, thick=3)
    dx, dy = w // 2 - 50, 240
    cv2.rectangle(card, (dx, dy), (dx + 100, dy + 150), ink, 5, AA)
    if door_open:
        cv2.polylines(card, [np.array([[dx, dy], [dx + 45, dy + 22], [dx + 45, dy + 160], [dx, dy + 150]], np.int32)], True, ink, 5, AA)
        cv2.arrowedLine(card, (dx + 60, dy + 75), (dx + 140, dy + 75), PAL['green'], 6, AA, tipLength=0.3)
    else:
        cv2.line(card, (dx - 20, dy - 20), (dx + 120, dy + 170), PAL['red'], 9, AA)
        cv2.line(card, (dx + 120, dy - 20), (dx - 20, dy + 170), PAL['red'], 9, AA)
    return card


def s5(t, d):  # 44.5–55.5 два письма рядом: кто-то лжёт
    img = table_bg()
    flick = 0.75 + 0.25 * (math.sin(t * 23) > 0.6) * (int(t * 3) % 4 == 1)
    a = note(300, 460, False, 50)
    b = note(300, 460, True, 60)
    a = cv2.warpAffine(a, cv2.getRotationMatrix2D((150, 230), 4, 1), (300, 460), borderValue=PAL['wood'])
    b = cv2.warpAffine(b, cv2.getRotationMatrix2D((150, 230), -5, 1), (300, 460), borderValue=PAL['wood'])
    slide = ease(t / 1.6)
    paste(img, a, int(lerp(-320, 40, slide)), 420)
    paste(img, b, int(lerp(W + 20, 380, slide)), 440)
    img = fade(img, flick)
    # камера переводит взгляд с одного письма на другое
    focus = lerp(200, 530, 0.5 - 0.5 * math.cos(clamp01((t - 2) / 8) * 2 * math.pi))
    return camera(img, lerp(1.0, 1.18, ease((t - 2) / 8)), focus if t > 2 else W / 2, 650)


def s6(t, d):  # 55.5–60 шкафчик, третий конверт
    img = vgrad(H, W, [(0, C('#151821')), (1, C('#0d0e13'))])
    for k in range(4):
        x = 20 + k * 175
        cv2.rectangle(img, (x, 120), (x + 165, 1180), PAL['metal'], -1)
        cv2.rectangle(img, (x, 120), (x + 165, 1180), C('#262b3a'), 4)
        for vy in range(180, 300, 22):
            cv2.line(img, (x + 40, vy), (x + 125, vy), C('#262b3a'), 5)
    x = 20 + 175 + 175  # открываемый шкафчик
    cv2.rectangle(img, (x, 120), (x + 165, 1180), C('#0b0a10'), -1)
    open_k = ease(t / 1.2)
    glow(img, (x + 82, 620), 220 * open_k, PAL['gold'], 0.6 * open_k)
    envelope(img, x + 82, 620, 140, 92)
    door_w = int(165 * (1 - open_k * 0.85))
    cv2.rectangle(img, (x, 120), (x + door_w, 1180), mix(PAL['metal'], (0, 0, 0), 0.25 * open_k), -1)
    cv2.rectangle(img, (x, 120), (x + door_w, 1180), C('#262b3a'), 4)
    z = lerp(1.0, 2.3, ease((t - 0.9) / 3.0))
    img = camera(img, z, x + 82, 620)
    return fade(img, 1 - ease((t - 4.1) / 0.4))


SCENES = [(0, 3.5, s1), (3.5, 15, s2), (15, 29.5, s3), (29.5, 44.5, s4), (44.5, 55.5, s5), (55.5, 60, s6)]
RAIN_ON = {s2}
