"""Regenerate the 9 terrain+forest chunks (V5 alpine) as Env_Chunk_<c>_<r>_<SUFFIX>.fbx in assets/models/env/.

blender -b --factory-startup --python tools/env/regen_all_v5.py -- V5 [only_c only_r]
"""
import sys, time
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['V5']
SUFFIX = args[0]
ONLY = (int(args[1]), int(args[2])) if len(args) >= 3 else None
t0 = time.time()
exec(open(r'D:\Unreal engine\Game\tools\env\env_lib_v5.py').read())
print('grid', NX, NY, 'heights min/max', round(min(min(r) for r in Hm), 1), round(max(max(r) for r in Hm), 1), 'prep s', round(time.time() - t0, 1))
mat = get_mat()
total = 0
for ci in range(3):
    for cj in range(3):
        if ONLY and (ci, cj) != ONLY:
            continue
        bm = build_terrain_chunk(ci, cj)
        nt = plant_forest(bm, ci, cj, 101 + ci * 10 + cj)
        p, f = export_bm(bm, 'Env_Chunk_%d_%d_%s' % (ci, cj, SUFFIX), mat)
        total += f
        print('chunk', ci, cj, 'trees', nt, 'faces', f, 'KB', os.path.getsize(p) // 1024, 't', round(time.time() - t0, 1))
print('total faces', total, 'seconds', round(time.time() - t0, 1))
