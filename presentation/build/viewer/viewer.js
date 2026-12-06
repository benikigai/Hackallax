// Exploded / rotating CAD viewer for the Curtis air turbine.
// Geometry comes from cad_parts.{json,bin} (export_cad.py), inlined by build.mjs.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

const PARTS = window.__CAD_PARTS__;
const BIN = Uint8Array.from(atob(window.__CAD_BIN__), c => c.charCodeAt(0)).buffer;

// ---------- part roles (CAD units mm, turbine axis = CAD +Z) ----------
const GEAR_AXIS = [128, 0];     // output gear / dyno axis in CAD x, y
const GEAR_RATIO = 240 / 16;    // 15:1
const role = (p) => {
  const n = p.name, z0 = p.bbox[0][2];
  const r = (o) => Object.assign({ off: 0, spin: 0, mat: 'steel', section: true }, o);
  if (/^L1 /.test(n)) return r({ off: -115, mat: 'housing', label: 'Inlet + C-D nozzle ring' });
  if (/^L3\+L4/.test(n)) return r({ off: 12, mat: 'housing', label: 'Redirect stator' });
  if (/^L5\+L6/.test(n)) return r({ off: 100, mat: 'housing', label: 'Outlet + de-swirl vanes' });
  if (/^Case bolt/.test(n)) return r({ off: 205 });   // heads in the rear pockets
  if (/^Case nut/.test(n)) return r({ off: -150 });   // nuts on the inlet side
  if (/^Bearing inlet/.test(n)) return r({ off: -75 });
  if (/^Bearing outlet/.test(n)) return r({ off: 74 });
  if (/^Thrust shim/.test(n)) return r({ off: 64, spin: 1 });
  if (/^Rotor 1 shaft flange/.test(n)) return r({ off: -52, spin: 1, mat: 'alu' });
  if (/^Rotor 2 shaft flange/.test(n)) return r({ off: 28, spin: 1, mat: 'alu' });
  if (/^Flange screw/.test(n)) return r({ off: z0 < 75 ? -62 : 18, spin: 1 });
  if (/^Rotor 1 CF/.test(n)) return r({ off: -30, spin: 1, mat: 'cf', label: 'Carbon-fibre hoop wrap' });
  if (/^Rotor 2 CF/.test(n)) return r({ off: 58, spin: 1, mat: 'cf' });
  if (/^Rotor 1$/.test(n)) return r({ off: -14, spin: 1, mat: 'rotor', label: 'Rotor 1', labelAsBuilt: 'Rotor (single row)', below: true });
  if (/^Rotor 2/.test(n)) return r({ off: 42, spin: 1, mat: 'rotor', label: 'Rotor 2', below: true });
  if (/^Rotor spacer/.test(n)) return r({ off: 6, spin: 1 });
  if (/^Shaft$/.test(n)) return r({ off: 0, spin: 1 });
  if (/^Motor adapter bracket/.test(n)) return r({ off: 150, mat: 'accent', section: false });
  if (/^Pinion/.test(n)) return r({ off: 165, spin: 1, mat: 'gear', section: false });
  if (/^Output gear/.test(n)) return r({ off: 165, spin: -1 / GEAR_RATIO, axis: GEAR_AXIS, mat: 'gear', section: false, label: '16T : 240T herringbone, 15:1' });
  if (/^Motor plate/.test(n)) return r({ off: 190, mat: 'alu', section: false });
  // Imported dyno motor + mount (unnamed solids in the STEP)
  if (n === 'solid_0') return r({ dyno: true, off: 215, spin: -1 / GEAR_RATIO, axis: GEAR_AXIS, section: false });
  if (n === 'solid_10') return r({ dyno: true, off: 240, spin: -1 / GEAR_RATIO, axis: GEAR_AXIS, section: false });
  if (n === 'solid_17') return r({ dyno: true, off: 240, mat: 'dyno', section: false, label: 'Dyno motor', below: true });
  if (/^solid_/.test(n)) return r({ dyno: true, off: 240, mat: /^solid_(9|15|16)$/.test(n) ? 'dyno' : 'steel', section: false });
  return r({});
};

