"""Cut menu art from the AI-generated main menu mock-up.

Usage: python menu_art.py SRC_PNG OUT_DIR
Writes: menu_bg.png (mock-up with the button/tagline area darkened so UMG buttons can sit on it; the logo is kept),
        icon_play/refresh/gear/exit.png (white glyphs, alpha cut from the mock-up).
"""
import struct, sys, zlib
import numpy as np

def read_png(p):
    d = open(p, "rb").read(); i = 8; idat = b""; bd = ct = None
    while i < len(d):
        n, = struct.unpack(">I", d[i:i+4]); t = d[i+4:i+8]; c = d[i+8:i+8+n]; i += 12 + n
        if t == b"IHDR": w, h, bd, ct, _, _, il = struct.unpack(">IIBBBBB", c); assert bd == 8 and il == 0 and ct in (2, 6)
        elif t == b"IDAT": idat += c
    ch = 3 if ct == 2 else 4; raw = zlib.decompress(idat); st = w * ch
    out = np.zeros((h, st), np.uint8); prev = np.zeros(st, np.int32); k = 0
    for y in range(h):
        f = raw[k]; line = np.frombuffer(raw[k+1:k+1+st], np.uint8).astype(np.int32); k += 1 + st
        if f == 0: cur = line
        elif f == 1:
            cur = line.copy()
            for x in range(ch, st): cur[x] = (cur[x] + cur[x-ch]) & 255
        elif f == 2: cur = (line + prev) & 255
        elif f == 3:
            cur = line.copy()
            for x in range(st): cur[x] = (cur[x] + (((cur[x-ch] if x >= ch else 0) + prev[x]) >> 1)) & 255
        else:
            cur = line.copy()
            for x in range(st):
                a = cur[x-ch] if x >= ch else 0; b = prev[x]; c2 = prev[x-ch] if x >= ch else 0
                pa, pb, pc = abs(b-c2), abs(a-c2), abs(a+b-2*c2)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c2)
                cur[x] = (cur[x] + pr) & 255
        out[y] = cur; prev = cur
    return out.reshape(h, w, ch)[..., :3].astype(np.float64)

def write_png(p, rgba):
    h, w, _ = rgba.shape
    raw = b"".join(b"\x00" + rgba[y].tobytes() for y in range(h))
    def ck(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    open(p, "wb").write(b"\x89PNG\r\n\x1a\n" + ck(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + ck(b"IDAT", zlib.compress(raw, 9)) + ck(b"IEND", b""))

def smooth(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

src, out = sys.argv[1], sys.argv[2]
im = read_png(src); H, W, _ = im.shape; print("src", W, H)
sx, sy = W / 1672.0, H / 941.0
yy, xx = np.mgrid[0:H, 0:W]; u = xx / sx; v = yy / sy   # coordinates in the 1672x941 reference
# darken the baked-in buttons + tagline (x < 700, y > 462), feathered; logo above stays
mx = 1 - smooth(640, 800, u); my = smooth(440, 540, v)
mask = np.clip(mx * my, 0, 1)
dark = im * 0.0 + np.array([3, 3, 5])
bg = im * (1 - mask[..., None]) + dark * mask[..., None]
write_png(f"{out}/menu_bg.png", np.dstack([np.clip(bg, 0, 255), np.full((H, W), 255)]).astype(np.uint8))
# glyphs: alpha = min(R,G,B) so the red button background drops out
for name, (x0, y0, x1, y1) in {"play": (170, 498, 224, 548), "refresh": (168, 582, 222, 630),
                               "gear": (168, 660, 222, 708), "exit": (170, 738, 224, 786)}.items():
    c = im[int(y0*sy):int(y1*sy), int(x0*sx):int(x1*sx)]
    a = np.clip((c.min(axis=2) - 60) / 140.0, 0, 1) * 255
    write_png(f"{out}/icon_{name}.png", np.dstack([np.full(c.shape, 255.0), a[..., None]]).astype(np.uint8) if False else np.dstack([np.full(c.shape[:2] + (3,), 255.0), a]).astype(np.uint8))
print("ok")
