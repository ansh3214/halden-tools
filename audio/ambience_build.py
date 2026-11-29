"""Build the Chapter 1 stopped-train ambience beds from raw source recordings.

Usage (repo root):
  "D:/Unreal engine/Tools/audio-venv/Scripts/python.exe" tools/audio/ambience_build.py SRC_DIR OUT_DIR

Inputs (in SRC_DIR):
  creatorshome-mountain-wind-371074.mp3
  fxprosound-ship-engine-interior-buzz-loop-248613.mp3
  dragon-studio-creaking-401724.mp3
  dragon-studio-groaning-metal-511322.mp3
Outputs (in OUT_DIR, 48 kHz 16-bit WAV):
  amb_wind_bed.wav   stereo, ~64 s, seamless loop, muffled "heard through the wall"
  amb_train_hum.wav  stereo, ~48 s, seamless loop, soft low drone with a slow wobble
  amb_creaks.wav     mono, 240 s, seamless loop, irregular creaks/groans, no loud transients
Different loop lengths (64 / 48 / 240 s) keep the layers from lining up, so the mix never
sounds like one short loop. Fixed seeds: every render is identical.
"""
import os
import sys
import wave

import miniaudio
import numpy as np

SR = 48000
RNG_SEED = 20261122


def decode(path, channels):
    d = miniaudio.decode_file(path, output_format=miniaudio.SampleFormat.FLOAT32,
                              nchannels=channels, sample_rate=SR)
    a = np.asarray(d.samples, dtype=np.float32)
    return a.reshape(-1, channels) if channels > 1 else a


