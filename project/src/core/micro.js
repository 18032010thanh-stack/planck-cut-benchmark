// The small scales: plant cells → cellulose → molecules → atom → nucleus → quarks → quantum foam.
// Each builder returns { scene, update, look } and is lit by the same rig as the tabletop.
import * as THREE from 'three';
import { clamp, lerp, rnd } from './lib.js';
import { lightRig } from './engine.js';

const rnd1 = (i) => { const x = Math.sin(i * 91.7 + 47.3) * 43758.5453; return x - Math.floor(x); };
const canvas = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); return c; };
function bg(scene, top, bottom) {
  const c = canvas(8, 512, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, top); gr.addColorStop(1, bottom); g.fillStyle = gr; g.fillRect(0, 0, w, h); });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
  scene.background = t; return t;
}
function wireCube(size, color, opacity = 0.55) {
  const g = new THREE.Group();
  const geo = new THREE.EdgesGeometry(new THREE.BoxGeometry(size, size, size));
  const line = new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color, transparent: true, opacity, depthWrite: false }));
  g.add(line);
  return g;
}
function dust(count, spread, color, size = 0.006) {
  const geo = new THREE.BufferGeometry(), pos = new Float32Array(count * 3);
  for (let i = 0; i < count * 3; i++) pos[i] = (rnd1(i * 1.7) - 0.5) * spread;
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  return new THREE.Points(geo, new THREE.PointsMaterial({ color, size, transparent: true, opacity: 0.55, depthWrite: false, blending: THREE.AdditiveBlending }));
}

// ── 1 · plant cells ─────────────────────────────────────────────────
export function cellWorld(E) {
  const scene = new THREE.Scene(); scene.environment = E.envMap; scene.environmentIntensity = 0.55;
  bg(scene, '#0d3a3c', '#071a1e');
  lightRig(scene, { key: '#ffe6c8', keyI: 3.4, keyPos: [1.6, 2.4, 2.4], rimCol: '#7fe3ff', rimI: 2.6, sky: '#8bd6e6', ground: '#12343a', hemiI: 0.7, shadowBox: 2, target: [0, 0, 0] });
  const wallMat = new THREE.MeshPhysicalMaterial({ color: '#f3e2c0', roughness: 0.3, metalness: 0, clearcoat: 0.7, clearcoatRoughness: 0.25, envMap: E.envMap, envMapIntensity: 1.0, transparent: true, opacity: 0.5, side: THREE.DoubleSide });
  const vacMat = new THREE.MeshPhysicalMaterial({ color: '#d8382c', roughness: 0.18, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.1, envMap: E.envMap, envMapIntensity: 1.2, transparent: true, opacity: 0.72 });
  const nucMat = new THREE.MeshStandardMaterial({ color: '#f6c98a', roughness: 0.45, emissive: '#3a1d08', emissiveIntensity: 0.5 });
  const bubbleMat = new THREE.MeshPhysicalMaterial({ color: '#ffe0d0', roughness: 0.06, metalness: 0, transparent: true, opacity: 0.34, depthWrite: false, envMap: E.envMap, envMapIntensity: 1.4, clearcoat: 1 });
  const grid = new THREE.Group(); scene.add(grid);
  const R = 0.165, cols = 6, rows = 8;
  const cells = [];
  for (let iy = 0; iy < rows; iy++) for (let ix = 0; ix < cols; ix++) {
    const x = (ix - (cols - 1) / 2) * R * 1.78 + (iy % 2 ? R * 0.89 : 0);
    const y = (iy - (rows - 1) / 2) * R * 1.56;
    const cg = new THREE.Group(); cg.position.set(x, y, 0);
    const prism = new THREE.Mesh(new THREE.CylinderGeometry(R, R, 0.16, 6, 1, true), wallMat);
    prism.rotation.x = Math.PI / 2; prism.rotation.z = Math.PI / 6; cg.add(prism);
    const back = new THREE.Mesh(new THREE.CylinderGeometry(R * 0.98, R * 0.98, 0.006, 6, 1), wallMat);
    back.rotation.x = Math.PI / 2; back.position.z = -0.08; cg.add(back);
    const vac = new THREE.Mesh(new THREE.SphereGeometry(R * 0.72, 20, 14), vacMat);
    vac.scale.z = 0.55; vac.position.z = -0.02; cg.add(vac);
    const nuc = new THREE.Mesh(new THREE.SphereGeometry(R * 0.16, 14, 10), nucMat);
    nuc.position.set(R * 0.2, R * 0.15, R * 0.2); cg.add(nuc);
    // glycerol bubbles
    for (let k = 0; k < 3; k++) {
      const b = new THREE.Mesh(new THREE.SphereGeometry(R * (0.05 + rnd1(ix * 7 + iy * 3 + k) * 0.05), 10, 8), bubbleMat);
      b.position.set((rnd1(ix * 11 + k) - 0.5) * R, (rnd1(iy * 13 + k) - 0.5) * R, 0.01 * k);
      cg.add(b);
    }
    grid.add(cg); cells.push({ cg, vac, nuc, seed: rnd1(ix * 31 + iy * 17) * 6.28 });
  }
  const look = { bloom: 0.32, bloomThreshold: 0.8, focus: 1.6, aperture: 0.0022, maxblur: 0.01, exposure: 1.0, vignette: 0.4, grain: 0.02, ao: 0.7, aoRadius: 0.08 };
  return { scene, look, cells, grid, update(t) { for (const c of cells) { c.vac.position.z = -0.02 + Math.sin(t * 1.2 + c.seed) * 0.005; c.nuc.position.y += 0; } } };
}

