"""Shaded height preview of the V5 terrain -> production/qa/evidence/env-v5-heightmap.png (no UE needed)."""
import sys
exec(open(r'D:\Unreal engine\Game\tools\env\env_lib_v5.py').read())
import bpy
W = 900; Hh = 900; R = 1500.0
img = bpy.data.images.new('p', W, Hh)
px = [0.0] * (W * Hh * 4)
hs = [[H(-R + 2 * R * i / (W - 1), -R + 2 * R * j / (Hh - 1)) for j in range(Hh)] for i in range(W)]
for i in range(W):
    for j in range(Hh):
        h = hs[i][j]
        dx = (hs[min(W - 1, i + 1)][j] - hs[max(0, i - 1)][j]) / (4 * R / W)
        dy = (hs[i][min(Hh - 1, j + 1)] - hs[i][max(0, j - 1)]) / (4 * R / Hh)
        shade = max(0.0, min(1.0, 0.5 + 0.5 * (-dx * 0.6 - dy * 0.5) / math.sqrt(1 + dx * dx + dy * dy)))
        t = max(0.0, min(1.0, h / 700.0))
        v = 0.12 + 0.55 * shade * (0.5 + 0.8 * t) + 0.3 * t
        k = (j * W + i) * 4
        px[k:k + 4] = [v * 0.9, v * 0.95, v, 1.0]
img.pixels = px
img.filepath_raw = r'D:\Unreal engine\Game\production\qa\evidence\env-v5-heightmap.png'
img.file_format = 'PNG'; img.save()
print('max', max(max(r) for r in hs))
