// Shared pieces: textures, toon/ink material, puffy low-poly characters, sky shader.
import * as THREE from "../vendor/three/build/three.module.min.js";
THREE.ColorManagement.enabled = false;
export { THREE };
export const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const ss = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
export const rng = s => () => { s = (s * 16807) % 2147483647; return s / 2147483647; };

export function tex(w, h, draw, { grime = .16, repeat, seed = 7, near = false } = {}) {
  const c = document.createElement("canvas"); c.width = w; c.height = h;
  const g = c.getContext("2d"), r = rng(seed); draw(g, w, h, r);
  if (grime) {
    for (let i = 0; i < w * h / 30; i++) { g.fillStyle = r() > .5 ? `rgba(30,0,60,${grime * r()})` : `rgba(255,240,200,${grime * .6 * r()})`; const s = 1 + r() * r() * 9; g.fillRect(r() * w, r() * h, s, s * (.4 + r())); }
    for (let i = 0; i < 10; i++) { const x = r() * w, y = r() * h, q = g.createRadialGradient(x, y, 0, x, y, w * .3); q.addColorStop(0, `rgba(20,0,50,${grime})`); q.addColorStop(1, "rgba(20,0,50,0)"); g.fillStyle = q; g.fillRect(0, 0, w, h); }
  }
  const t = new THREE.CanvasTexture(c); t.magFilter = near ? THREE.NearestFilter : THREE.LinearFilter; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...repeat); }
  return t;
}

// ---- toon + ink ------------------------------------------------------------
export const G = {   // globals every toon material shares
  uL: { value: V(.5, .8, .6).normalize() }, uLC: { value: new THREE.Color("#fff3d8") }, uSh: { value: new THREE.Color("#5a4bb8") },
  uRim: { value: new THREE.Color("#ff4fc3") }, uRimDir: { value: V(-1, .3, -.4).normalize() },
};
const WARP = `uniform vec4 uW; uniform vec3 uWo;            // uW: wiggle amp, freq, phase, taper
vec3 warp(vec3 p){ float d=uWo.y-p.y; float k=clamp(d*.35,0.,1.);
  p.x+=sin(d*uW.y+uW.z)*uW.x*k; p.z+=cos(d*uW.y*.8+uW.z*1.3)*uW.x*k*.7; return p; }`;
