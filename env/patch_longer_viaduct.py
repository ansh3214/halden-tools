import os
D = r'D:\Unreal engine\Game\tools\env'
def rd(n): return open(os.path.join(D, n), encoding='utf8').read()
def wr(n, s): open(os.path.join(D, n), 'w', encoding='utf8').write(s)

# ------------------------------------------------ terrain: stretch the +x side so the viaduct can run to x = 345 m
s = rd('env_lib_v5.py')
s = s.replace("DECK = -1.2\nHALF = 145.0", "DECK = -1.2\nHALF = 145.0\nHALF_R = 345.0          # far (+x) abutment; the near/tunnel side stays at HALF\nSHIFT = HALF_R - HALF")
s = s.replace("    ax = abs(x); ay = abs(y)\n    r = math.hypot(x, y)",
              "    xc = x if x <= 0 else max(0.0, x - SHIFT)          # structural terms see the +x half stretched by SHIFT\n    ax = abs(xc); ay = abs(y)\n    r = math.hypot(x, y)")
s = s.replace("    if x > HALF - 5 and ay < 6:\n        h = min(h, DECK - 0.6 + (0 if ax < HALF + 25 else 0.12 * (ax - HALF - 25)))",
              "    if x > HALF_R - 5 and ay < 6:\n        h = min(h, DECK - 0.6 + (0 if x < HALF_R + 25 else 0.12 * (x - HALF_R - 25)))")
s = s.replace("corridor = abs(py) < 9 and abs(px) < HALF + 40", "corridor = abs(py) < 9 and (-HALF - 40) < px < (HALF_R + 40)")
wr('env_lib_v5.py', s)

# ------------------------------------------------ viaduct: N bays, far abutment at 345 m
v = rd('make_viaduct_v2.py')
v = v.replace("X_L, X_R = -163.0, 160.0\nSPAN = 24.0\nSUPPORTS = [-144.0 + SPAN * k for k in range(13)]     # 0 and 12 are the abutments",
              "SPAN = 24.0\nNB = 20                                                  # bays (was 12)\nSUPPORTS = [-144.0 + SPAN * k for k in range(NB + 1)]   # 0 and NB are the abutments\nX_L, X_R = -163.0, SUPPORTS[-1] + 16.0")
v = v.replace("        if k == 0:\n            pts.append((xr, ZB))\n        elif k == 12:", "        if k == 0:\n            pts.append((xr, ZB))\n        elif k == NB:")
v = v.replace("        if k < 12:\n            pts.append", "        if k < NB:\n            pts.append")
v = v.replace("for k in (0, 12):", "for k in (0, NB):")
v = v.replace("for k in range(12):\n    cx = SUPPORTS[k] + SPAN / 2.0", "for k in range(NB):\n    cx = SUPPORTS[k] + SPAN / 2.0")
v = v.replace("for k in range(13):\n    xs_ = SUPPORTS[k]\n    for side in (1.0, -1.0):\n        z_top", "for k in range(NB + 1):\n    xs_ = SUPPORTS[k]\n    for side in (1.0, -1.0):\n        z_top")
wr('make_viaduct_v2.py', v)
print('patched', 'NB' in v, 'HALF_R' in s)
