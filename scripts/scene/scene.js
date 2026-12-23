// Offline scene for the README banner. The hero is a web-slinger in the classic
// red and blue suit: webbed mask with big white lenses, chest spider, red
// gloves and boots. The body is three.js' rigged "Xbot" mannequin; suit, ink
// lines, halftone, poses and city are all made here. capture.py stores the frames.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

const q = new URLSearchParams(location.search);
const night = q.get("theme") !== "light";
const W = +(q.get("w") || 1200), H = +(q.get("h") || 520);
const LOOP = 5.2, SWING = LOOP / 2, TRAVEL = 60;      // seconds, seconds, metres per loop
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const mix = THREE.MathUtils.lerp, smooth = THREE.MathUtils.smoothstep;

const LOOK = night
  ? { top: "#0b1026", low: "#5a1f3f", fog: "#2a1a3a", wall: ["#141a33", "#1a1f3d", "#10152b"], lit: "#ffb45e", ink: "#05060d", word: "#f3efe6", key: "#ffe9d6", rim: "#7fa8ff" }
  : { top: "#8fc0ea", low: "#ffd9b8", fog: "#f3cfb6", wall: ["#8d9cc0", "#a3aecb", "#7787b0"], lit: "#fff3d6", ink: "#161522", word: "#1d1c1a", key: "#fff6e6", rim: "#ffffff" };

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setSize(W, H, false);
renderer.setClearColor(0, 0);
const camera = new THREE.PerspectiveCamera(38, W / H, .1, 400);