// ── 2 · cellulose ───────────────────────────────────────────────────
export function celluloseWorld(E) {
  const scene = new THREE.Scene(); scene.environment = E.envMap; scene.environmentIntensity = 0.6;
  bg(scene, '#0f211c', '#040a09');
  lightRig(scene, { key: '#ffedc4', keyI: 3.6, keyPos: [1.4, 2.2, 2.2], rimCol: '#c8ff9a', rimI: 2.2, sky: '#d9e8b0', ground: '#1b2416', hemiI: 0.6, shadowBox: 2, target: [0, 0, 0] });
  const bump = (() => {
    const c = canvas(512, 512, (g, w, h) => {
      g.fillStyle = '#808080'; g.fillRect(0, 0, w, h);
      for (let i = 0; i < 900; i++) g.fillStyle = rnd1(i) > 0.5 ? 'rgba(255,255,255,0.35)' : 'rgba(0,0,0,0.35)', g.fillRect(rnd1(i * 3) * w, rnd1(i * 7) * h, 2 + rnd1(i * 11) * 10, 1.5);
      for (let i = 0; i < 26; i++) { g.strokeStyle = 'rgba(0,0,0,0.25)'; g.lineWidth = 2; g.beginPath(); g.moveTo(0, i * 20); g.lineTo(w, i * 20 + 6); g.stroke(); }
    });
    const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(6, 2); return t;
  })();
  const fiberMat = new THREE.MeshPhysicalMaterial({ color: '#c98f3f', roughness: 0.44, metalness: 0.0, clearcoat: 0.22, clearcoatRoughness: 0.4, envMap: E.envMap, envMapIntensity: 0.65, bumpMap: bump, bumpScale: 0.006 });
  const fiberDeep = new THREE.MeshPhysicalMaterial({ color: '#8a5a22', roughness: 0.5, metalness: 0.0, clearcoat: 0.15, envMap: E.envMap, envMapIntensity: 0.5, bumpMap: bump, bumpScale: 0.006 });
  const gelMat = new THREE.MeshPhysicalMaterial({ color: '#2f7d6a', roughness: 0.15, metalness: 0, transparent: true, opacity: 0.14, depthWrite: false, envMap: E.envMap, envMapIntensity: 0.9, clearcoat: 1 });
  const group = new THREE.Group(); scene.add(group);
  const nF = 54;
  for (let i = 0; i < nF; i++) {
    const a = rnd1(i * 1.7) * 6.2832, r = 0.05 + Math.pow(rnd1(i * 2.9), 0.7) * 0.34;
    const z0 = -1.4 + rnd1(i * 5.3) * 0.5;
    const pts = [];
    for (let k = 0; k <= 8; k++) {
      const z = z0 + k * 0.22;
      pts.push(new THREE.Vector3(Math.cos(a) * r + Math.sin(k * 0.9 + i) * 0.012, Math.sin(a) * r + Math.cos(k * 0.7 + i) * 0.012, z));
    }
    const curve = new THREE.CatmullRomCurve3(pts);
    const rad = 0.006 + rnd1(i * 7.1) * 0.012;
    const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 40, rad, 8, false), i % 3 === 0 ? fiberDeep : fiberMat);
    tube.castShadow = true; tube.receiveShadow = true; group.add(tube);
  }
  const gel = new THREE.Mesh(new THREE.SphereGeometry(0.5, 32, 24), gelMat);
  gel.scale.set(0.85, 0.85, 1.6); gel.position.z = -0.3; scene.add(gel);
  scene.add(dust(220, 3, '#d8ffc0', 0.004));
  const look = { bloom: 0.18, bloomThreshold: 0.95, focus: 1.5, aperture: 0.0026, maxblur: 0.012, exposure: 0.92, vignette: 0.46, grain: 0.022, ao: 0.75, aoRadius: 0.06 };
  return { scene, look, group, update(t) { group.rotation.z = Math.sin(t * 0.2) * 0.03; group.position.z = Math.sin(t * 0.35) * 0.05; } };
}