export function charU() { return { uW: { value: new THREE.Vector4(0, 3, 0, 0) }, uWo: { value: V(0, 0, 0) }, uTint: { value: new THREE.Color(1, 1, 1) }, uMono: { value: 0 }, uA: { value: 1 } }; }
export function toon(color, u, { map = null, glow = 0 } = {}) {
  return new THREE.ShaderMaterial({
    uniforms: { ...G, ...u, uC: { value: new THREE.Color(color) }, uMap: { value: map }, uHas: { value: map ? 1 : 0 }, uGlow: { value: glow } }, transparent: false,
    vertexShader: `${WARP} varying vec3 vN,vP; varying vec2 vU; void main(){ vU=uv; vec4 w=modelMatrix*vec4(position,1.); w.xyz=warp(w.xyz); vP=w.xyz;
      vN=normalize(transpose(inverse(mat3(modelMatrix)))*normal); gl_Position=projectionMatrix*viewMatrix*w; }`,
    fragmentShader: `uniform vec3 uL,uLC,uSh,uRim,uRimDir,uC,uTint; uniform sampler2D uMap; uniform float uHas,uGlow,uMono,uA; varying vec3 vN,vP; varying vec2 vU;
      void main(){ vec3 n=normalize(vN); vec3 c=uC; if(uHas>.5){ vec4 m=texture2D(uMap,vU); c=mix(c,m.rgb,m.a);} 
        vec3 v=normalize(cameraPosition-vP); float d=dot(n,uL); float hatch=step(.5,fract((gl_FragCoord.x+gl_FragCoord.y)*.25));
        float lit=d>.22?1.:(d>-.08?hatch:0.); vec3 o=mix(c*uSh*1.05,c*uLC,lit);
        if(d>.86) o=mix(o,vec3(1.),.18);
        float r=smoothstep(.55,.6,1.-dot(n,v))*step(.1,dot(n,uRimDir)); o=mix(o,uRim,r*.85);
        o=mix(o,c,uGlow); float l=dot(o,vec3(.35,.5,.15)); o=mix(o,vec3(l*1.25),uMono)*uTint;
        if(uA<1.){ float k=fract(sin(dot(floor(gl_FragCoord.xy),vec2(12.9,78.2)))*43758.5); if(k>uA) discard; }
        gl_FragColor=vec4(o,1.); }`,
  });
}
export function ink(u, w = 1.5, col = "#140626") {
  return new THREE.ShaderMaterial({
    uniforms: { ...u, uI: { value: new THREE.Color(col) }, uWd: { value: w } }, side: THREE.BackSide,
    vertexShader: `${WARP} uniform float uWd; void main(){ vec4 w=modelMatrix*vec4(position,1.); w.xyz=warp(w.xyz); vec3 n=normalize(transpose(inverse(mat3(modelMatrix)))*normal);
      vec4 p=projectionMatrix*viewMatrix*w; vec4 q=projectionMatrix*viewMatrix*vec4(w.xyz+n*.01,1.); vec2 d=(q.xy/q.w-p.xy/p.w)*vec2(9.,16.); float L=length(d);
      if(L>1e-6) p.xy+=normalize(d)/vec2(9.,16.)*uWd*.05*p.w*clamp(4./p.w,.35,1.); gl_Position=p; }`,
    fragmentShader: `uniform vec3 uI,uTint; uniform float uA; void main(){ if(uA<1.){ float k=fract(sin(dot(floor(gl_FragCoord.xy),vec2(12.9,78.2)))*43758.5); if(k>uA) discard; } gl_FragColor=vec4(uI*uTint,1.); }`,
  });
}
const DEF = charU();
export function inked(geo, color, opt = {}, u = DEF, w = 1.3) {
  const g = new THREE.Group(), m = new THREE.Mesh(geo, toon(color, u, opt)); m.castShadow = true; g.add(m);
  if (w) g.add(new THREE.Mesh(geo, ink(u, w))); g.body = m; return g;
}

// puffy limb: unit length along +y, rings of padding
function puff(r0, r1, rings, amp = .16, seg = 9) {
  const p = [new THREE.Vector2(.001, 0)], N = rings * 4;
  for (let i = 0; i <= N; i++) { const t = i / N; p.push(new THREE.Vector2(lerp(r0, r1, t) * (1 - amp + amp * 2 * Math.abs(Math.sin(t * Math.PI * rings)) ** .6), t)); }
  p.push(new THREE.Vector2(.001, 1)); return new THREE.LatheGeometry(p, seg);
}
const UP = V(0, 1, 0);
function between(o, a, b, front) {
  const y = b.clone().sub(a), l = y.length() || 1e-4; y.divideScalar(l);
  let x = y.clone().cross(front || V(0, 0, 1)); if (x.lengthSq() < 1e-4) x = y.clone().cross(V(1, 0, 0)); x.normalize();
  o.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x.negate(), y, x.clone().cross(y))); o.position.copy(a); return l;
}
function ik(a, t, l1, l2, pole) {
  const d = t.clone().sub(a), L = clamp(d.length(), .05, (l1 + l2) * .999); d.normalize(); const end = a.clone().addScaledVector(d, L);
  const c = (l1 * l1 + L * L - l2 * l2) / (2 * L), h = Math.sqrt(Math.max(0, l1 * l1 - c * c));
  const p = pole.clone().addScaledVector(d, -pole.dot(d)).normalize(); return [a.clone().addScaledVector(d, c).addScaledVector(p, h), end];
}