// ------------------------------------------------------------------ suit
const suitUniforms = { uInk: { value: new THREE.Color(LOOK.ink) }, uKey: { value: V(-.45, .75, .5).normalize() }, uRim: { value: new THREE.Color(LOOK.rim) } };
const SKIN = `#include <common>
#include <skinning_pars_vertex>`;
const suit = new THREE.ShaderMaterial({
  uniforms: suitUniforms,
  vertexShader: `${SKIN}
varying vec3 vBind; varying vec3 vN; varying vec3 vView;
uniform mat4 uBindFix;
void main() {
  #include <beginnormal_vertex>
  #include <skinbase_vertex>
  #include <skinnormal_vertex>
  #include <begin_vertex>
  #include <skinning_vertex>
  vBind = position; vec4 w = modelMatrix * vec4(transformed, 1.);
  vN = normalize(mat3(modelMatrix) * objectNormal);
  vView = normalize(cameraPosition - w.xyz);
  gl_Position = projectionMatrix * viewMatrix * w;
}`,
  fragmentShader: `
uniform vec3 uInk, uKey, uRim; varying vec3 vBind, vN, vView;
float seg(vec2 p, vec2 a, vec2 b) { vec2 pa = p - a, ba = b - a; return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0., 1.)); }
float web(vec2 w) {                             // spokes and rings that sag toward the hub
  w.y += .55 * abs(fract(w.x) - .5);
  float d = min(abs(fract(w.x + .5) - .5), abs(fract(w.y + .5) - .5));
  return 1. - smoothstep(.018, .055, d);
}
void main() {
  vec3 p = vBind; float ax = abs(p.x), sx = p.x < 0. ? -1. : 1.;
  vec3 red = vec3(.84, .055, .035), blue = vec3(.035, .11, .46);
  bool arm = ax > .19 && p.y > 1.22;
  bool head = p.y > 1.50 && ax < .19;
  bool reds = false; float wv = 0.;
  if (head) {                                   // mask
    reds = true; wv = web(vec2(atan(p.x, p.z + .03) * 1.6, (p.y - 1.5) * 15.));
  } else if (arm) {
    if (ax > .55) { reds = true; wv = web(vec2(atan(p.z + .05, p.y - 1.438), ax * 16.)); }           // glove
    else if (ax < .32 && p.y > 1.40) { reds = true; wv = web(vec2(atan(p.x, p.z + .02) * 2., p.y * 14.)); }  // shoulder
  } else if (p.y > 1.085) {                     // red chest and back to the waist, blue flanks
    if (ax < .16 || p.y > 1.435) { reds = true; wv = web(vec2(atan(p.x, p.z + .02) * 2., p.y * 14.)); }
  } else {                                      // blue legs, red boots with a pointed top
    float notch = .05 * (1. - smoothstep(0., .05, abs(ax - .085)));
    if (p.y < .34 + notch) { reds = true; wv = web(vec2(atan(p.x - sx * .085, p.z), p.y * 16.)); }
  }
  vec3 base = reds ? red : blue;
  // Comic lighting: two tones, a halftone in between, a cool rim.
  vec3 N = normalize(vN); float l = dot(N, uKey) * .5 + .5;
  vec2 g = mat2(.8, -.6, .6, .8) * gl_FragCoord.xy / 5.5;
  float dotr = length(fract(g) - .5);
  float tone = smoothstep(.36, .62, l);
  float shade = step(dotr, tone * .78);
  vec3 dark = base * vec3(.48, .42, .60);
  vec3 col = mix(dark, base, shade);
  col += base * .30 * smoothstep(.84, .9, l);
  col = mix(col, uInk, wv * .72);
  float rim = smoothstep(.62, .74, 1. - max(dot(N, normalize(vView)), 0.)) * smoothstep(.0, .5, dot(N, normalize(vec3(.9, .35, -.5))));
  col = mix(col, uRim, rim * .75);
  // Chest spider.
  if (reds && !arm && !head && p.z > .06 && ax < .075 && p.y > 1.24 && p.y < 1.46) {
    vec2 c = vec2(ax, p.y - 1.345);
    float d = length(vec2(c.x / .0095, c.y / .022)) - 1.;
    d = min(d, seg(c, vec2(.006, .012), vec2(.024, .036)) - .003);
    d = min(d, seg(c, vec2(.024, .036), vec2(.040, .046)) - .003);
    d = min(d, seg(c, vec2(.007, .005), vec2(.030, .010)) - .003);
    d = min(d, seg(c, vec2(.030, .010), vec2(.052, .004)) - .003);
    d = min(d, seg(c, vec2(.007, -.005), vec2(.030, -.012)) - .003);
    d = min(d, seg(c, vec2(.030, -.012), vec2(.052, -.012)) - .003);
    d = min(d, seg(c, vec2(.006, -.012), vec2(.024, -.036)) - .003);
    d = min(d, seg(c, vec2(.024, -.036), vec2(.040, -.048)) - .003);
    if (d < 0.) col = uInk;
  }
  // The lenses: big white teardrops under thick black rims, tilted up and out.
  if (head && p.z > .0) {
    vec2 e = vec2(ax, p.y - 1.655) - vec2(.049, .010);
    float ca = cos(.52), sa = sin(.52);
    vec2 ql = vec2(e.x * ca + e.y * sa, -e.x * sa + e.y * ca);
    float wide = .027 * (1. - .34 * smoothstep(-.3, 1., ql.x / .046));
    float ed = length(vec2(ql.x / .046, ql.y / wide));
    if (ed < 1.2) col = uInk;
    if (ed < 1.) col = mix(vec3(.80, .84, .92), vec3(.99, .99, 1.), smoothstep(-.9, .25, ql.y / wide));
  }
  gl_FragColor = vec4(col, 1.);
  #include <colorspace_fragment>
}`,
});
// Classic male hero build: broad shoulders and chest, thick arms and neck,
// narrow hips, flatter glutes, heavier calves and jaw. Bind-space reshape.
const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
function reshape(geo) {
  if (geo.userData.reshaped) return;
  geo.userData.reshaped = true;
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const sx = x < 0 ? -1 : 1, ax = Math.abs(x);
    if (y > .86 && y < 1.57 && ax < .30) {                 // torso V-taper
      const chest = ss(1.18, 1.36, y) * (1 - .45 * ss(1.47, 1.57, y));
      const hips = ss(.84, .95, y) * (1 - ss(1.00, 1.14, y));
      const waist = ss(1.02, 1.10, y) * (1 - ss(1.16, 1.30, y));
      x *= 1 + .19 * chest * (1 - .4 * ss(.17, .30, ax)) - .13 * hips - .02 * waist;
      if (y > 1.16) z *= 1 + .10 * chest;
      if (z < 0) z *= 1 - .15 * hips;
    }
    if (ax > .19 && y > 1.28 && y < 1.60) {                // arms and hands
      const f = 1 + .21 * ss(.19, .28, ax) * (1 - ss(.64, .76, ax)) + .13 * ss(.64, .76, ax);
      y = 1.438 + (y - 1.438) * f; z = -.05 + (z + .05) * f;
    }
    if (y > 1.44 && y < 1.60 && ax < .10) {                // neck
      const f = ss(1.44, 1.50, y) * (1 - ss(1.57, 1.60, y));
      x *= 1 + .2 * f; z *= 1 + .16 * f;
    }
    if (y > 1.55) {                                        // head and jaw
      const f = ss(1.55, 1.62, y);
      x *= 1 + .065 * f; z *= 1 + .05 * f;
    }
    if (y < .86 && ax < .22) {                             // thighs, calves and boots
      const calf = ss(.10, .32, y) * (1 - ss(.42, .55, y));
      const f = 1 + .05 * ss(.55, .78, y) * (1 - ss(.80, .86, y)) + .14 * calf;
      x = sx * .082 + (x - sx * .082) * f;
      z = z * f;
    }
    pos.setXYZ(i, x, y, z);
  }
  pos.needsUpdate = true;
  geo.computeVertexNormals();
  geo.computeBoundingBox(); geo.computeBoundingSphere();
}
const inkHull = new THREE.ShaderMaterial({
  side: THREE.BackSide, uniforms: { uInk: suitUniforms.uInk, uPx: { value: 2.6 }, uRes: { value: new THREE.Vector2(W, H) } },
  vertexShader: `${SKIN}
uniform float uPx; uniform vec2 uRes;
void main() {
  #include <beginnormal_vertex>
  #include <skinbase_vertex>
  #include <skinnormal_vertex>
  #include <begin_vertex>
  #include <skinning_vertex>
  vec4 c = projectionMatrix * modelViewMatrix * vec4(transformed, 1.);
  vec3 n = normalize(normalMatrix * objectNormal);
  c.xy += normalize(n.xy + 1e-5) * uPx * 2. / uRes * c.w;
  gl_Position = c;
}`,
  fragmentShader: `uniform vec3 uInk; void main() { gl_FragColor = vec4(uInk, 1.); 
#include <colorspace_fragment>
}`,
});