// ── 3 · molecules (water + sucrose) ─────────────────────────────────
export function moleculeWorld(E) {
  const scene = new THREE.Scene(); scene.environment = E.envMap; scene.environmentIntensity = 0.9;
  bg(scene, '#04121f', '#02060c');
  lightRig(scene, { key: '#e9f6ff', keyI: 3.8, keyPos: [1.5, 2.2, 2.4], rimCol: '#66c8ff', rimI: 3.0, sky: '#9fd8ff', ground: '#07131d', hemiI: 0.6, shadowBox: 2.2, target: [0, 0, 0] });
  const matO = new THREE.MeshPhysicalMaterial({ color: '#e8433a', roughness: 0.16, metalness: 0.0, clearcoat: 1, clearcoatRoughness: 0.08, envMap: E.envMap, envMapIntensity: 1.5 });
  const matH = new THREE.MeshPhysicalMaterial({ color: '#f2f6fb', roughness: 0.22, metalness: 0.0, clearcoat: 0.8, clearcoatRoughness: 0.15, envMap: E.envMap, envMapIntensity: 1.3 });
  const matC = new THREE.MeshPhysicalMaterial({ color: '#2b3038', roughness: 0.28, metalness: 0.15, clearcoat: 0.8, clearcoatRoughness: 0.2, envMap: E.envMap, envMapIntensity: 1.2 });
  const matBond = new THREE.MeshPhysicalMaterial({ color: '#c8d4e2', roughness: 0.3, metalness: 0.7, envMap: E.envMap, envMapIntensity: 1.2 });
  const S = 0.06;                                   // world units per 0.1 nm
  const sphere = new THREE.SphereGeometry(1, 24, 18);
  const bondGeo = new THREE.CylinderGeometry(1, 1, 1, 10, 1);
  const group = new THREE.Group(); scene.add(group);
  const bond = (a, b, r, parent) => {
    const d = new THREE.Vector3().subVectors(b, a), len = d.length();
    const m = new THREE.Mesh(bondGeo, matBond);
    m.position.copy(a).add(b).multiplyScalar(0.5);
    m.scale.set(r, len, r);
    m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize());
    m.castShadow = true; (parent || group).add(m);
  };
  const at = (p, r, mat, parent) => { const m = new THREE.Mesh(sphere, mat); m.position.copy(p); m.scale.setScalar(r); m.castShadow = true; m.receiveShadow = true; (parent || group).add(m); return m; };
  const water = (pos, rot) => {
    const g = new THREE.Group(); g.position.copy(pos); g.rotation.set(rot[0], rot[1], rot[2]); group.add(g);
    const O = new THREE.Vector3(0, 0, 0);
    const H1 = new THREE.Vector3(0.0759 * 3.2, 0.0526 * 3.2, 0).multiplyScalar(S * 1.6);
    const H2 = new THREE.Vector3(-0.0759 * 3.2, 0.0526 * 3.2, 0).multiplyScalar(S * 1.6);
    at(O, 0.031, matO, g); at(H1, 0.017, matH, g); at(H2, 0.017, matH, g);
    bond(O, H1, 0.0075, g); bond(O, H2, 0.0075, g);
    return g;
  };
  for (let i = 0; i < 16; i++) {
    const a = rnd1(i * 1.7) * 6.2832, r = 0.22 + rnd1(i * 3.1) * 0.55, y = (rnd1(i * 5.3) - 0.5) * 0.7;
    water(new THREE.Vector3(Math.cos(a) * r, y, Math.sin(a) * r - 0.2), [rnd1(i) * 3, rnd1(i * 2) * 3, rnd1(i * 3) * 3]);
  }
  // sucrose: 12 C ring + O + H, stylised but bonded
  const suc = new THREE.Group(); suc.position.set(0.02, 0.02, 0.18); suc.scale.setScalar(0.85); group.add(suc);
  const ring = [];
  for (let i = 0; i < 6; i++) {
    const a = i / 6 * 6.2832, p = new THREE.Vector3(Math.cos(a) * 0.17, Math.sin(a) * 0.17, 0);
    ring.push(p); at(p, 0.05, matC, suc);
  }
  for (let i = 0; i < 6; i++) bond(ring[i], ring[(i + 1) % 6], 0.009, suc);
  for (let i = 0; i < 6; i++) {
    const a = i / 6 * 6.2832 + 0.5, p = new THREE.Vector3(Math.cos(a) * 0.25, Math.sin(a) * 0.25, (i % 2 ? 0.05 : -0.05));
    at(p, 0.034, matO, suc); bond(ring[i], p, 0.008, suc);
    const hp = p.clone().add(new THREE.Vector3(Math.cos(a) * 0.05, Math.sin(a) * 0.05, 0.02));
    at(hp, 0.016, matH, suc); bond(p, hp, 0.006, suc);
  }
  const look = { bloom: 0.28, bloomThreshold: 0.85, focus: 1.5, aperture: 0.0022, maxblur: 0.011, exposure: 1.05, vignette: 0.4, grain: 0.018, ao: 0.7, aoRadius: 0.05 };
  const base = group.rotation.y;
  return { scene, look, group, update(t) { group.rotation.y = base + t * 0.06; group.position.y = Math.sin(t * 0.6) * 0.012; } };
}

