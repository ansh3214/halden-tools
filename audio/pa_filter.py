"""PA / train-speaker treatment for Dane's announcement lines.

Usage (from the repo root):
  "D:/Unreal engine/Tools/audio-venv/Scripts/python.exe" tools/audio/pa_filter.py IN.(mp3|wav) OUT.wav [--chime=CHIME.mp3]
  (--chime puts the PA "ding-dong" in front of the line, through the same speaker chain.)

Chain (same settings for every line, so the PA sounds like ONE speaker system):
  voice -> loudness lift -> narrow speaker band (320 Hz .. 3.6 kHz, +presence at ~1.8 kHz)
        -> compression -> soft speaker saturation -> small room echo
        -> static bed (hiss that rises in the gaps) + crackle pops + faint mains hum
        -> mic-on click at the start, mic-off click at the end -> normalise.
Output: 48 kHz, 16-bit, mono WAV.
"""
import sys
import wave

import miniaudio
import numpy as np

SR = 48000
LEAD = 0.55   # seconds of static before the voice (PA switching on)
TAIL = 0.80   # seconds of static after the voice (PA switching off)
SEED = 20261122  # fixed so every render is identical
CHIME_LEVEL = 0.75  # chime peak relative to the voice before the speaker chain
CHIME_GAP = 0.35    # seconds of quiet between the chime and the voice
FADE_OUT = 0.70     # seconds, smooth cosine fade at the very end
STATIC_HISS = (0.012, 0.026)   # (under the voice, in the gaps); lowered 2026-11-22
STATIC_POPS = 0.22
HUM = 0.005


def decode(path):
    d = miniaudio.decode_file(path, output_format=miniaudio.SampleFormat.FLOAT32,
                              nchannels=1, sample_rate=SR)
    return np.asarray(d.samples, dtype=np.float32)


def spectral_filter(x, curve_fn):
    n = len(x)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    return np.fft.irfft(spec * curve_fn(freqs), n)


def speaker_curve(f):
    f = np.maximum(f, 1.0)
    hp = 1.0 / np.sqrt(1.0 + (320.0 / f) ** 8)      # steep high-pass
    lp = 1.0 / np.sqrt(1.0 + (f / 3600.0) ** 8)     # steep low-pass
    presence = 1.0 + 0.9 * np.exp(-0.5 * (np.log(f / 1800.0) / 0.35) ** 2)
    return hp * lp * presence


def compress(x, thresh_db=-26.0, ratio=4.0, attack=0.004, release=0.12, makeup_db=9.0):
    a_att = np.exp(-1.0 / (attack * SR))
    a_rel = np.exp(-1.0 / (release * SR))
    env = 0.0
    out = np.empty_like(x)
    th = 10 ** (thresh_db / 20.0)
    mk = 10 ** (makeup_db / 20.0)
    for i, v in enumerate(x):
        a = abs(float(v))
        env = a + a_att * (env - a) if a > env else a + a_rel * (env - a)
        if env > th:
            gain = (th * (env / th) ** (1.0 / ratio)) / env
        else:
            gain = 1.0
        out[i] = v * gain * mk
    return out


def smooth(x, win):
    k = np.ones(win) / win
    return np.convolve(x, k, mode="same")


def trim_silence(x, rel=0.01):
    idx = np.where(np.abs(x) > rel * np.max(np.abs(x)))[0]
    return x[idx[0]:idx[-1] + 1] if len(idx) else x


def process(in_path, out_path, chime_path=None):
    rng = np.random.default_rng(SEED)
    voice = decode(in_path)
    voice = voice / (np.max(np.abs(voice)) + 1e-9)
    parts = [np.zeros(int(LEAD * SR), np.float32)]
    if chime_path:
        chime = trim_silence(decode(chime_path))
        chime = chime / (np.max(np.abs(chime)) + 1e-9) * CHIME_LEVEL
        parts += [chime, np.zeros(int(CHIME_GAP * SR), np.float32)]
    parts += [voice, np.zeros(int(TAIL * SR), np.float32)]
    voice = np.concatenate(parts)
    n = len(voice)

    v = spectral_filter(voice, speaker_curve)
    v = compress(v)
    v = np.tanh(2.2 * v / (np.max(np.abs(v)) + 1e-9)) * 0.9   # speaker saturation

    # small room echo (three filtered taps)
    echo = np.zeros(n)
    for d, g in [(0.085, 0.30), (0.19, 0.17), (0.33, 0.09)]:
        k = int(d * SR)
        echo[k:] += v[:-k] * g
    echo = spectral_filter(echo, lambda f: 1.0 / np.sqrt(1.0 + (f / 2400.0) ** 4))
    v = v + echo

    # voice activity (for static ducking)
    env = smooth(np.abs(v), int(0.05 * SR))
    env = env / (np.max(env) + 1e-9)
    gap = np.clip(1.0 - env * 6.0, 0.0, 1.0)            # 1 in silence, 0 while talking
    gap = smooth(gap, int(0.04 * SR))

    # static bed: band-limited hiss, louder in gaps
    hiss = rng.standard_normal(n)
    hiss = spectral_filter(hiss, lambda f: (1.0 / np.sqrt(1.0 + (260.0 / np.maximum(f, 1)) ** 4))
                           / np.sqrt(1.0 + (np.maximum(f, 1) / 5200.0) ** 4))
    hiss = hiss / (np.std(hiss) + 1e-9)
    static = hiss * (STATIC_HISS[0] + STATIC_HISS[1] * gap)

    # crackle pops
    pops = np.zeros(n)
    count = int((n / SR) * 9)
    for pos in rng.integers(0, n - 400, count):
        amp = rng.uniform(0.15, 0.7) * rng.choice([-1.0, 1.0])
        length = int(rng.uniform(0.002, 0.012) * SR)
        pops[pos:pos + length] += amp * np.exp(-np.arange(length) / (0.0025 * SR))
    pops = spectral_filter(pops, lambda f: 1.0 / np.sqrt(1.0 + (f / 4500.0) ** 4)) * (STATIC_POPS + STATIC_POPS * gap)

    # faint 50 Hz mains buzz
    t = np.arange(n) / SR
    hum = HUM * (np.sin(2 * np.pi * 50 * t) + 0.5 * np.sin(2 * np.pi * 100 * t))

    # mic-on / mic-off clicks
    clicks = np.zeros(n)
    for pos, amp in [(int(0.06 * SR), 0.55), (n - int(0.78 * SR), 0.45)]:
        ln = int(0.02 * SR)
        clicks[pos:pos + ln] += amp * np.exp(-np.arange(ln) / (0.004 * SR)) * np.sin(2 * np.pi * 900 * np.arange(ln) / SR)

    mix = v * 1.0 + static + pops + hum + clicks
    mix = np.tanh(1.15 * mix)
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.93

    # fades: tiny fade-in (no pop) and a smooth fade-out so the end never cuts
    fin = int(0.005 * SR)
    fout = int(FADE_OUT * SR)
    mix[:fin] *= np.linspace(0.0, 1.0, fin)
    mix[-fout:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fout)))

    pcm = (mix * 32767).astype(np.int16)
    with wave.open(out_path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("wrote", out_path, round(n / SR, 2), "s, voice starts at", LEAD, "s")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--chime=")]
    chime = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--chime=")), None)
    if len(args) != 2:
        print(__doc__)
        sys.exit(1)
    process(args[0], args[1], chime)
