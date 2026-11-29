"""Render the dictaphone-menu waveform: vertical rounded bars whose heights follow Elias's real voice.

Usage (repo root):
  "D:/Unreal engine/Tools/audio-venv/Scripts/python.exe" tools/audio/tape_waveform.py WAV_DIR OUT_PNG

Reads WAV_DIR/elias_log01_01.wav ... _10.wav (the processed 48 kHz mono files from dictaphone_filter.py),
joins them in order (the same order and durations the game's timeline uses), and writes one transparent PNG
of white bars. The UI tints the same image twice: dim for the unplayed part, amber for the played part.
Prints the per-line start times so the game's hard-coded timeline can be checked against the audio.
"""
import struct
import sys
import wave
import zlib

import numpy as np

BARS = 120            # bars across the whole tape
BAR_W = 8             # px
GAP = 4               # px
H = 120               # texture height
MIN_H = 10            # quietest bar (pauses still show a dot-like bar)
SS = 4                # supersampling for smooth rounded ends
PAUSE = 0.5           # seconds of silence the game's timeline adds after each line (ListenNext = length + 0.5)


def read_wav(path):
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float64) / 32768.0
    return x, sr


def write_png(path, rgba):
    h, w, _ = rgba.shape
    raw = b"".join(b"\x00" + rgba[y].tobytes() for y in range(h))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main(wav_dir, out_png):
    parts, starts, t = [], [], 0.0
    sr = None
    for i in range(1, 11):
        x, sr = read_wav("%s/elias_log01_%02d.wav" % (wav_dir, i))
        starts.append(round(t, 2))
        x = np.concatenate([x, np.zeros(int(PAUSE * sr))])   # the game leaves PAUSE seconds after every line
        t += len(x) / sr
        parts.append(x)
    tape = np.concatenate(parts)
    print("line starts (s):", starts, " total: %.2f s" % t)

    # RMS per bar, then a gentle curve so quiet speech still shows and loud words do not flatten the rest
    seg = len(tape) // BARS
    rms = np.array([np.sqrt(np.mean(tape[i * seg:(i + 1) * seg] ** 2)) for i in range(BARS)])
    norm = rms / (np.percentile(rms, 97) + 1e-9)
    heights = np.clip(MIN_H + (np.clip(norm, 0, 1) ** 0.55) * (H - MIN_H), MIN_H, H)

    pitch = BAR_W + GAP
    width = BARS * pitch - GAP
    big = np.zeros((H * SS, width * SS), dtype=np.float64)
    yy, xx = np.mgrid[0:H * SS, 0:width * SS]
    r = BAR_W * SS / 2.0
    cy = H * SS / 2.0
    for i, h in enumerate(heights):
        cx = (i * pitch + BAR_W / 2.0) * SS
        half = h * SS / 2.0
        # capsule: distance to the vertical segment [cy-half+r, cy+half-r]
        top, bot = cy - half + r, cy + half - r
        dy = np.where(yy < top, top - yy, np.where(yy > bot, yy - bot, 0.0))
        d = np.sqrt((xx - cx) ** 2 + dy ** 2)
        big = np.maximum(big, (d <= r).astype(np.float64))
    alpha = big.reshape(H, SS, width, SS).mean(axis=(1, 3))
    rgba = np.zeros((H, width, 4), dtype=np.uint8)
    rgba[..., 0:3] = 255
    rgba[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    write_png(out_png, rgba)
    print("wrote %s  %dx%d, %d bars" % (out_png, width, H, BARS))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
