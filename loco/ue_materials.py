"""Create the Unreal materials for the locomotive (run through the MCP script tool; imported here only for the shader text).

Each material is  Custom(HLSL)  with inputs  P (AbsoluteWorldPosition? no -> object-space position) and N (vertex normal)
Outputs: BaseColor via Custom_0, Roughness via a second Custom, Metallic constant, Normal bump left to the mesh.
All procedural, so no textures: tile-less fbm in object space (the UV is a per-face box projection at 0.5 uv per metre).
"""

COMMON = r'''
float hash13(float3 p){ p = frac(p * 0.1031); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
float vnoise(float3 p){
  float3 i = floor(p); float3 f = frac(p); f = f*f*(3.0-2.0*f);
  float a=hash13(i), b=hash13(i+float3(1,0,0)), c=hash13(i+float3(0,1,0)), d=hash13(i+float3(1,1,0));
  float e=hash13(i+float3(0,0,1)), g=hash13(i+float3(1,0,1)), h=hash13(i+float3(0,1,1)), k=hash13(i+float3(1,1,1));
  return lerp(lerp(lerp(a,b,f.x),lerp(c,d,f.x),f.y), lerp(lerp(e,g,f.x),lerp(h,k,f.x),f.y), f.z);
}
float fbm3(float3 p){ float s=0, a=0.5; for(int i=0;i<5;i++){ s+=vnoise(p)*a; p*=2.03; a*=0.5;} return s; }
'''
