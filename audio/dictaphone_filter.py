"""Elias dictaphone treatment: one chain for every line so the recording sounds like ONE device.

Usage (repo root):
  "D:/Unreal engine/Tools/audio-venv/Scripts/python.exe" tools/audio/dictaphone_filter.py SRC_DIR OUT_DIR

Reads SRC_DIR/elias_log01_01.mp3 ... _10.mp3 and writes to OUT_DIR (48 kHz, 16-bit, mono WAV):
  elias_log01_NN.wav       the voice only (hiss is a separate loop so gaps between lines stay tape-like)
  dictaphone_hiss_loop.wav seamless 12 s tape bed (hiss + faint motor hum), played under the whole log
  dictaphone_play.wav      play-button click + short spool-up
  dictaphone_stop.wav      stop-button clunk
Voice chain: trim -> match loudness across lines -> gentle band-limit (110 Hz .. 6.5 kHz, warm body,
small presence lift) -> light compression -> mild tape saturation -> slow wow/flutter -> tiny room tap
-> soft fades. Deliberately NOT heavily degraded: the performance must stay clear and intimate.
Prints each line's final duration; the game's timeline uses these numbers.
"""
import os
import sys
import wave

import miniaudio
import numpy as np

SR = 48000
SEED = 20261123
LEAD = 0.12          # seconds of room before the first word
TAIL = 0.30          # seconds of room after the last word (the fade-out lives inside it)
TARGET_SPEECH_DB = -21.0   # active-speech RMS every line is matched to
PEAK_CEIL = 0.80


def decode(path):
    d = miniaudio.decode_file(path, output_format=miniaudio.SampleFormat.FLOAT32,
                              nchannels=1, sample_rate=SR)
    return np.asarray(d.samples, dtype=np.float64)