export function drawFace(g, f, skin, hair) {
  const { open = 1, mouth = "flat", look = [0, 0], brow = 0, blush = 1 } = f;
  g.fillStyle = skin; g.fillRect(0, 0, 128, 128);
  if (blush) { g.fillStyle = "rgba(255,60,110,.38)"; for (const x of [27, 101]) { g.beginPath(); g.ellipse(x, 82, 12, 7, 0, 0, 7); g.fill(); } }
  for (const s of [-1, 1]) {
    const x = 64 + s * 25, y = 62, h = 15 * open;
    if (open > .12) {
      g.save(); g.beginPath(); g.ellipse(x, y, 13, h, 0, 0, 7); g.clip(); g.fillStyle = "#fff"; g.fillRect(x - 20, y - 20, 40, 40);
      g.fillStyle = "#1b0a33"; g.beginPath(); g.ellipse(x + look[0] * 6, y + look[1] * 6, 7.5, 10, 0, 0, 7); g.fill();
      g.fillStyle = "#fff"; g.fillRect(x + look[0] * 6 - 4, y + look[1] * 6 - 6, 4, 4); g.restore();
    }
    g.strokeStyle = "#1b0a33"; g.lineWidth = 5; g.beginPath(); g.moveTo(x - 14, y - h * .75 + 2); g.quadraticCurveTo(x, y - h - 3, x + 14, y - h * .75 + 2); g.stroke();
    g.strokeStyle = hair; g.lineWidth = 6; g.beginPath(); g.moveTo(x - s * 12, y - 26 + brow * 6); g.lineTo(x + s * 13, y - 26 - brow * 4); g.stroke();
  }
  g.strokeStyle = "#5a1030"; g.fillStyle = "#5a1030"; g.lineWidth = 5; g.lineCap = "round"; g.beginPath();
  if (mouth === "flat") { g.moveTo(54, 95); g.lineTo(74, 95); g.stroke(); }
  if (mouth === "smile") { g.arc(64, 84, 15, .35, 2.8); g.stroke(); }
  if (mouth === "sad") { g.arc(64, 112, 13, 3.6, 5.85); g.stroke(); }
  if (mouth === "grin") { g.arc(64, 84, 18, 0, Math.PI); g.closePath(); g.fill(); g.fillStyle = "#fff"; g.fillRect(49, 84, 30, 5); g.fillStyle = "#ff5a7a"; g.beginPath(); g.ellipse(64, 98, 8, 4, 0, 0, 7); g.fill(); }
  if (mouth === "o") { g.ellipse(64, 96, 8, 10, 0, 0, 7); g.fill(); }
  if (mouth === "chew") { g.moveTo(50, 100); g.quadraticCurveTo(57, 94, 64, 100); g.quadraticCurveTo(71, 106, 78, 100); g.stroke(); }
}