// ------------------------------------------------------------------ hero
const heroScene = new THREE.Scene();
const rig = new THREE.Group();
heroScene.add(rig);
const gltf = await new GLTFLoader().loadAsync("https://cdn.jsdelivr.net/gh/mrdoob/three.js@r180/examples/models/gltf/Xbot.glb");
const model = gltf.scene;
rig.add(model);
const bone = {};
model.traverse((o) => { if (o.isBone) bone[o.name.replace(/^mixamorig:?/, "")] = o; });
model.updateMatrixWorld(true);
const skinned = [];
model.traverse((o) => { if (o.isSkinnedMesh) skinned.push(o); });
for (const m of skinned) reshape(m.geometry);
for (const m of skinned) {
  // Suit regions are written in metres, so store the bind pose in world units.
  m.frustumCulled = false;
  m.material = suit;
  const hull = new THREE.SkinnedMesh(m.geometry, inkHull);
  hull.bind(m.skeleton, m.bindMatrix); hull.frustumCulled = false;
  m.parent.add(hull);
}

const box = new THREE.Box3().setFromObject(model);
window.info = { box, bones: Object.keys(bone), geo: skinned.map((m) => { m.geometry.computeBoundingBox(); return [m.name, m.geometry.boundingBox, m.matrixWorld.elements]; }),
  pos: Object.fromEntries(["Hips", "Head", "HeadTop_End", "LeftArm", "LeftForeArm", "LeftHand", "LeftUpLeg", "LeftLeg", "LeftFoot"].map((n) => [n, bone[n]?.getWorldPosition(V(0, 0, 0)).toArray().map((v) => +v.toFixed(3))])) };