// As built (Sun Dec 6): the middle housing (L3+L4: rotor-1 casing + redirect stator), the second rotor
// and the rotor spacer were left out after a fit problem. The outlet housing bolts straight to the
// inlet housing, so everything downstream of the cut moves 26 mm towards the inlet, and the single
// rotor runs in what was the rotor-2 casing.
const AS_BUILT_CUT = 26;   // mm: L3+L4 stack height between its two mating faces (z 59 -> 85)
const removedAsBuilt = (p) => /^L3\+L4|^Rotor 2|^Rotor spacer/.test(p.name) || (/^Flange screw/.test(p.name) && p.bbox[0][2] > 75);
const shiftAsBuilt = (p) => (p.bbox[0][2] >= 83 && !/^Shaft$|^Case (bolt|nut)/.test(p.name)) ? -AS_BUILT_CUT : 0;

// ---------- renderer / scene ----------
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.95;
renderer.localClippingEnabled = true;
document.getElementById('stage').appendChild(renderer.domElement);

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.35;
const key = new THREE.DirectionalLight(0xffffff, 2.2); key.position.set(300, 500, 400); scene.add(key);
const rim = new THREE.DirectionalLight(0x7fb4ff, 1.2); rim.position.set(-500, 200, -400); scene.add(rim);
scene.add(new THREE.HemisphereLight(0xbcd2ff, 0x1a1f2b, 0.5));
const head = new THREE.DirectionalLight(0xffffff, 0.9);

const camera = new THREE.PerspectiveCamera(30, 1, 1, 20000);
camera.position.set(-260, 300, 900);   // side three-quarter view, inlet towards the viewer's left
camera.add(head); head.position.set(0, 0, 1); scene.add(camera);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true; controls.dampingFactor = 0.08; controls.enablePan = false;

// ---------- materials ----------
function twillTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const g = c.getContext('2d'), s = 32;
  for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) {
    const warp = ((i + j) >> 1) % 2 === 0;          // 2x2 twill
    const grd = warp ? g.createLinearGradient(i * s, 0, i * s + s, 0) : g.createLinearGradient(0, j * s, 0, j * s + s);
    grd.addColorStop(0, '#0c0d10'); grd.addColorStop(0.5, warp ? '#3a3e47' : '#2a2d34'); grd.addColorStop(1, '#0c0d10');
    g.fillStyle = grd; g.fillRect(i * s, j * s, s, s);
  }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8; return t;
}
const clipPlane = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0);
const M = {
  housing: new THREE.MeshPhysicalMaterial({ color: 0xc9d0da, roughness: 0.7, metalness: 0, clearcoat: 0.1, side: THREE.DoubleSide }),
  rotor: new THREE.MeshPhysicalMaterial({ color: 0xff6a00, roughness: 0.5, metalness: 0, clearcoat: 0.15, side: THREE.DoubleSide }),
  cf: new THREE.MeshPhysicalMaterial({ color: 0xffffff, map: twillTexture(), roughness: 0.32, metalness: 0.2, clearcoat: 1, clearcoatRoughness: 0.08, side: THREE.DoubleSide }),
  steel: new THREE.MeshStandardMaterial({ color: 0xc4cad3, roughness: 0.28, metalness: 1, side: THREE.DoubleSide }),
  alu: new THREE.MeshStandardMaterial({ color: 0xa9b3bf, roughness: 0.42, metalness: 0.9, side: THREE.DoubleSide }),
  gear: new THREE.MeshPhysicalMaterial({ color: 0xf2a900, roughness: 0.55, metalness: 0.05, clearcoat: 0.2, envMapIntensity: 0.6, side: THREE.DoubleSide }),
  accent: new THREE.MeshPhysicalMaterial({ color: 0x3aa0ff, roughness: 0.5, metalness: 0, side: THREE.DoubleSide }),
  dyno: new THREE.MeshStandardMaterial({ color: 0x363b45, roughness: 0.35, metalness: 0.75, side: THREE.DoubleSide }),
};
// One material per (kind, clipped?) pair; housings also fade for the X-ray view.
const mats = new Map();
function matFor(kind, clipped) {
  const k = kind + (clipped ? ':clip' : '');
  if (!mats.has(k)) mats.set(k, { m: clipped ? M[kind].clone() : M[kind], housing: kind === 'housing', clipped });
  return mats.get(k).m;
}