// ── 4 · atom (oxygen): electrons, shells, mostly empty ───────────────
export function atomWorld(E) {
  const scene = new THREE.Scene(); scene.environment = E.envMap; scene.environmentIntensity = 0.5;
  bg(scene, '#080418', '#010104');
  lightRig(scene, { key: '#dfe8ff', keyI: 2.6, keyPos: [1.4, 2, 2.2], rimCol: '#7aa8ff', rimI: 2.4, sky: '#6f8cff', ground: '#0a0618', hemiI: 0.5, shadowBox: 2, target: [0, 0, 0] });
  const nucMat = new THREE.MeshPhysicalMaterial({ color: '#ff5a4a', roughness: 0.2, clearcoat: 1, emissive: '#7a1408', emissiveIntensity: 0.6, envMap: E.envMap, envMapIntensity: 1.2 });
  const nucMat2 = new THREE.MeshPhysicalMaterial({ color: '#9fb4d8', roughness: 0.25, clearcoat: 1, emissive: '#0d1a3a', emissiveIntensity: 0.4, envMap: E.envMap, envMapIntensity: 1.1 });
  const nuc = new THREE.Group(); scene.add(nuc);
  for (let i = 0; i < 8; i++) {   // O-16: 8 protons + 8 neutrons, all squashed into a point
    const a = rnd1(i * 2.3) * 6.2832, b = Math.acos(2 * rnd1(i * 4.7) - 1), r = 0.012 + rnd1(i * 6.1) * 0.012;
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.014, 16, 12), i % 2 ? nucMat : nucMat2);
    m.position.set(Math.sin(b) * Math.cos(a) * r, Math.cos(b) * r, Math.sin(b) * Math.sin(a) * r); nuc.add(m);
  }
  const shellMat = new THREE.MeshBasicMaterial({ color: '#7fd6ff', transparent: true, opacity: 0.22, side: THREE.DoubleSide, depthWrite: false });
  const shells = new THREE.Group(); scene.add(shells);
  const rings = [[0.34, 2], [0.52, 6]].map(([r, n], i) => {
    const t = new THREE.Mesh(new THREE.TorusGeometry(r, 0.0022, 6, 160), shellMat);
    t.rotation.set(1.1 + i * 0.8, 0.4 * i, 0.2 * i); shells.add(t);
    return { t, r, n, i };
  });
  const eMat = new THREE.MeshBasicMaterial({ color: '#c9f0ff' });
  const electrons = [];
  rings.forEach((ring) => {
    for (let k = 0; k < ring.n; k++) {
      const m = new THREE.Mesh(new THREE.SphereGeometry(0.011, 10, 8), eMat);
      electrons.push({ m, ring, k, ph: k / ring.n * 6.2832 }); scene.add(m);
    }
  });
  // electron cloud
  const cloudGeo = new THREE.BufferGeometry();
  const NC = 900, cp = new Float32Array(NC * 3);
  for (let i = 0; i < NC; i++) { const a = rnd1(i * 1.3) * 6.2832, b = Math.acos(2 * rnd1(i * 2.7) - 1), r = 0.15 + Math.pow(rnd1(i * 3.7), 0.5) * 0.45; cp[i * 3] = Math.sin(b) * Math.cos(a) * r; cp[i * 3 + 1] = Math.cos(b) * r; cp[i * 3 + 2] = Math.sin(b) * Math.sin(a) * r; }
  cloudGeo.setAttribute('position', new THREE.BufferAttribute(cp, 3));
  const cloud = new THREE.Points(cloudGeo, new THREE.PointsMaterial({ color: '#8fd4ff', size: 0.008, transparent: true, opacity: 0.5, depthWrite: false, blending: THREE.AdditiveBlending }));
  scene.add(cloud);
  const cube = wireCube(1.5, '#8fd4ff', 0.35); scene.add(cube);
  const look = { bloom: 0.42, bloomThreshold: 0.75, focus: 1.7, aperture: 0.0022, maxblur: 0.01, exposure: 1.0, vignette: 0.45, grain: 0.02, ao: 0 };
  return { scene, look, nuc, cloud, cube, shells, update(t) {
    electrons.forEach((e) => {
      const a = e.ph + t * (e.ring.i ? 1.1 : 1.7);
      const v = new THREE.Vector3(Math.cos(a) * e.ring.r, Math.sin(a) * e.ring.r, 0).applyEuler(e.ring.t.rotation);
      e.m.position.copy(v);
    });
    cloud.rotation.y = t * 0.12; cloud.rotation.x = t * 0.05;
    nuc.rotation.y = t * 0.8; nuc.scale.setScalar(1 + Math.sin(t * 6) * 0.03);
  } };
}

