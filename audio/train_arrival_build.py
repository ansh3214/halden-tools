"""Procedural train sounds for the opening arrival (pure synthesis, fixed seeds, 48 kHz 16-bit WAV).

"D:/Unreal engine/Tools/audio-venv/Scripts/python.exe" tools/audio/train_arrival_build.py OUT_DIR

Outputs:
  train_rolling_loop.wav   stereo ~12 s seamless loop   - wheel-on-rail rumble + 3.6 m rail-joint clacks (pitch/rate follow speed in Unreal)
  train_chuff_loop.wav     mono   ~8 s seamless loop    - steam chuffs at ~2 per second (4 per wheel turn) with a soft hiss floor
  train_whistle.wav        mono   ~3.4 s                - two-tone steam whistle blast (chime whistle) with breath and decay
  train_brake_grind.wav    stereo ~10 s seamless loop   - steel-on-steel brake shoe grind + squeal partials (volume/pitch follow braking)
  train_steam_release.wav  stereo ~5 s                  - blow-down hiss when the train stops
  train_coupling_clunk.wav stereo ~1.6 s                - buffers slam + chain rattle + a settling creak
"""
import os
import sys
import wave

import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def write(path, data, ch=1):
    d = np.clip(data, -1.0, 1.0)
    pcm = (d * 32767.0).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print('wrote', path, round(len(d) / SR, 2), 's')


def noise(n, seed=None):
    r = np.random.default_rng(seed) if seed is not None else rng
    return r.standard_normal(n)


def lp(x, fc, order=2):
    """one/two-pole low-pass via FFT brick-free smoothing (simple IIR, vectorised with cumulative filters)"""
    a = np.exp(-2 * np.pi * fc / SR)
    y = x.copy()
    for _ in range(order):
        out = np.empty_like(y)
        acc = 0.0
        for i in range(len(y)):
            acc = a * acc + (1 - a) * y[i]
            out[i] = acc
        y = out
    return y


def lp_fast(x, fc, order=2):
    """FFT low-pass (zero phase) - fast for long buffers"""
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    H = 1.0 / np.sqrt(1.0 + (f / fc) ** (2 * order))
    return np.fft.irfft(X * H, n)


def hp_fast(x, fc, order=2):
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    H = 1.0 - 1.0 / np.sqrt(1.0 + (f / fc) ** (2 * order))
    return np.fft.irfft(X * H, n)


def bp_fast(x, f0, bw):
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    H = np.exp(-0.5 * ((f - f0) / bw) ** 2)
    return np.fft.irfft(X * H, n)


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) or 1.0
    return x / m * peak


def loopify(x, xf=0.5):
    """crossfade the tail into the head so the buffer loops seamlessly"""
    n = int(xf * SR)
    head = x[:n].copy()
    tail = x[-n:].copy()
    fade = np.linspace(0, 1, n)
    y = x[:-n].copy()
    y[:n] = head * fade + tail * (1 - fade)
    return y


def rolling(dur=12.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    base = lp_fast(noise(n, 1), 700, 2) * 0.9 + lp_fast(noise(n, 2), 140, 2) * 1.6
    base *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.37 * t + 1.3)
    # wheel/axle tone (bearing whine) and flange squeak
    base += 0.05 * np.sin(2 * np.pi * (84 + 3 * np.sin(2 * np.pi * 0.11 * t)) * t)
    # rail joint clacks every 18 m at ~28 m/s -> 1.55/s; each clack = pair (front bogie then rear bogie) as a double hit
    clack = np.zeros(n)
    period = 0.62
    for k in range(int(dur / period)):
        for j, (dt, g) in enumerate(((0.0, 1.0), (0.095, 0.7), (0.52 * 0.0 + 0.19, 0.55))):
            i0 = int((k * period + dt) * SR)
            if i0 + 3000 >= n:
                continue
            L = 2600
            env = np.exp(-np.arange(L) / 340.0)
            body = noise(L, 100 + k * 3 + j)
            body = bp_fast(body, 520, 260) * 2.2 + bp_fast(body, 1500, 700) * 0.7
            clack[i0:i0 + L] += body * env * g * 0.5
            thump = np.sin(2 * np.pi * 62 * np.arange(L) / SR) * np.exp(-np.arange(L) / 700.0)
            clack[i0:i0 + L] += thump * g * 0.7
    mono = base * 0.5 + clack
    st = np.stack([mono, np.roll(mono, int(0.0035 * SR))], 1)
    st = np.stack([loopify(st[:, 0]), loopify(st[:, 1])], 1)
    return norm(st, 0.85)


def chuff(dur=8.0, rate=2.0):
    n = int(dur * SR)
    out = np.zeros(n)
    per = 1.0 / rate
    for k in range(int(dur / per)):
        i0 = int(k * per * SR)
        L = int(0.42 * SR)
        if i0 + L >= n:
            break
        t = np.arange(L) / SR
        env = (1 - np.exp(-t / 0.012)) * np.exp(-t / 0.085)
        body = lp_fast(noise(L, 400 + k), 900, 2) * 1.3 + hp_fast(noise(L, 500 + k), 2400, 1) * 0.25
        thump = np.sin(2 * np.pi * (58 - 18 * t) * t) * np.exp(-t / 0.07) * 0.9
        weight = 1.0 if k % 2 == 0 else 0.78
        out[i0:i0 + L] += (body * env * 0.9 + thump) * weight
    hiss = hp_fast(noise(n, 9), 3000, 1) * 0.015
    out += hiss
    return norm(loopify(out), 0.8)