export class Char {
  constructor(o) {
    this.o = o; this.u = charU(); this.root = new THREE.Group(); const P = this.p = {}, u = this.u;
    const add = (n, geo, col, opt, w) => { const g = inked(geo, col, opt, u, w); this.root.add(g); P[n] = g; return g; };
    const jt = tex(64, 64, (g, w, h) => { g.fillStyle = o.jacket; g.fillRect(0, 0, w, h); g.fillStyle = o.stripe; g.fillRect(0, h * .56, w, h * .1); g.fillStyle = "rgba(0,0,0,.35)"; g.fillRect(w * .245, 0, 2, h); }, { grime: .1 });
    add("torso", puff(.2, .19, 4, .1, 12), o.jacket, { map: jt }); add("hips", new THREE.SphereGeometry(.19, 10, 7), o.pants);
    add("collar", new THREE.TorusGeometry(.115, .055, 6, 12).rotateX(Math.PI / 2), o.stripe);
    for (const s of ["L", "R"]) {
      add("ua" + s, puff(.105, .1, 3), o.jacket); add("fa" + s, puff(.112, .078, 3), o.jacket); add("sh" + s, new THREE.SphereGeometry(.112, 9, 7), o.jacket); add("el" + s, new THREE.SphereGeometry(.1, 9, 7), o.jacket);
      add("th" + s, puff(.125, .1, 2, .07), o.pants); add("sn" + s, puff(.1, .105, 3, .1), o.pants); add("kn" + s, new THREE.SphereGeometry(.1, 9, 7), o.pants);
      const b = new THREE.Group(), bs = inked(new THREE.BoxGeometry(.17, .13, .32, 2, 2, 3).translate(0, .0, .06), o.boots, {}, u), so = inked(new THREE.BoxGeometry(.19, .05, .35).translate(0, -.08, .06), o.stripe, {}, u); b.add(bs, so); this.root.add(b); P["ft" + s] = b;
      const h = new THREE.Group(); h.add(inked(new THREE.BoxGeometry(.135, .13, .07, 2, 2, 1).translate(0, .065, 0), o.glove, {}, u, 1)); h.f = [];
      for (let i = 0; i < 4; i++) { const k = new THREE.Group(); k.position.set((i - 1.5) * .037, .125, 0); const a = inked(new THREE.CapsuleGeometry(.021, .055, 2, 6).translate(0, .035, 0), o.glove, {}, u, .8), k2 = new THREE.Group(); k2.position.y = .07; k2.add(inked(new THREE.CapsuleGeometry(.019, .045, 2, 6).translate(0, .025, 0), o.glove, {}, u, .8)); k.add(a, k2); k.k2 = k2; h.add(k); h.f.push(k); }
      const th = new THREE.Group(); th.position.set(s === "L" ? -.07 : .07, .04, .01); th.rotation.z = s === "L" ? .8 : -.8; th.add(inked(new THREE.CapsuleGeometry(.023, .07, 2, 6).translate(0, .045, 0), o.glove, {}, u, .8)); h.add(th); h.th = th;
      const cf = inked(new THREE.CylinderGeometry(.075, .085, .06, 9), o.stripe, {}, u); h.add(cf); this.root.add(h); P["hd" + s] = h;
    }
    // head
    const H = P.head = new THREE.Group(); this.root.add(H);
    this.fc = document.createElement("canvas"); this.fc.width = this.fc.height = 128; this.ft = new THREE.CanvasTexture(this.fc); this.ft.generateMipmaps = false; this.ft.minFilter = THREE.LinearFilter;
    const hg = new THREE.SphereGeometry(.17, 16, 12); { const p = hg.attributes.position, q = hg.attributes.uv; for (let i = 0; i < p.count; i++) { let x = p.getX(i), y = p.getY(i), z = p.getZ(i); const j = y < 0 ? 1 + y * 1.3 : 1; x *= j; z *= .96; y *= 1.08; p.setXYZ(i, x, y, z); if (z > 0) q.setXY(i, .5 + x / .33, .5 + (y + .005) / .37); else q.setXY(i, x > 0 ? .99 : .01, .03); } hg.computeVertexNormals(); }
    H.add(inked(hg, o.skin, { map: this.ft }, u)); H.add(inked(new THREE.ConeGeometry(.02, .05, 4).rotateX(-.35).translate(0, -.012, .172), o.skin, {}, u, 0));
    for (const s of [-1, 1]) H.add(inked(new THREE.SphereGeometry(.035, 6, 5).scale(.6, 1, .8).translate(s * .165, -.01, 0), o.skin, {}, u, 1));
    const N = P.neck = inked(new THREE.CylinderGeometry(.06, .07, 1, 7).translate(0, .5, 0), o.skin, {}, u); this.root.add(N);
    if (o.hair === "bob") {
      const cap = new THREE.SphereGeometry(.195, 14, 9, 0, 6.3, 0, 1.75); H.add(inked(cap.rotateX(-.45).translate(0, .025, -.02), o.hairC, {}, u));
      for (let i = 0; i < 9; i++) { const a = Math.PI * (.02 + i / 8 * .96) + Math.PI, l = .2 + .03 * (i % 2); const x = Math.cos(a) * .165, z = Math.sin(a) * .15 - .01; const c = new THREE.ConeGeometry(.075, l, 5).rotateX(Math.PI).translate(x * 1.03, -.07, z); H.add(inked(c, o.hairC, {}, u)); }
      for (let i = 0; i < 4; i++) H.add(inked(new THREE.ConeGeometry(.045, .13, 4).rotateX(Math.PI).rotateZ((i - 1.5) * .22).translate((i - 1.5) * .07, .095, .155 - Math.abs(i - 1.5) * .014), o.hairC, {}, u));
      const be = new THREE.SphereGeometry(.205, 14, 7, 0, 6.3, 0, 1.45).scale(1, .95, 1); H.add(inked(be.rotateX(-.25).translate(0, .06, -.02), o.beanie, {}, u)); H.add(inked(new THREE.TorusGeometry(.193, .032, 6, 16).rotateX(Math.PI / 2 - .25).translate(0, .083, -.018), o.stripe, {}, u)); H.add(inked(new THREE.IcosahedronGeometry(.055, 1).translate(0, .28, -.07), o.stripe, {}, u));
    } else {
      const r = rng(5); for (let i = 0; i < 26; i++) { const a = i * 2.4, e = .12 + 1.15 * Math.sqrt(i / 26); const d = V(Math.sin(e) * Math.cos(a), Math.cos(e), Math.sin(e) * Math.sin(a) - .25).normalize(); if (d.z > .45 && d.y < .62) continue; H.add(inked(new THREE.IcosahedronGeometry(.062 + r() * .018, 0).translate(d.x * .155, d.y * .17 + .025, d.z * .155), o.hairC, {}, u, 1)); }
    }
    if (o.helmet) {
      const gl = new THREE.Mesh(new THREE.SphereGeometry(.275, 18, 14), new THREE.ShaderMaterial({ uniforms: { ...G, uTint: u.uTint, uA: u.uA }, transparent: true, depthWrite: false,
        vertexShader: `varying vec3 n,p; void main(){ vec4 w=modelMatrix*vec4(position,1.); p=w.xyz; n=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`,
        fragmentShader: `varying vec3 n,p; uniform vec3 uL,uRim,uTint; uniform float uA; void main(){ vec3 v=normalize(cameraPosition-p); float f=1.-max(0.,dot(normalize(n),v)); vec3 h=normalize(v+uL); vec3 rt=normalize(cross(vec3(0.,1.,0.),v)); float s=step(.988,dot(normalize(n),normalize(v*.62+rt*-.5+vec3(0.,.62,0.)))); float s2=step(.996,dot(normalize(n),normalize(v*.62+rt*-.66+vec3(0.,.36,0.))));
          gl_FragColor=vec4((mix(vec3(.4,.95,1.),uRim,f*f)+s+s2)*uTint, (step(.8,f)*.75+f*f*.22+.05+s*.8+s2*.5)*uA); }` })); gl.renderOrder = 5; H.add(gl); this.glass = gl;
      add("ring", new THREE.TorusGeometry(.19, .04, 6, 14).rotateX(Math.PI / 2), o.stripe);
      const pk = new THREE.Group(); pk.add(inked(new THREE.BoxGeometry(.34, .42, .18, 2, 2, 2), o.pack, {}, u)); for (const s of [-1, 1]) pk.add(inked(new THREE.CapsuleGeometry(.055, .26, 3, 7).translate(s * .12, .02, -.11), o.stripe, {}, u)); this.root.add(pk); P.pack = pk;
      const an = inked(new THREE.CylinderGeometry(.008, .008, .28, 4).translate(.13, .32, 0), "#fff", {}, u, .8); an.add(inked(new THREE.IcosahedronGeometry(.03, 1).translate(.13, .47, 0), "#ff3d7f", { glow: 1 }, u, .8)); pk.add(an);
    } else {
      const hd = inked(new THREE.TorusGeometry(.15, .06, 6, 10, Math.PI * 1.2).rotateX(Math.PI / 2 + .3).rotateY(-Math.PI * .1), o.jacket, {}, u); this.root.add(hd); P.hood = hd;
    }
    this.pose({});
  }
  pose(q) {
    const P = this.p, sx = q.stretch || 1;
    const hip = V(...(q.hip || [0, .92, 0])), chest = V(...(q.chest || [hip.x, hip.y + .46, hip.z]));
    const up = chest.clone().sub(hip).normalize(), tw = q.twist || 0, fr = V(Math.sin(tw), 0, Math.cos(tw)); const right = up.clone().cross(fr).normalize(); fr.copy(right).cross(up).normalize();
    const L = between(P.torso, hip.clone().addScaledVector(up, -.05), chest.clone().addScaledVector(up, .05), fr); P.torso.scale.set(1.12, L, .92); P.torso.children.forEach(m => m.rotation.y = 0);
    P.hips.position.copy(hip); P.hips.scale.set(1.05, .85, .9); P.collar.position.copy(chest).addScaledVector(up, .07); P.collar.quaternion.copy(P.torso.quaternion);
    if (P.hood) { P.hood.position.copy(chest).addScaledVector(up, .07).addScaledVector(fr, -.04); P.hood.quaternion.copy(P.torso.quaternion); }
    const nk = chest.clone().addScaledVector(up, .06), hc = q.headAt ? V(...q.headAt) : chest.clone().addScaledVector(up, this.o.helmet ? .30 : .27);
    between(P.neck, nk, hc); P.neck.scale.set(1, nk.distanceTo(hc) - .1, 1); P.head.position.copy(hc);
    P.head.rotation.set(...(q.head || [0, 0, 0]), "YXZ"); P.head.rotation.y += tw * (q.headTw ?? 1);
    if (P.ring) { P.ring.position.copy(chest).addScaledVector(up, .1); P.ring.quaternion.copy(P.torso.quaternion); P.pack.position.copy(chest).addScaledVector(fr, -.27).addScaledVector(up, -.12); P.pack.quaternion.copy(P.torso.quaternion); }
    for (const [s, k] of [["L", 1], ["R", -1]]) {
      const sh = chest.clone().addScaledVector(right, k * .225).addScaledVector(up, -.03), tg = V(...(q["hand" + s] || [k * .32, .78, .08]));
      const [el, ha] = ik(sh, tg, .29, .29, V(...(q["pole" + s] || [k * .6, -.6, -.6])));
      P["sh" + s].position.copy(sh); P["el" + s].position.copy(el); P["ua" + s].scale.set(1, between(P["ua" + s], sh, el), 1); P["fa" + s].scale.set(1, between(P["fa" + s], el, ha), 1);
      const h = P["hd" + s], dir = q["dir" + s] ? V(...q["dir" + s]) : ha.clone().sub(el); between(h, ha, ha.clone().add(dir), V(...(q["palm" + s] || [0, 0, 1]))); const cu = q["curl" + s] ?? .35; h.f.forEach((f, i) => { const c = Array.isArray(cu) ? cu[i] : cu; f.rotation.x = c * 1.5; f.k2.rotation.x = c * 1.7; f.rotation.z = -(i - 1.5) * .13 * (1 - c); }); h.th.rotation.x = (q["thumb" + s] ?? .3); h.scale.setScalar(1.3);
      const hj = hip.clone().addScaledVector(right, k * .1).addScaledVector(up, -.04), ft = V(...(q["foot" + s] || [k * .13, .1, 0])); const [kn, an] = ik(hj, ft, .42, .4, V(...(q["knee" + s] || [k * .15, 0, 1])));
      P["kn" + s].position.copy(kn); P["th" + s].scale.set(1, between(P["th" + s], hj, kn), 1); P["sn" + s].scale.set(1, between(P["sn" + s], kn, an), 1); P["ft" + s].position.copy(an); P["ft" + s].rotation.set(...(q["fr" + s] || [0, k * .2, 0])); P["ft" + s].scale.setScalar(1.1);
    }
    const g = this.fc.getContext("2d"); drawFace(g, q.face || {}, this.o.skin, this.o.hairC); this.ft.needsUpdate = true;
  }
  look({ tint = [1, 1, 1], mono = 0, a = 1 }) { this.u.uTint.value.setRGB(...tint); this.u.uMono.value = mono; this.u.uA.value = a; }
}