def spectral(x, curve):
    """Zero-phase filter a mono signal with a magnitude curve (function of Hz)."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    return np.fft.irfft(np.fft.rfft(x) * curve(f), n)


def hp(fc, order=4):
    return lambda f: 1.0 / np.sqrt(1.0 + (fc / np.maximum(f, 1e-3)) ** (2 * order))


def lp(fc, order=4):
    return lambda f: 1.0 / np.sqrt(1.0 + (np.maximum(f, 1e-3) / fc) ** (2 * order))


def smooth(x, seconds):
    w = max(1, int(seconds * SR))
    c = np.cumsum(np.insert(np.abs(x), 0, 0.0))
    s = (c[w:] - c[:-w]) / w
    pad = np.full(len(x) - len(s), s[-1] if len(s) else 0.0)
    return np.concatenate([s, pad])


def per_channel(x, fn):
    if x.ndim == 1:
        return fn(x)
    return np.stack([fn(x[:, c]) for c in range(x.shape[1])], axis=1)


def long_from(x, target_s, chunk_s, xfade_s, rng):
    """Stretch a short recording into a long, non-obviously-repeating bed by chaining
    randomly chosen chunks with equal-power crossfades, then crossfade the end into the
    start so the result loops seamlessly."""
    n = len(x)
    chunk = int(chunk_s * SR)
    xf = int(xfade_s * SR)
    target = int(target_s * SR)
    out = None
    last_start = -1
    while out is None or len(out) < target + xf:
        start = int(rng.integers(0, max(1, n - chunk)))
        while abs(start - last_start) < chunk // 3 and n - chunk > chunk // 2:
            start = int(rng.integers(0, max(1, n - chunk)))
        last_start = start
        seg = x[start:start + chunk]
        if len(seg) < chunk:
            seg = np.concatenate([seg, x[:chunk - len(seg)]])
        if out is None:
            out = seg.copy()
        else:
            t = np.linspace(0, np.pi / 2, xf)
            fo, fi = np.cos(t), np.sin(t)
            if x.ndim == 2:
                fo, fi = fo[:, None], fi[:, None]
            blend = out[-xf:] * fo + seg[:xf] * fi
            out = np.concatenate([out[:-xf], blend, seg[xf:]])
    out = out[:target + xf]
    # loop seam: fade the tail into the head
    t = np.linspace(0, np.pi / 2, xf)
    fo, fi = np.cos(t), np.sin(t)
    if x.ndim == 2:
        fo, fi = fo[:, None], fi[:, None]
    head = out[:xf]
    tail = out[target:target + xf]
    body = out[:target].copy()
    body[:xf] = tail * fo + head * fi
    return body


def to_rms_db(x, target_db):
    rms = np.sqrt(np.mean(x ** 2))
    return x * (10 ** (target_db / 20.0) / (rms + 1e-12))


def write_wav(path, x):
    x = np.clip(x, -1.0, 1.0)
    pcm = (x * 32767).astype(np.int16)
    ch = 1 if x.ndim == 1 else x.shape[1]
    with wave.open(path, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def build_wind(src, out_path, rng):
    x = decode(src, 2)

    def fx(m):
        m = spectral(m, hp(45))
        m = spectral(m, lp(1500))            # muffled: heard through the carriage wall
        env = smooth(m, 1.8) + 1e-4
        m = m / env ** 0.45                   # calm the gusts (about 9 dB -> about 4 dB)
        return m
    x = per_channel(x, fx)
    x = long_from(x, 64, 7.0, 2.5, rng)
    x = to_rms_db(x, -26.0)
    write_wav(out_path, x)
    return x


def build_hum(src, out_path, rng):
    x = decode(src, 2)

    def fx(m):
        m = spectral(m, hp(28))
        m = spectral(m, lp(380))             # soften the buzz, keep the drone
        return m
    x = per_channel(x, fx)
    x = long_from(x, 48, 4.0, 1.5, rng)
    t = np.arange(len(x)) / SR
    wobble = 1.0 + 0.10 * np.sin(2 * np.pi * (1.0 / 24.0) * t + 0.7) + 0.04 * np.sin(2 * np.pi * 0.11 * t)
    x = x * wobble[:, None]                   # slow, subtle "alive" wobble (loops: 24 s divides 48 s)
    x = to_rms_db(x, -24.0)
    write_wav(out_path, x)
    return x


def resample(x, factor):
    idx = np.arange(0, len(x) - 1, factor)
    i0 = idx.astype(int)
    fr = idx - i0
    return x[i0] * (1 - fr) + x[i0 + 1] * fr


def trim_silence(x, rel=0.02):
    idx = np.where(np.abs(x) > rel * np.max(np.abs(x)))[0]
    return x[idx[0]:idx[-1] + 1] if len(idx) else x


def build_creaks(src_a, src_b, out_path, rng):
    a = trim_silence(decode(src_a, 1))
    b = trim_silence(decode(src_b, 1))
    events = []
    for name, x in (("creak", a), ("groan", b)):
        x = spectral(x, hp(60))
        x = spectral(x, lp(6000))            # take the harsh edge off
        # tame dynamics: slow-ish soft limiter so no event can jump out
        env = smooth(x, 0.15) + 1e-4
        x = x / np.maximum(env / np.percentile(env, 90), 1.0) ** 0.7
        x = np.tanh(1.3 * x / (np.max(np.abs(x)) + 1e-9))
        x = x / (np.max(np.abs(x)) + 1e-9)
        events.append((name, x))
    total = int(240 * SR)
    track = np.zeros(total)
    t = 5.0
    last = None
    placed = []
    while t < 232:
        name, x = events[0] if (rng.random() < 0.55 or last == "groan") else events[1]
        last = name
        y = resample(x, float(rng.uniform(0.94, 1.07)))
        gain = 10 ** (float(rng.uniform(-11.0, -5.5)) / 20.0)   # -11 .. -5.5 dBFS peak
        fin, fout = int(0.12 * SR), int(0.45 * SR)
        y = y.copy()
        y[:fin] *= np.linspace(0, 1, fin)
        y[-fout:] *= 0.5 * (1 + np.cos(np.linspace(0, np.pi, fout)))
        s = int(t * SR)
        track[s:s + len(y)] += y * gain
        placed.append((round(t, 1), name, round(len(y) / SR, 1)))
        t += len(y) / SR + float(rng.uniform(9.0, 26.0))
    # seamless loop: nothing sounds across the seam (events end before 240 s, start after 5 s)
    write_wav(out_path, track)
    return track, placed


def main(src_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    rng = np.random.default_rng(RNG_SEED)
    j = lambda n: os.path.join(src_dir, n)
    o = lambda n: os.path.join(out_dir, n)
    w = build_wind(j("creatorshome-mountain-wind-371074.mp3"), o("amb_wind_bed.wav"), rng)
    h = build_hum(j("fxprosound-ship-engine-interior-buzz-loop-248613.mp3"), o("amb_train_hum.wav"), rng)
    c, placed = build_creaks(j("dragon-studio-creaking-401724.mp3"),
                             j("dragon-studio-groaning-metal-511322.mp3"), o("amb_creaks.wav"), rng)
    print("wind", round(len(w) / SR, 1), "s | hum", round(len(h) / SR, 1), "s | creaks", round(len(c) / SR, 1), "s")
    print("creak events:", len(placed))
    for p in placed:
        print("  t=%ss %s (%ss)" % p)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