def whistle(dur=3.4):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.clip(t / 0.12, 0, 1) * np.where(t < 2.2, 1.0, np.exp(-(t - 2.2) / 0.55))
    env *= 1.0 + 0.025 * np.sin(2 * np.pi * 5.2 * t)
    bend = np.where(t < 0.25, -35 * (1 - t / 0.25) ** 2, 0.0)
    f1, f2, f3 = 622.0, 740.0, 932.0           # a chime whistle: three close notes (Eb5, Gb5, Ab5)
    s = np.zeros(n)
    for f, g in ((f1, 1.0), (f2, 0.85), (f3, 0.6)):
        ph = 2 * np.pi * np.cumsum((f + bend + 2.2 * np.sin(2 * np.pi * 6.1 * t)) / SR)
        s += g * (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.22 * np.sin(3 * ph) + 0.1 * np.sin(5 * ph))
    air = bp_fast(noise(n, 31), 2600, 1400) * 0.55 + bp_fast(noise(n, 32), 5200, 2400) * 0.2
    sig = (s * 0.32 + air * 0.5) * env
    # room: short bright reflection
    d = int(0.085 * SR)
    sig[d:] += sig[:-d] * 0.22
    return norm(sig, 0.85)


def brake_grind(dur=10.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    g = bp_fast(noise(n, 61), 700, 520) * 1.2 + bp_fast(noise(n, 62), 2100, 900) * 0.9 + lp_fast(noise(n, 63), 220, 2) * 0.8
    g *= 0.7 + 0.3 * np.sin(2 * np.pi * 7.3 * t + np.sin(2 * np.pi * 0.9 * t))
    # squeal partials (inharmonic, wandering) like a brake shoe on a worn tyre
    sq = np.zeros(n)
    for f0, a, wob in ((1180.0, 0.20, 0.33), (1770.0, 0.14, 0.27), (2630.0, 0.11, 0.41), (3490.0, 0.07, 0.23)):
        f = f0 * (1 + 0.035 * np.sin(2 * np.pi * wob * t + f0) + 0.012 * np.sin(2 * np.pi * 2.9 * t))
        sq += a * np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.55 + 0.45 * np.sin(2 * np.pi * (wob * 0.7) * t + 2.0))
    mono = g * 0.5 + sq
    st = np.stack([mono, np.roll(mono, int(0.004 * SR)) * 0.96], 1)
    st = np.stack([loopify(st[:, 0]), loopify(st[:, 1])], 1)
    return norm(st, 0.8)


def steam_release(dur=5.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = (1 - np.exp(-t / 0.05)) * np.exp(-t / 1.35)
    h = hp_fast(noise(n, 71), 1800, 1) * 0.8 + bp_fast(noise(n, 72), 5200, 2600) * 0.9 + lp_fast(noise(n, 73), 600, 2) * 0.6
    h *= env
    h *= 0.8 + 0.2 * np.sin(2 * np.pi * 11 * t)
    st = np.stack([h, np.roll(h, int(0.006 * SR))], 1)
    return norm(st, 0.8)


def clunk(dur=1.6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for dt, g in ((0.0, 1.0), (0.11, 0.55), (0.19, 0.3)):                       # buffers slam + two settling taps
        i0 = int(dt * SR)
        L = int(0.9 * SR)
        tt = np.arange(L) / SR
        env = np.exp(-tt / 0.06)
        body = bp_fast(noise(L, 81 + int(dt * 100)), 340, 150) * 2.0 * env
        ring = (np.sin(2 * np.pi * 214 * tt) * 0.5 + np.sin(2 * np.pi * 380 * tt) * 0.35 + np.sin(2 * np.pi * 861 * tt) * 0.2) * np.exp(-tt / 0.22)
        thump = np.sin(2 * np.pi * (70 - 25 * np.minimum(tt, 0.1) * 10) * tt) * np.exp(-tt / 0.1)
        out[i0:i0 + L] += (body * 0.6 + ring * 0.6 + thump * 1.0) * g
    # chain rattle
    for k in range(9):
        i0 = int((0.25 + k * 0.045 + 0.02 * np.sin(k)) * SR)
        L = 2000
        if i0 + L < n:
            out[i0:i0 + L] += bp_fast(noise(L, 90 + k), 2800, 900) * np.exp(-np.arange(L) / 280.0) * 0.18
    # settling creak
    cr = np.sin(2 * np.pi * np.cumsum(260 + 120 * np.exp(-t / 0.5)) / SR) * np.exp(-((t - 0.8) / 0.35) ** 2) * 0.05
    out += cr
    st = np.stack([out, np.roll(out, int(0.003 * SR))], 1)
    return norm(st, 0.9)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    write(os.path.join(out, 'train_rolling_loop.wav'), rolling(), 2)
    write(os.path.join(out, 'train_chuff_loop.wav'), chuff(), 1)
    write(os.path.join(out, 'train_whistle.wav'), whistle(), 1)
    write(os.path.join(out, 'train_brake_grind.wav'), brake_grind(), 2)
    write(os.path.join(out, 'train_steam_release.wav'), steam_release(), 2)
    write(os.path.join(out, 'train_coupling_clunk.wav'), clunk(), 2)