// ── 5 · nucleus ─────────────────────────────────────────────────────
export function nucleusWorld(E) {
  const scene = new THREE.Scene(); scene.environment = E.envMap; scene.environmentIntensity = 0.6;
  bg(scene, '#100612', '#030104');
  lightRig(scene, { key: '#ffe9dd', keyI: 3.2, keyPos: [1.4, 2.2, 2.4], rimCol: '#ff8f7a', rimI: 2.6, sky: '#ffb4a0', ground: '#140609', hemiI: 0.6, shadowBox: 2, target: [0, 0, 0] });
  const pMat = new THREE.MeshPhysicalMaterial({ color: '#ef4b3c', roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.1, emissive: '#5a1008', emissiveIntensity: 0.35, envMap: E.envMap, envMapIntensity: 1.3 });
  const nMat = new THREE.MeshPhysicalMaterial({ color: '#8fa6c9', roughness: 0.26, clearcoat: 0.9, envMap: E.envMap, envMapIntensity: 1.2 });
  const group = new THREE.Group(); scene.add(group);
  const geo = new THREE.SphereGeometry(0.085, 24, 18);
  const N = 34;
  const items = [];
  for (let i = 0; i < N; i++) {
    const a = rnd1(i * 1.7) * 6.2832, b = Math.acos(2 * rnd1(i * 3.3) - 1), r = Math.pow(rnd1(i * 5.9), 0.45) * 0.42;
    const m = new THREE.Mesh(geo, i % 2 ? pMat : nMat);
    m.position.set(Math.sin(b) * Math.cos(a) * r, Math.cos(b) * r, Math.sin(b) * Math.sin(a) * r);
    m.rotation.set(rnd1(i) * 3, rnd1(i * 2) * 3, rnd1(i * 3) * 3);
    m.castShadow = true; m.receiveShadow = true; group.add(m);
    items.push({ m, base: m.position.clone(), ph: rnd1(i * 7.1) * 6.28 });
  }
  const shell = new THREE.Mesh(new THREE.SphereGeometry(0.56, 48, 32), new THREE.MeshPhysicalMaterial({ color: '#ffd0c0', roughness: 0.12, metalness: 0, transparent: true, opacity: 0.03, depthWrite: false, side: THREE.DoubleSide, envMap: E.envMap, envMapIntensity: 0.35, clearcoat: 0.2 }));
  scene.add(shell);
  const look = { bloom: 0.22, bloomThreshold: 0.94, focus: 1.6, aperture: 0.0024, maxblur: 0.012, exposure: 0.86, vignette: 0.5, grain: 0.02, ao: 0.8, aoRadius: 0.06 };
  return { scene, look, group, shell, update(t) {
    for (const it of items) it.m.position.copy(it.base).add(new THREE.Vector3(Math.sin(t * 3 + it.ph) * 0.008, Math.cos(t * 2.6 + it.ph) * 0.008, Math.sin(t * 3.4 + it.ph) * 0.008));
    group.rotation.y = t * 0.16;
  } };
}

