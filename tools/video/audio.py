import sys, numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 44100
DUR = 60.0
N = int(SR * DUR)
rng = np.random.default_rng(int(sys.argv[1][-1]))
t = np.arange(N) / SR
CUES = [(0, 3), (4, 14), (16, 26), (30, 41), (45, 55), (56, 60)]  # места под голос


def env(a, b, fade=1.0):
    h = max(fade, 1e-3) / 2
    return np.clip(np.minimum((t - (a - h)) / (2 * h), ((min(b, DUR) + h) - t) / (2 * h)), 0, 1)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x)


def lp(x, hi, order=2):
    return signal.sosfilt(signal.butter(order, hi, 'lowpass', fs=SR, output='sos'), x)


def hp(x, lo, order=2):
    return signal.sosfilt(signal.butter(order, lo, 'highpass', fs=SR, output='sos'), x)


def norm(x):
    return x / (np.max(np.abs(x)) + 1e-9)


def rain_bed():
    x = bp(rng.standard_normal(N), 900, 7000)
    x *= 1 + 0.25 * np.sin(2 * np.pi * 0.13 * t)
    drops = np.zeros(N)
    for i in rng.integers(0, N - 2000, 900):
        drops[i:i + 400] += rng.uniform(0.3, 1) * np.exp(-np.arange(400) / 60) * np.sin(np.arange(400) * rng.uniform(0.3, 0.9))
    return norm(x) * 0.8 + norm(hp(drops, 1500)) * 0.35


def tram_hum():
    wob = 1 + 0.004 * np.sin(2 * np.pi * 0.3 * t)
    x = np.sin(2 * np.pi * 48 * wob * t) + 0.5 * np.sin(2 * np.pi * 96 * wob * t) + 0.2 * np.sin(2 * np.pi * 144 * t)
    x += 1.5 * norm(lp(rng.standard_normal(N), 180))
    return norm(x)


def pad(root=73.42):
    ratios = [1, 1.5, 2.378, 3, 4.757 / 2 * 2]  # D, A, F, D, F (минор)
    x = np.zeros(N)
    for k, r in enumerate(ratios):
        f = root * r
        x += np.sin(2 * np.pi * f * t + k) * (0.6 + 0.4 * np.sin(2 * np.pi * (0.05 + 0.02 * k) * t + k)) / (1 + k * 0.4)
    return norm(lp(x, 900))


def bell(at, freq, amp=1.0):
    x = np.zeros(N)
    i = int(at * SR)
    L = min(int(3.5 * SR), N - i)
    tt = np.arange(L) / SR
    x[i:i + L] = amp * np.exp(-tt * 1.6) * (np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(2 * np.pi * freq * 2.76 * tt) * np.exp(-tt * 3))
    return x


def thump(at, freq=70, decay=12, amp=1.0, click=0.3):
    x = np.zeros(N)
    i = int(at * SR)
    L = min(int(0.5 * SR), N - i)
    tt = np.arange(L) / SR
    sweep = freq * (1 + 1.5 * np.exp(-tt * 40))
    x[i:i + L] = amp * np.exp(-tt * decay) * np.sin(2 * np.pi * np.cumsum(sweep) / SR)
    x[i:i + 300] += click * rng.standard_normal(300) * np.exp(-np.arange(300) / 50)
    return x


def whoosh(at, dur, lo=1500, hi=8000, amp=1.0):
    x = np.zeros(N)
    i = int(at * SR)
    L = min(int(dur * SR), N - i)
    e = np.sin(np.linspace(0, np.pi, L)) ** 2
    x[i:i + L] = amp * e * norm(bp(rng.standard_normal(L), lo, hi))
    return x


def beep(at, freq=1000, dur=0.08, amp=1.0):
    x = np.zeros(N)
    i = int(at * SR)
    L = int(dur * SR)
    x[i:i + L] = amp * np.sin(2 * np.pi * freq * np.arange(L) / SR) * np.hanning(L)
    return x


def boom(at, amp=1.0):
    x = np.zeros(N)
    i = int(at * SR)
    L = min(int(4 * SR), N - i)
    tt = np.arange(L) / SR
    f = 90 * np.exp(-tt * 0.8) + 32
    x[i:i + L] = amp * np.exp(-tt * 0.9) * np.sin(2 * np.pi * np.cumsum(f) / SR)
    x[i:i + L] += 0.25 * amp * np.exp(-tt * 1.5) * norm(lp(rng.standard_normal(L), 300))
    return x