// ---------- build meshes ----------
// CAD (x, y, z) -> world (z, x, y): turbine axis horizontal, dyno offset upward.
const root = new THREE.Group();
root.matrixAutoUpdate = false;
const offset = new THREE.Group(); offset.add(root);
const centre = new THREE.Group(); centre.add(offset); scene.add(centre);
root.matrix.set(0, 0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1);

const items = [];
for (const p of PARTS) {
  const R = role(p);
  const pos = new Float32Array(BIN, p.pos, p.nv * 3);
  const idx = p.i32 ? new Uint32Array(BIN, p.idx, p.ni) : new Uint16Array(BIN, p.idx, p.ni);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setIndex(new THREE.BufferAttribute(idx, 1));
  geo.computeVertexNormals();
  if (R.mat === 'cf') {               // cylindrical UVs for the weave
    const uv = new Float32Array(p.nv * 2);
    for (let i = 0; i < p.nv; i++) {
      uv[2 * i] = (Math.atan2(pos[3 * i + 1], pos[3 * i]) / (2 * Math.PI) + 0.5) * 24;
      uv[2 * i + 1] = pos[3 * i + 2] / 9;
    }
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  }
  const ax = R.axis || [0, 0];
  const mesh = new THREE.Mesh(geo, matFor(R.mat, R.section));
  mesh.position.set(-ax[0], -ax[1], 0);
  const pivot = new THREE.Group(); pivot.position.set(ax[0], ax[1], 0); pivot.add(mesh);
  root.add(pivot);
  const c = p.bbox[0].map((v, i) => (v + p.bbox[1][i]) / 2);
  items.push({ p, R, pivot, mesh, c, gone: removedAsBuilt(p), shift: shiftAsBuilt(p) });
}

// ---------- labels ----------
const labelLayer = document.getElementById('labels');
for (const it of items) if (it.R.label) {
  const el = document.createElement('div'); el.className = 'label';
  el.innerHTML = `<span class="dot"></span>${it.R.label}`;
  labelLayer.appendChild(el); it.label = el;
}

// ---------- UI ----------
const ui = { asbuilt: false, dyno: false, auto: true, explode: 0, manual: null, section: false, xray: false, idleUntil: 0 };
const $ = (id) => document.getElementById(id);
$('play').onclick = () => { ui.auto = !ui.auto; $('play').textContent = ui.auto ? '❚❚' : '▶'; };
$('explode').oninput = (e) => { ui.manual = +e.target.value; };
$('explode').ondblclick = () => { ui.manual = null; };
const autoSection = (t) => { const s = t % LOOP; return s > 17 && s < 21.5; };
$('section').onclick = () => { ui.sectionTouched = true; ui.section = !ui.section; $('section').classList.toggle('on', ui.section); };
$('dyno').onclick = () => { ui.dyno = !ui.dyno; $('dyno').classList.toggle('on', ui.dyno); };
$('asbuilt').onclick = () => { ui.asbuilt = !ui.asbuilt; $('asbuilt').classList.toggle('on', ui.asbuilt); };
$('xray').onclick = () => { ui.xray = !ui.xray; $('xray').classList.toggle('on', ui.xray); };
controls.addEventListener('start', () => { ui.idleUntil = performance.now() + 8000; });
// Forward slide-navigation keys to the reveal.js deck that hosts this iframe.
addEventListener('keydown', (e) => {
  const next = ['ArrowRight', 'ArrowDown', 'PageDown', ' '].includes(e.key);
  const prev = ['ArrowLeft', 'ArrowUp', 'PageUp'].includes(e.key);
  if ((next || prev) && window.parent !== window) {
    window.parent.postMessage(JSON.stringify({ method: next ? 'next' : 'prev' }), '*');
    e.preventDefault();
  }
});

// ---------- animation ----------
const ease = (t) => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const LOOP = 22;   // s: hold, explode, hold exploded, collapse, section cut, hold
function autoExplode(t) {
  const s = t % LOOP;
  if (s < 3) return 0;
  if (s < 6.5) return ease((s - 3) / 3.5);
  if (s < 13) return 1;
  if (s < 16.5) return 1 - ease((s - 13) / 3.5);
  return 0;
}

function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
}
addEventListener('resize', resize); resize();