// ── 6 · a proton, with quarks ───────────────────────────────────────
export function quarkWorld(E) {
  const scene = new THREE.Scene(); scene.environment = E.envMap; scene.environmentIntensity = 0.5;
  bg(scene, '#0a0518', '#020106');
  lightRig(scene, { key: '#e8f2ff', keyI: 2.4, keyPos: [1.6, 2.2, 2.4], rimCol: '#8f7aff', rimI: 2.6, sky: '#9fb0ff', ground: '#08040f', hemiI: 0.5, shadowBox: 2, target: [0, 0, 0] });
  const skin = new THREE.Mesh(new THREE.SphereGeometry(0.62, 48, 32), new THREE.MeshPhysicalMaterial({ color: '#a8c0ff', roughness: 0.12, metalness: 0, transparent: true, opacity: 0.035, depthWrite: false, side: THREE.DoubleSide, envMap: E.envMap, envMapIntensity: 0.4, clearcoat: 0.2 }));
  scene.add(skin);
  const cols = ['#ff3b3b', '#3bff7a', '#3b7bff'];
  const quarks = cols.map((c, i) => {
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.075, 24, 18), new THREE.MeshPhysicalMaterial({ color: c, roughness: 0.14, clearcoat: 1, emissive: c, emissiveIntensity: 0.55, envMap: E.envMap }));
    scene.add(m); return m;
  });
  const gluonMat = new THREE.MeshBasicMaterial({ color: '#e6d8ff', transparent: true, opacity: 0.6 });
  const helices = [];
  const helix = (a, b) => {
    const pts = []; const A = a.clone(), B = b.clone(), dir = new THREE.Vector3().subVectors(B, A), len = dir.length();
    const n1 = new THREE.Vector3(0, 1, 0).cross(dir).normalize(), n2 = new THREE.Vector3().crossVectors(dir, n1).normalize();
    for (let i = 0; i <= 42; i++) {
      const u = i / 42, ang = u * 22;
      pts.push(A.clone().addScaledVector(dir, u).addScaledVector(n1, Math.cos(ang) * 0.03).addScaledVector(n2, Math.sin(ang) * 0.03));
    }
    const t = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 90, 0.006, 6, false), gluonMat);
    scene.add(t); return t;
  };
  const base = [new THREE.Vector3(-0.3, 0.1, 0.06), new THREE.Vector3(0.26, 0.16, -0.1), new THREE.Vector3(0.02, -0.28, 0.14)];
  const links = [helix(base[0], base[1]), helix(base[1], base[2]), helix(base[2], base[0])];
  const look = { bloom: 0.5, bloomThreshold: 0.7, focus: 1.5, aperture: 0.0026, maxblur: 0.012, exposure: 1.05, vignette: 0.42, grain: 0.02, ao: 0 };
  return { scene, look, skin, quarks, update(t) {
    quarks.forEach((q, i) => {
      const b = base[i];
      q.position.set(b.x + Math.sin(t * 4 + i * 2.1) * 0.05, b.y + Math.cos(t * 4.7 + i) * 0.05, b.z + Math.sin(t * 3.3 + i * 1.3) * 0.05);
    });
    skin.rotation.y = t * 0.1;
    helices.forEach((h, i) => { h.rotation.z = Math.sin(t * 2 + i) * 0.12; });
  } };
}