// ---- sky: ray-bent black hole, or the inside of one --------------------------
export const skyU = {
  uInv: { value: new THREE.Matrix4() }, uBH: { value: V(0, 0, -14) }, uN: { value: V(.2, .95, .25).normalize() }, uT: { value: 0 }, uMode: { value: 0 }, uFade: { value: 1 }, uDisk: { value: 1 }, uK: { value: 0 },
};
export const sky = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
  uniforms: skyU, depthTest: false, depthWrite: false,
  vertexShader: `varying vec2 v; void main(){ v=position.xy; gl_Position=vec4(position.xy,0.,1.); }`,
  fragmentShader: `precision highp float; varying vec2 v; uniform mat4 uInv; uniform vec3 uBH,uN; uniform float uT,uMode,uFade,uDisk,uK;
  float h3(vec3 p){ p=fract(p*.3183+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
  float n3(vec3 x){ vec3 i=floor(x),f=fract(x); f=f*f*(3.-2.*f); return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z); }
  float fb(vec3 p){ return n3(p)*.55+n3(p*2.1)*.28+n3(p*4.3)*.17; }
  vec3 stars(vec3 d){ vec3 c=vec3(0.); vec3 g=floor(d*46.); float s=h3(g+3.); if(s>.965){ vec3 q=fract(d*46.)-.5; float m=step(length(q),.16+.24*h3(g+9.)*step(.99,s)); vec3 k=s>.99?vec3(1.,.95,.6):(s>.98?vec3(.5,1.,1.):vec3(1.,.6,.9)); c=k*m; } return c; }
  vec3 bg(vec3 d){ float a=fb(d*2.2+4.),b=fb(d*3.1+vec3(9.,2.,uT*.02)); vec3 c=mix(vec3(.07,.03,.24),vec3(.18,.06,.45),a);
    c=mix(c,vec3(.95,.16,.62),smoothstep(.52,.8,a)*.75); c=mix(c,vec3(.05,.72,.78),smoothstep(.5,.78,b)*.7); c=mix(c,vec3(1.,.62,.2),smoothstep(.66,.85,a*b*2.1)*.6); c=floor(c*9.+.5)/9.; return c+stars(d); }
  vec3 pal(float t){ vec3 a=vec3(1.,.98,.75),b=vec3(1.,.78,.12),c=vec3(1.,.32,.25),d=vec3(.95,.15,.75),e=vec3(.3,.3,1.),f=vec3(.05,.85,.9);
    t*=5.; return t<1.?mix(a,b,t):t<2.?mix(b,c,t-1.):t<3.?mix(c,d,t-2.):t<4.?mix(d,e,t-3.):mix(e,f,min(1.,t-4.)); }
  void main(){ vec4 q=uInv*vec4(v,1.,1.); vec3 d=normalize(q.xyz/q.w-cameraPosition); vec3 col;
    if(uMode<.5){
      vec3 p=-uBH, w=d; float D=length(p), b=dot(p,w); float disc=b*b-dot(p,p)+196.; col=vec3(0.); float al=0.; bool hit=false;
      if(D>14.){ if(disc>0.&&b<0.) p+=w*(-b-sqrt(disc)); else hit=false; }
      if(D>14.&&(disc<=0.||b>=0.)){ col=bg(d); }
      else { vec3 hv=cross(p,w); float h2=dot(hv,hv); vec3 dc=vec3(0.);
        for(int i=0;i<130;i++){ float r=length(p); if(r<1.){hit=true;break;} if(r>14.5&&dot(p,w)>0.) break; float s=clamp(r*.12,.05,.8); vec3 o=p;
          w+=-1.5*h2*p/(r*r*r*r*r)*s; p+=w*s; float a=dot(o,uN),e=dot(p,uN);
          if(a*e<0.&&uDisk>.5){ vec3 x=mix(o,p,a/(a-e)); float R=length(x); if(R>2.6&&R<9.5){ vec3 t1=normalize(cross(uN,vec3(.3,.1,1.))),t2=cross(uN,t1); float an=atan(dot(x,t2),dot(x,t1)); float sp=an+uT*5./pow(R,1.5)*2.2;
              float k=(R-2.6)/6.9; float n=n3(vec3(cos(sp)*R*.9,sin(sp)*R*.9,R*3.4)); float n2=n3(vec3(cos(sp)*2.,sin(sp)*2.,R*8.)); float den=smoothstep(0.,.05,k)*smoothstep(1.,.55,k)*(.3+.95*n+.35*n2); den=floor(den*6.+.5)/6.;
              vec3 vel=normalize(cross(uN,x)); float dop=1.+.45*dot(vel,-normalize(w)); vec3 c=pal(clamp(k*1.05+(n-.5)*.18,0.,1.))*(1.25-.35*k)*dop; float A=clamp(den*1.15,0.,1.)*.93; dc+=c*A*(1.-al); al+=A*(1.-al); if(al>.97) break; } } }
        col=dc; if(!hit) col+=(1.-al)*bg(normalize(w)); }
    } else {
      // inside: the outside universe is a shrinking bright patch overhead, everything else streams down to the centre
      float y=d.y; float a=atan(d.x,d.z); float up=mix(.55,.93,uK); float g=acos(clamp(-y,-1.,1.));
      float lane=floor(a/6.28318*44.); float f=fract(a/6.28318*44.); float sp=h3(vec3(lane,1.,2.)); float z=log(tan(clamp(g*.5,.01,1.5)))*1.6; float dash=fract(z*.55+uT*(.5+sp*.9)*(1.+uK*2.)+sp*7.);
      float m=step(.2,f)*step(f,.8)*smoothstep(.55,.95,dash)*step(.12,sp); vec3 lc=pal(fract(sp*3.7)*.9+.08);
      vec3 base=mix(mix(vec3(.02,.0,.08),vec3(.85,.08,.55),smoothstep(.15,1.05,g)),mix(vec3(.3,.1,.85),vec3(.03,.5,.68),smoothstep(1.5,2.4,g)),smoothstep(.75,1.7,g)); base=floor(base*22.+.5)/22.; float rg=smoothstep(.92,1.,fract(z*.9+uT*.9)); base+=vec3(.0,.3,.42)*rg*.55*smoothstep(.15,1.,g);
      col=base+lc*m*.95*smoothstep(.16,.7,g); col*=smoothstep(.1,.35,g);
      float e=smoothstep(up-.012,up,y); vec3 sk=bg(normalize(vec3(d.x*2.5,(y-up)*3.+.4,d.z*2.5)))*1.5+.12; col=mix(col,sk,e); float ring=smoothstep(.05,.0,abs(y-up)); col+=vec3(1.,.8,.35)*ring*.9;
    }
    gl_FragColor=vec4(col*uFade,1.); }`,
})); sky.frustumCulled = false;