const clock = new THREE.Clock();
const q = new URLSearchParams(location.search);
let t = +(q.get('t') ?? 0), spin = 0, yaw = THREE.MathUtils.degToRad(+(q.get('yaw') ?? 20)), camDist = 700;
if (q.has('t')) ui.explode = autoExplode(t);
for (const k of ['section', 'xray', 'dyno', 'asbuilt']) if (q.has(k)) { ui[k] = true; ui.sectionTouched ||= k === 'section'; $(k).classList.add('on'); }
const box = new THREE.Box3(), v = new THREE.Vector3(), sphere = new THREE.Sphere();
function frame() {
  const dt = Math.min(clock.getDelta(), 0.05);
  if (ui.auto) t += dt;
  const target = ui.manual ?? (ui.auto ? autoExplode(t) : ui.explode);
  ui.explode += (target - ui.explode) * Math.min(1, dt * 8);
  $('explode').value = ui.explode;
  spin += dt * 2 * Math.PI * 0.55 * (ui.auto ? 1 : 0.4);
  const idle = performance.now() > ui.idleUntil;
  if (ui.auto && idle) yaw += dt * (2 * Math.PI / 28);
  centre.rotation.y = yaw;

  for (const it of items) {
    it.pivot.visible = (!it.R.dyno || ui.dyno) && !(ui.asbuilt && it.gone);
    if (it.label) it.label.hidden = !it.pivot.visible;
    if (it.label && it.R.labelAsBuilt) it.label.lastChild.textContent = ui.asbuilt ? it.R.labelAsBuilt : it.R.label;
    it.pivot.position.z = it.R.off * ui.explode + (ui.asbuilt ? it.shift : 0);
    it.pivot.rotation.z = spin * it.R.spin;
  }
  const cut = ui.sectionTouched || !ui.auto ? ui.section : autoSection(t);
  $('section').classList.toggle('on', cut);
  for (const { m, housing, clipped } of mats.values()) {
    m.transparent = housing && ui.xray; m.opacity = m.transparent ? 0.16 : 1; m.depthWrite = !m.transparent;
    if (clipped) m.clippingPlanes = cut ? [clipPlane] : [];
  }

  // Frame the (exploded) model from the CAD boxes: CAD (x, y, z) -> world (z, x, y).
  box.makeEmpty();
  for (const it of items) {
    if (!it.pivot.visible) continue;
    const [a, b] = it.p.bbox, o = it.R.off * ui.explode + (ui.asbuilt ? it.shift : 0);
    box.expandByPoint(v.set(a[2] + o, a[0], a[1])); box.expandByPoint(v.set(b[2] + o, b[0], b[1]));
  }
  box.getBoundingSphere(sphere);
  offset.position.copy(sphere.center).negate();
  centre.updateMatrixWorld(true);

  // Section: plane through the turbine axis, removing the half that faces the camera.
  const axis = v.set(0, 0, 1).transformDirection(root.matrixWorld).clone();
  const p0 = v.set(0, 0, 0).applyMatrix4(root.matrixWorld).clone();
  const n = camera.position.clone().sub(p0); n.addScaledVector(axis, -n.dot(axis)).normalize().negate();
  clipPlane.setFromNormalAndCoplanarPoint(n, p0);

  if (idle) {
    const want = sphere.radius / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2)) * (camera.aspect < 1.4 ? 1.1 : 0.92);
    camDist += (want - camDist) * Math.min(1, dt * 2.5);
    const dir = v.copy(camera.position).sub(controls.target).normalize();
    camera.position.copy(controls.target).addScaledVector(dir, camDist);
  }
  controls.update();

  // labels: fade in with the explosion
  const show = Math.max(0, (ui.explode - 0.55) / 0.45);
  const w = innerWidth, h = innerHeight;
  for (const it of items) if (it.label) {
    const [a, b] = it.p.bbox;
    v.set(it.R.below ? a[0] - 4 : b[0] + 4, it.c[1], it.c[2] + it.R.off * ui.explode + (ui.asbuilt ? it.shift : 0));   // CAD x is world up
    v.applyMatrix4(root.matrixWorld).project(camera);
    it.label.style.left = `${(v.x * 0.5 + 0.5) * w}px`;
    it.label.style.top = `${(-v.y * 0.5 + 0.5) * h}px`;
    it.label.classList.toggle('below', !!it.R.below);
    it.label.style.opacity = v.z < 1 ? show : 0;
  }
  renderer.render(scene, camera);
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