def spectral(x, curve):
    n = len(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    return np.fft.irfft(np.fft.rfft(x) * curve(f), n)


def hp(fc, order=4):
    return lambda f: 1.0 / np.sqrt(1.0 + (fc / np.maximum(f, 1e-3)) ** (2 * order))


def lp(fc, order=4):
    return lambda f: 1.0 / np.sqrt(1.0 + (np.maximum(f, 1e-3) / fc) ** (2 * order))


def bump(fc, gain_db, width_oct):
    g = 10 ** (gain_db / 20.0) - 1.0
    return lambda f: 1.0 + g * np.exp(-0.5 * (np.log(np.maximum(f, 1.0) / fc) / width_oct) ** 2)


def trim(x, rel=0.015):
    idx = np.where(np.abs(x) > rel * np.max(np.abs(x)))[0]
    return x[idx[0]:idx[-1] + 1]


def speech_rms(x):
    win = int(0.05 * SR)
    n = len(x) // win
    r = np.sqrt(np.mean(x[:n * win].reshape(n, win) ** 2, axis=1))
    act = r[r > 0.25 * r.max()]
    return float(np.sqrt(np.mean(act ** 2))) if len(act) else float(np.sqrt(np.mean(x ** 2)))


def compress(x, thresh_db=-24.0, ratio=2.2, attack=0.006, release=0.18):
    a_att = np.exp(-1.0 / (attack * SR))
    a_rel = np.exp(-1.0 / (release * SR))
    th = 10 ** (thresh_db / 20.0)
    env = 0.0
    out = np.empty_like(x)
    for i in range(len(x)):
        a = abs(x[i])
        env = a + a_att * (env - a) if a > env else a + a_rel * (env - a)
        g = (th * (env / th) ** (1.0 / ratio)) / env if env > th else 1.0
        out[i] = x[i] * g
    return out


def wow_flutter(x, rng):
    n = len(x)
    t = np.arange(n) / SR
    ph = rng.uniform(0, 2 * np.pi, 2)
    d = 0.0007 * np.sin(2 * np.pi * 0.55 * t + ph[0]) + 0.00012 * np.sin(2 * np.pi * 6.3 * t + ph[1])
    pos = np.clip(np.arange(n) + d * SR, 0, n - 2)
    i0 = pos.astype(int)
    fr = pos - i0
    return x[i0] * (1 - fr) + x[i0 + 1] * fr


def write_wav(path, x):
    pcm = (np.clip(x, -1.0, 1.0) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def process_line(path, rng):
    v = trim(decode(path))
    v = v * (10 ** (TARGET_SPEECH_DB / 20.0) / (speech_rms(v) + 1e-9))   # match loudness across lines
    v = np.concatenate([np.zeros(int(LEAD * SR)), v, np.zeros(int(TAIL * SR))])
    v = spectral(v, hp(110))
    v = spectral(v, lp(6500))
    v = spectral(v, bump(180, 2.0, 0.6))     # a little chest warmth: close to the mic
    v = spectral(v, bump(2600, 2.5, 0.5))    # presence so the words stay clear
    v = compress(v)
    v = np.tanh(1.5 * v) / np.tanh(1.5)      # soft tape saturation
    v = wow_flutter(v, rng)
    echo = np.zeros_like(v)
    k = int(0.038 * SR)
    echo[k:] = v[:-k] * 0.07
    v = v + spectral(echo, lp(2500))
    v = v / (np.max(np.abs(v)) + 1e-9) * PEAK_CEIL
    fin, fout = int(0.01 * SR), int(0.20 * SR)
    v[:fin] *= np.linspace(0, 1, fin)
    v[-fout:] *= 0.5 * (1 + np.cos(np.linspace(0, np.pi, fout)))
    return v


def make_hiss_loop(rng, seconds=12.0):
    n = int(seconds * SR)
    xf = int(1.5 * SR)
    raw = rng.standard_normal(n + xf)
    raw = spectral(raw, hp(500, 2))
    raw = spectral(raw, lp(7500, 2))
    raw = spectral(raw, bump(3500, 3.0, 0.8))
    t = np.arange(n + xf) / SR
    raw += 0.25 * np.std(raw) * np.sin(2 * np.pi * 120 * t) * 0.35   # faint motor hum
    ramp = np.linspace(0, np.pi / 2, xf)
    body = raw[:n].copy()
    body[:xf] = raw[n:n + xf] * np.cos(ramp) + raw[:xf] * np.sin(ramp)   # tail fades into head: seamless
    body = body / (np.std(body) + 1e-9) * (10 ** (-33.0 / 20.0))
    return body


def click(length, freq, decay, amp):
    t = np.arange(int(length * SR)) / SR
    return amp * np.exp(-t / decay) * np.sin(2 * np.pi * freq * t)


def make_play(rng):
    out = np.zeros(int(0.9 * SR))
    c = click(0.05, 1500, 0.006, 0.7) + 0.5 * rng.standard_normal(int(0.05 * SR)) * np.exp(-np.arange(int(0.05 * SR)) / (0.004 * SR))
    out[:len(c)] += c
    c2 = click(0.04, 900, 0.008, 0.5)
    s = int(0.11 * SR)
    out[s:s + len(c2)] += c2
    n = int(0.55 * SR)
    t = np.arange(n) / SR
    whir = spectral(rng.standard_normal(n), lp(1800, 2)) * 0.06
    whir *= np.sin(np.pi * t / t[-1]) ** 1.5 * (0.7 + 0.3 * np.sin(2 * np.pi * 22 * t))
    out[int(0.18 * SR):int(0.18 * SR) + n] += whir
    return out / np.max(np.abs(out)) * 0.7


def make_stop(rng):
    out = np.zeros(int(0.5 * SR))
    c = click(0.08, 520, 0.012, 0.9) + 0.4 * click(0.08, 1300, 0.005, 0.8)
    out[:len(c)] += c
    n = int(0.12 * SR)
    out[:n] += rng.standard_normal(n) * 0.25 * np.exp(-np.arange(n) / (0.01 * SR))
    c3 = click(0.05, 700, 0.008, 0.4)
    s = int(0.09 * SR)
    out[s:s + len(c3)] += c3
    return out / np.max(np.abs(out)) * 0.7


def main(src, out):
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(SEED)
    total = 0.0
    for i in range(1, 11):
        name = "elias_log01_%02d" % i
        v = process_line(os.path.join(src, name + ".mp3"), rng)
        write_wav(os.path.join(out, name + ".wav"), v)
        print("%s  %.2f s" % (name, len(v) / SR))
        total += len(v) / SR
    write_wav(os.path.join(out, "dictaphone_hiss_loop.wav"), make_hiss_loop(rng))
    write_wav(os.path.join(out, "dictaphone_play.wav"), make_play(rng))
    write_wav(os.path.join(out, "dictaphone_stop.wav"), make_stop(rng))
    print("voice total %.1f s" % total)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