def creak(at, dur=1.0, amp=1.0):
    x = np.zeros(N)
    i = int(at * SR)
    L = int(dur * SR)
    tt = np.arange(L) / SR
    f = 380 + 140 * tt / dur + 25 * np.sin(2 * np.pi * 13 * tt)
    s = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR)
    x[i:i + L] = amp * bp(s, 300, 2500) * np.sin(np.linspace(0, np.pi, L)) * (0.6 + 0.4 * (rng.random(L) > 0.3))
    return x


def motif(times, notes, amp=0.5):
    x = np.zeros(N)
    for a, f in zip(times, notes):
        x += bell(a, f, amp)
    return x


D4, E4, F4, A4, C5, D5 = 293.7, 329.6, 349.2, 440.0, 523.3, 587.3
ep = sys.argv[1]
music = pad()
duck = np.ones(N)
for a, b in CUES:
    duck -= 0.35 * env(a + 0.1, b, 0.4)
mix_ = 0.09 * music * duck * env(0, 60, 2.0)
sfx = np.zeros(N)
amb = np.zeros(N)

if ep == 'ep3':
    amb += 0.05 * tram_hum() * env(3.5, 15, 1.0) * 0.6 + 0.06 * rain_bed() * env(3.5, 15, 1.0)
    amb += 0.03 * rain_bed() * (env(0, 3.5, 0.3) + env(44.5, 55.5, 1))
    sfx += whoosh(0.3, 0.6, 1500, 9000, 0.5) + whoosh(1.2, 0.3, 3000, 9000, 0.2)
    for k in range(8):  # перо по бумаге
        sfx += whoosh(1.4 + k * 0.25, 0.2, 4000, 11000, 0.07)
        sfx += whoosh(30.0 + k * 1.0, 0.6, 4000, 11000, 0.06)
    sfx += whoosh(44.7, 0.5, 1200, 7000, 0.35) + whoosh(45.0, 0.5, 1200, 7000, 0.35)
    sfx += creak(55.7, 1.1, 0.25) + thump(55.6, 90, 9, 0.5) + boom(56.6, 0.8) + bell(56.7, D5, 0.4)
    mix_ += 0.06 * motif([15.5, 18.0, 20.5, 23.0, 25.5], [D4, F4, A4, F4, E4], 1.0)
elif ep == 'ep4':
    amb += 0.08 * rain_bed() * env(0, 60, 0.5) * (1 - 0.6 * env(15, 29.5, 1))
    amb += 0.07 * tram_hum() * env(0, 60, 1)
    for k in range(4):
        sfx += beep(0.05 + k * 1.0, 1200, 0.06, 0.12)
    sfx += thump(0.55, 110, 18, 0.9, 0.8) + thump(1.3, 100, 18, 0.5, 0.6) + thump(1.6, 100, 18, 0.5, 0.6)
    for k in range(17):  # сердцебиение
        a = 15.2 + k * 0.87
        sfx += thump(a, 55, 14, 0.55, 0.0) + thump(a + 0.22, 50, 14, 0.35, 0.0)
    for a in (31.5, 32.0, 32.4):
        sfx += thump(a, 120, 20, 0.35, 0.6)
    sfx += boom(48.0, 0.35) + bell(52.0, C5, 0.25) + boom(55.6, 0.9) + bell(56.5, D4, 0.35)
    mix_ += 0.05 * motif([4.5, 7.5, 10.5], [A4, F4, E4], 1.0)
elif ep == 'ep5':
    amb += 0.07 * tram_hum() * env(0, 60, 1) + 0.07 * rain_bed() * (env(3.5, 44.5, 1) * 0.6 + env(31, 38, 0.5) * 0.8)
    sfx += whoosh(0.2, 2.8, 200, 1200, 0.15)
    sfx += beep(30.3, 900, 0.05, 0.2) + thump(30.3, 140, 30, 0.4, 0.5)
    sfx += whoosh(30.9, 2.6, 800, 6000, 0.5) + thump(33.4, 80, 10, 0.4, 0.3)
    mix_ += 0.07 * motif([39.0, 39.6, 40.2, 41.2], [D4, F4, A4, D5], 1.0)  # объятие: светлая фраза
    sfx += bell(46.0, C5, 0.25) + boom(55.6, 0.9) + bell(56.4, D5, 0.4) + bell(57.4, F4, 0.3)
else:
    raise SystemExit('unknown episode')

out = mix_ + amb + 0.32 * sfx
out *= env(0, 59.7, 0.25)
out = np.tanh(out * 1.6) / 1.6
out = out / np.max(np.abs(out)) * 0.89
wavfile.write(sys.argv[2], SR, (out * 32767).astype(np.int16))
print(ep, 'rms dB', round(20 * np.log10(np.sqrt(np.mean(out ** 2))), 1))
