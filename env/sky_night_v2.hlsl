float3 d = normalize(N);
float h = saturate(d.z * 1.35 + 0.10);
float3 horizon = float3(0.060, 0.080, 0.135);
float3 zenith  = float3(0.010, 0.014, 0.036);
float3 sky = lerp(horizon, zenith, pow(h, 0.5));
float3 moonDir = normalize(float3(0.30, -0.62, 0.42));
float md = dot(d, moonDir);
float disc = smoothstep(0.9990, 0.9994, md);                 // larger disc
float glowWide = pow(saturate(md), 14.0) * 0.20;               // wide soft glow
float glowMid  = pow(saturate(md), 120.0) * 0.55;
float glowTight = pow(saturate(md), 900.0) * 0.9;
float halo = glowWide + glowMid + glowTight;
// cloud layers: two noise fields at different scales, drifting detail
float f = 0.0; float a = 0.5; float3 p = d * 2.2 + float3(3.1, 1.7, 9.2);
for (int i = 0; i < 5; i++) {
 float3 ip = floor(p); float3 fp = frac(p); fp = fp * fp * (3.0 - 2.0 * fp); float n = 0.0;
 for (int k = 0; k < 8; k++) {
  float3 o = float3(k & 1, (k >> 1) & 1, (k >> 2) & 1);
  float3 q = ip + o;
  float hh = frac(sin(dot(q, float3(127.1, 311.7, 74.7))) * 43758.5453);
  float w = (o.x > 0.5 ? fp.x : 1.0 - fp.x) * (o.y > 0.5 ? fp.y : 1.0 - fp.y) * (o.z > 0.5 ? fp.z : 1.0 - fp.z);
  n += hh * w;
 }
 f += n * a; a *= 0.52; p *= 2.1;
}
float cover = smoothstep(0.40, 0.66, f) * smoothstep(-0.02, 0.22, d.z);
float edge  = saturate(cover * (1.0 - cover) * 4.0);               // bright rim where a cloud thins out
float near = saturate(pow(saturate(md), 6.0) * 1.4);               // clouds near the moon catch its light
float3 col = sky * 230.0 * (1.0 - 0.62 * cover);
col += cover * float3(0.34, 0.40, 0.55) * 40.0;                    // moonlit cloud body
col += edge * near * float3(0.75, 0.82, 1.0) * 950.0;              // silver rim light on cloud edges
col += cover * float3(0.50, 0.58, 0.75) * (halo * 900.0);
col += disc * float3(1.0, 0.97, 0.90) * 9000.0 * (1.0 - 0.75 * cover);
col += halo * float3(0.6, 0.7, 1.0) * 300.0 * (1.0 - 0.8 * cover);
return col;