const rest = new Map(Object.values(bone).map((b) => [b, b.quaternion.clone()]));
const CHILD = { LeftArm: "LeftForeArm", LeftForeArm: "LeftHand", RightArm: "RightForeArm", RightForeArm: "RightHand", LeftUpLeg: "LeftLeg", LeftLeg: "LeftFoot", RightUpLeg: "RightLeg", RightLeg: "RightFoot", LeftFoot: "LeftToeBase", RightFoot: "RightToeBase", LeftHand: "LeftHandMiddle1", RightHand: "RightHandMiddle1", Spine: "Spine1", Spine1: "Spine2", Spine2: "Neck", Neck: "Head" };
const ORDER = ["Spine", "Spine1", "Spine2", "Neck", "LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand", "LeftUpLeg", "LeftLeg", "LeftFoot", "RightUpLeg", "RightLeg", "RightFoot"];
const pq = new THREE.Quaternion(), dq = new THREE.Quaternion();
/** Point a bone at a direction given in the figure's own frame (x left, y up, z ahead). */
function aim(name, dir) {
  const b = bone[name], c = bone[CHILD[name]];
  b.updateWorldMatrix(true, false); c.updateWorldMatrix(false, false);
  rig.getWorldQuaternion(dq);
  const want = V(...dir).normalize().applyQuaternion(dq);
  const have = c.getWorldPosition(V(0, 0, 0)).sub(b.getWorldPosition(V(0, 0, 0))).normalize();
  const turn = new THREE.Quaternion().setFromUnitVectors(have, want);
  b.parent.getWorldQuaternion(pq);
  const world = b.getWorldQuaternion(new THREE.Quaternion()).premultiply(turn);
  b.quaternion.copy(pq.invert().multiply(world));
  b.updateWorldMatrix(false, true);
}
const FINGERS = { open: .12, fist: 1.35, thwip: null };
function hand(side, kind) {
  for (const f of ["Index", "Middle", "Ring", "Pinky"]) for (const k of [1, 2, 3]) {
    const b = bone[`${side}Hand${f}${k}`]; if (!b) continue;
    const curl = kind === "thwip" ? (f === "Middle" || f === "Ring" ? 1.3 : .05) : FINGERS[kind];
    b.quaternion.copy(rest.get(b)).multiply(new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), curl));
  }
}