// ── 7 · quantum foam / the Planck lattice ───────────────────────────
export function foamWorld(E, opts = {}) {
  const scene = new THREE.Scene(); scene.environment = E.envMap; scene.environmentIntensity = 0.25;
  bg(scene, opts.bgTop || '#0b0a2a', '#010104');
  lightRig(scene, { key: '#b9c6ff', keyI: 1.6, keyPos: [1.2, 2, 2.4], rimCol: '#6f5bff', rimI: 2.2, sky: '#6f8fff', ground: '#050410', hemiI: 0.35, shadowBox: 2, target: [0, 0, 0] });
  const knotGeo = new THREE.TorusKnotGeometry(0.055, 0.014, 70, 8, 2, 3);
  const matA = new THREE.MeshBasicMaterial({ color: '#6fe8ff', transparent: true, opacity: 0.15, blending: THREE.AdditiveBlending, depthWrite: false });
  const matB = new THREE.MeshBasicMaterial({ color: '#a98bff', transparent: true, opacity: 0.17, blending: THREE.AdditiveBlending, depthWrite: false });
  const N = opts.count || 260;
  const knots = new THREE.InstancedMesh(knotGeo, matA, N);
  const O = new THREE.Object3D(), seeds = [];
  for (let i = 0; i < N; i++) {
    seeds.push({ x: (rnd1(i * 1.7) - 0.5) * 1.7, y: (rnd1(i * 3.1) - 0.5) * 1.7, z: (rnd1(i * 5.3) - 0.5) * 1.7, s: 0.5 + rnd1(i * 7.1) * 1.5, ph: rnd1(i * 9.3) * 6.28, spin: (rnd1(i * 11.7) - 0.5) * 2 });
  }
  scene.add(knots);
  const knots2 = new THREE.InstancedMesh(knotGeo, matB, Math.round(N * 0.5)); scene.add(knots2);
  const cube = wireCube(1.9, '#bcd4ff', 0.4); scene.add(cube);
  const cube2 = wireCube(0.95, '#9f8bff', 0.22); scene.add(cube2);
  // a real radial falloff, not a bare sprite quad (an unmapped sprite shows its square edge)
  const glowC = canvas(128, 128, (g) => { const rg = g.createRadialGradient(64, 64, 0, 64, 64, 64); rg.addColorStop(0, 'rgba(255,255,255,0.9)'); rg.addColorStop(0.45, 'rgba(255,255,255,0.35)'); rg.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = rg; g.fillRect(0, 0, 128, 128); });
  const glowTex = new THREE.CanvasTexture(glowC); glowTex.colorSpace = THREE.SRGBColorSpace;
  const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#7f6bff', transparent: true, opacity: 0.32, blending: THREE.AdditiveBlending, depthWrite: false }));
  glow.scale.setScalar(1.1); scene.add(glow);
  const look = { bloom: 0.22, bloomThreshold: 0.95, focus: 2.0, aperture: 0.0016, maxblur: 0.01, exposure: 0.92, vignette: 0.58, grain: 0.022, ao: 0, warm: 0.0 };
  return { scene, look, cube, cube2, update(t, zoom = 0) {
    for (let i = 0; i < N; i++) {
      const s = seeds[i];
      O.position.set(s.x * (1 + zoom), s.y * (1 + zoom), s.z * (1 + zoom));
      O.rotation.set(t * 0.4 * s.spin + s.ph, t * 0.5 * s.spin, s.ph);
      O.scale.setScalar(s.s * (0.6 + 0.35 * Math.sin(t * 2.2 + s.ph)));
      O.updateMatrix(); knots.setMatrixAt(i, O.matrix);
      if (i < knots2.count) {
        O.position.set(-s.x * 1.6, s.y * 1.6, -s.z * 1.3);
        O.scale.setScalar(s.s * 0.7); O.updateMatrix(); knots2.setMatrixAt(i, O.matrix);
      }
    }
    knots.instanceMatrix.needsUpdate = true; knots2.instanceMatrix.needsUpdate = true;
    cube.rotation.y = t * 0.05; cube2.rotation.y = -t * 0.12; cube2.rotation.x = t * 0.05;
    glow.material.opacity = 0.26 + 0.08 * Math.sin(t * 1.6);
  } };
}
