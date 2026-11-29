"""Regenerate all 9 terrain+forest chunks as Env_Chunk_<c>_<r>_<SUFFIX>.fbx in assets/models/env/.

blender -b --factory-startup --python tools/env/regen_all.py -- V3

Change SUFFIX each time: Unreal's import_file cannot overwrite an existing asset, so import the new
FBXs under the new names, set material slot `M_Env_UV`, enable Nanite, then swap the level actors.
"""
import sys, time
SUFFIX = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'V3'
exec(open(r'D:\Unreal engine\Game\tools\env\env_lib.py').read())
t0 = time.time()
mat = get_mat()
total = 0
for ci in range(3):
    for cj in range(3):
        bm = build_terrain_chunk(ci, cj)
        nt = plant_forest(bm, ci, cj, 101 + ci * 10 + cj)
        p, f = export_bm(bm, 'Env_Chunk_%d_%d_%s' % (ci, cj, SUFFIX), mat)
        total += f
        print('chunk', ci, cj, 'trees', nt, 'faces', f, 'KB', os.path.getsize(p) // 1024)
print('total faces', total, 'seconds', round(time.time() - t0, 1))