// Poses: directions per bone, for the left-hand swing. Mirrored for the right.
const POSES = {
  swing: { Spine: [0, 1, .10], Spine1: [0, 1, .06], Spine2: [0, 1, 0], Neck: [0, 1, .38],
    LeftArm: [.34, 1, .18], LeftForeArm: [-.02, 1, .08], LeftHand: [0, 1, .05],
    RightArm: [-.85, -.45, -.50], RightForeArm: [-.60, -.25, .55], RightHand: [-.45, -.10, .8],
    LeftUpLeg: [.34, -.42, .86], LeftLeg: [.10, -.72, -.72], LeftFoot: [.08, -.88, .1],
    RightUpLeg: [-.30, -.95, -.20], RightLeg: [-.08, -.66, -.80], RightFoot: [-.05, -.70, -.75] },
  kick: { Spine: [0, 1, -.12], Spine1: [0, 1, -.05], Spine2: [0, 1, .05], Neck: [0, 1, .4],
    LeftArm: [.18, 1, .40], LeftForeArm: [-.05, 1, .2], LeftHand: [0, 1, .1],
    RightArm: [-.9, -.1, -.5], RightForeArm: [-.75, .25, .25], RightHand: [-.6, .3, .5],
    LeftUpLeg: [.25, -.35, 1], LeftLeg: [.12, -.55, .75], LeftFoot: [.1, -.35, 1],
    RightUpLeg: [-.35, -.25, 1], RightLeg: [-.12, -1, -.35], RightFoot: [-.1, -.8, .5] },
  leap: { Spine: [0, 1, .02], Spine1: [0, 1, -.08], Spine2: [0, 1, -.12], Neck: [0, 1, .55],
    LeftArm: [.95, .35, -.45], LeftForeArm: [.9, .55, .1], LeftHand: [.8, .6, .2],
    RightArm: [-.35, .75, .75], RightForeArm: [-.12, .55, 1], RightHand: [-.05, .4, 1],
    LeftUpLeg: [.50, -.75, .55], LeftLeg: [.30, -.65, -.95], LeftFoot: [.2, -.6, -.7],
    RightUpLeg: [-.30, -.95, -.35], RightLeg: [-.15, -.8, -.75], RightFoot: [-.1, -.7, -.8] },
  hang: { Spine: [0, 1, .04], Spine1: [0, 1, .08], Spine2: [0, 1, .06], Neck: [0, 1, .4],
    LeftArm: [.55, .82, .18], LeftForeArm: [.38, .88, .30], LeftHand: [.25, .88, .42],
    RightArm: [-.55, .82, .18], RightForeArm: [-.38, .88, .30], RightHand: [-.25, .88, .42],
    LeftUpLeg: [.12, -1, .08], LeftLeg: [.08, -1, .0], LeftFoot: [.04, -.9, .3],
    RightUpLeg: [-.72, -.62, .12], RightLeg: [-.12, -.95, -.30], RightFoot: [-.08, -.82, -.55] },
};
const mirror = (p) => Object.fromEntries(Object.entries(p).map(([n, [x, y, z]]) =>
  [n.startsWith("Left") ? n.replace("Left", "Right") : n.replace("Right", "Left"), [-x, y, z]]));
function pose(a, b, k) {
  for (const [bn, r] of rest) bn.quaternion.copy(r);
  rig.updateMatrixWorld(true);
  for (const n of ORDER) {
    const u = V(...a[n]).normalize(), v = V(...b[n]).normalize();
    aim(n, u.lerp(v, k).normalize().toArray());
  }
}

// ------------------------------------------------------------------ city
const city = new THREE.Scene();
city.fog = new THREE.Fog(LOOK.fog, 34, 165);
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
function facade(wall, w, h) {
  const c = document.createElement("canvas"); c.width = w * 16; c.height = h * 16;
  const g = c.getContext("2d"); g.fillStyle = wall; g.fillRect(0, 0, c.width, c.height);
  for (let y = 1; y < h - 1; y++) for (let x = 0; x < w; x++) {
    const on = rnd() < (night ? .20 : .14);
    g.globalAlpha = on ? .30 + rnd() * .55 : 1;
    g.fillStyle = on ? LOOK.lit : night ? "#0a0e20" : "#5f6e98";
    g.fillRect(x * 16 + 4, y * 16 + 3, 8, 10);
  }
  g.globalAlpha = 1;
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
const roof = new THREE.MeshBasicMaterial({ color: LOOK.wall[2] });
const plan = [];
for (const side of [-1, 1]) for (const [lane, dist] of [[0, 15], [1, 33], [2, 56]])
  for (let z = 0; z < TRAVEL; z += TRAVEL / 5) plan.push([side, lane, dist, z]);
for (const [side, lane, dist, z] of plan) {
  const w = 9 + rnd() * 3, d = TRAVEL / 5 - 1.2 - rnd() * 2, h = 26 + rnd() * 26 + lane * 15;
  const mk = (len) => new THREE.MeshBasicMaterial({ map: facade(LOOK.wall[Math.floor(rnd() * 3)], Math.round(len / 1.5), Math.round(h / 1.9)) });
  const sx = mk(d), sz = mk(w), mats = [sx, sx, roof, roof, sz, sz], geo = new THREE.BoxGeometry(w, h, d);
  const jx = rnd() * 3, tank = rnd() < .4;
  for (let k = -3; k <= 3; k++) {                    // repeat every TRAVEL metres so the loop is seamless
    const b = new THREE.Mesh(geo, mats);
    b.position.set(side * (dist + jx), h / 2 - 30, z + k * TRAVEL); city.add(b);
    if (tank) { const t = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 1.4, 3, 12), roof); t.position.set(b.position.x, h - 28, b.position.z); city.add(t); }
  }
}

// ------------------------------------------------------------------ motion
const HOLD = .72;                                     // share of a swing spent on the line
function bodyAt(t) {
  const u = (t % SWING) / SWING;
  const ph = u < HOLD ? u / HOLD * .62 : .62 + (u - HOLD) / (1 - HOLD) * .38;   // low at .31, apex near .81
  const y = -2.6 * Math.cos((ph - .31) * Math.PI * 2);
  const side = Math.floor(t / SWING) % 2 ? -1 : 1;
  return { u, side, p: V(1.5 * Math.sin(t / LOOP * Math.PI * 2), y, t / LOOP * TRAVEL) };
}
const lineMat = new THREE.MeshBasicMaterial({ color: "#ffffff" });
const lineInk = new THREE.MeshBasicMaterial({ color: LOOK.ink, side: THREE.BackSide });
const lineGeo = new THREE.CylinderGeometry(1, 1, 1, 8, 1); lineGeo.translate(0, .5, 0);
const lineA = new THREE.Mesh(lineGeo, lineMat), lineB = new THREE.Mesh(lineGeo, lineInk);
heroScene.add(lineA, lineB);
function stretch(from, to, r) {
  const d = to.clone().sub(from), n = d.length();
  for (const [m, k] of [[lineA, 1], [lineB, 2]]) {
    m.position.copy(from); m.scale.set(r * k, n, r * k); m.quaternion.setFromUnitVectors(V(0, 1, 0), d.divideScalar(n)); d.multiplyScalar(n);
  }
}
const out = document.getElementById("out"); out.width = W; out.height = H;
const ctx = out.getContext("2d");
await document.fonts.load("200px Display", "Inbesat");

function place(t) {
  const { u, side, p } = bodyAt(t);
  const i = Math.floor(t / SWING);
  const mid = bodyAt((i + HOLD * .5) * SWING).p;
  const anchor = V(mid.x + side * 7, mid.y + 24, mid.z + 3);
  const nx = side > 0 ? POSES : Object.fromEntries(Object.entries(POSES).map(([k, v]) => [k, mirror(v)]));
  const next = side > 0 ? Object.fromEntries(Object.entries(POSES).map(([k, v]) => [k, mirror(v)])) : POSES;
  // Up leans to the anchor on the line, and towards travel in the air.
  const hang = anchor.clone().sub(p).normalize();
  const free = smooth(u, HOLD - .06, HOLD + .06) * (1 - smooth(u, .94, 1));
  const up = hang.lerp(V(0, .8, .55).normalize(), free).normalize();
  const fwd = V(0, 0, 1).addScaledVector(up, -up.z).normalize();
  const left = up.clone().cross(fwd);
  rig.position.copy(p);
  rig.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(left, up, fwd));
  model.position.set(0, -1.0, 0);
  if (u < .30) pose(nx.swing, nx.kick, smooth(u, .10, .30));
  else if (u < .60) pose(nx.kick, nx.kick, 0);
  else if (u < .80) pose(nx.kick, nx.leap, smooth(u, .60, .80));
  else pose(nx.leap, next.swing, smooth(u, .84, 1));
  const grip = side > 0 ? "Left" : "Right", other = side > 0 ? "Right" : "Left";
  hand(grip, u < HOLD ? "fist" : "open"); hand(other, u > .72 ? "thwip" : "open");
  rig.updateMatrixWorld(true);
  const from = bone[`${grip}Hand`].getWorldPosition(V(0, 0, 0));
  const on = u < HOLD;
  lineA.visible = lineB.visible = true;
  if (on) stretch(from, anchor, .012);
  else {                                              // the next line is already on its way
    const nMid = bodyAt((i + 1 + HOLD * .5) * SWING).p;
    const nA = V((i % 2 ? 1 : -1) * 7 + nMid.x, nMid.y + 24, nMid.z + 3);
    const h2 = bone[`${other}Hand`].getWorldPosition(V(0, 0, 0));
    const k = smooth(u, .80, .97);
    if (k <= .01) lineA.visible = lineB.visible = false; else stretch(h2, h2.clone().lerp(nA, k), .012);
  }
  return p;
}
function sky() {
  const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, LOOK.top); g.addColorStop(1, LOOK.low);
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = night ? "#f7ead0" : "#fffdf2"; ctx.beginPath(); ctx.arc(W * .5, H * .30, H * .17, 0, 7); ctx.fill();
}
window.draw = (t) => {
  t = ((t % LOOP) + LOOP) % LOOP;
  const p = place(t), a = t / LOOP * Math.PI * 2;
  const th = .20 + .26 * Math.sin(a), r = 3.95 + .35 * Math.cos(a);
  camera.position.set(p.x * .5 + Math.sin(th) * r, p.y * .80 - .75, p.z + Math.cos(th) * r);
  camera.up.set(.05 * Math.sin(a), 1, 0);
  const aimAt = V(p.x * .8, p.y * .88 + .12, p.z);
  camera.lookAt(aimAt);
  camera.setViewOffset(W, H, -W * .235, 0, W, H);      // he sits right of centre, the name left
  ctx.clearRect(0, 0, W, H); sky();
  renderer.render(city, camera); ctx.drawImage(renderer.domElement, 0, 0);
  ctx.font = `${H * .354}px Display`; ctx.textBaseline = "alphabetic"; ctx.fillStyle = LOOK.word;
  ctx.fillText("Inbesat", W * .045, H - W * .045);   // low left, same gap both ways
  renderer.render(heroScene, camera); ctx.drawImage(renderer.domElement, 0, 0);
};
/** Transparent still of one pose for the SVGs. */
window.sprite = (name, w, h, yaw = .5, dist = 5, roll = 0, y = 0, right = false, hands = ["fist", "open"]) => {
  renderer.setSize(w, h, false); inkHull.uniforms.uRes.value.set(w, h);
  camera.clearViewOffset(); camera.aspect = w / h; camera.fov = 26; camera.updateProjectionMatrix();
  rig.position.set(0, 0, 0); rig.quaternion.identity(); model.position.set(0, -1, 0);
  pose(right ? mirror(POSES[name]) : POSES[name], POSES[name], 0);
  hand("Left", hands[0]); hand("Right", hands[1]); rig.updateMatrixWorld(true);
  lineA.visible = lineB.visible = false;
  camera.up.set(Math.sin(roll), Math.cos(roll), 0); camera.position.set(Math.sin(yaw) * dist, y, Math.cos(yaw) * dist); camera.lookAt(0, y, 0);
  renderer.render(heroScene, camera);
  out.width = w; out.height = h; ctx.clearRect(0, 0, w, h); ctx.drawImage(renderer.domElement, 0, 0);
  const at = (n) => { const g = bone[n].getWorldPosition(V(0, 0, 0)).project(camera); return [(g.x + 1) / 2, (1 - g.y) / 2]; };
  return { hand: at("LeftHand"), right: at("RightHand"), foot: at("LeftFoot"), knee: at("RightLeg") };
};
window.LOOP = LOOP;
/** Send every frame to capture.py. */
window.record = async (fps, name) => {
  const n = Math.round(LOOP * fps);
  for (let i = 0; i < n; i++) {
    draw(i / fps);
    const blob = await new Promise((r) => out.toBlob(r, "image/png"));
    await fetch(`/frame/${name}-${String(i).padStart(3, "0")}.png`, { method: "POST", body: blob });
  }
  return n;
};
window.still = async (name) => {
  const blob = await new Promise((r) => out.toBlob(r, "image/png"));
  return (await fetch(`/frame/${name}.png`, { method: "POST", body: blob })).status;
};
draw(+(q.get("t") || .9));
window.ready = true;
