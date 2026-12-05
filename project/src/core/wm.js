// Original 32 cm watermelon kit: procedural rind + flesh, a real split (clipping planes),
// cube pieces with per-face rind/flesh materials, a steel knife, a wooden board.
// Everything is generated here — no textures or models are loaded.
import * as THREE from 'three';
import { clamp, lerp } from './lib.js';

export const SIZE = 0.32;                                  // the fruit is 32.0 cm along its long axis
export const HALF = 0.11;                                  // cross-section radius (22 cm across)
const C = {
  rindDeep: '#22401c', rindMid: '#3c6522', rindLight: '#7f9f3f', stripe: '#93b256',
  flesh: '#e04a37', fleshDeep: '#c5322a', fleshPale: '#f29680', pith: '#f4eed6', seed: '#1d140d',
};

const canvas = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); return c; };
const texture = (c, rep = [1, 1], srgb = true) => {
  const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep[0], rep[1]); t.anisotropy = 8;
  return t;
};
const rnd = (i) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

// ───────────────────────────── textures ─────────────────────────────
/** watermelon rind: dark green ground, wavy light stripes running pole to pole, fine speckle */
export function rindTexture(rep = [3, 2]) {
  const c = canvas(1024, 512, (g, w, h) => {
    const grd = g.createLinearGradient(0, 0, 0, h);
    grd.addColorStop(0, C.rindDeep); grd.addColorStop(0.45, C.rindMid); grd.addColorStop(1, C.rindDeep);
    g.fillStyle = grd; g.fillRect(0, 0, w, h);
    // long stripes (uneven spacing, soft wavy edges)
    let x = -40;
    for (let i = 0; x < w + 60; i++) {
      const sw = 20 + rnd(i * 3.1) * 30, amp = 5 + rnd(i * 5.3) * 12, ph = rnd(i * 7.7) * 6.28;
      g.beginPath();
      for (let y = -10; y <= h + 10; y += 8) {
        const xx = x + Math.sin(y / h * 3.4 + ph) * amp + Math.sin(y / h * 9.1 + ph * 2) * amp * 0.3;
        y === -10 ? g.moveTo(xx, y) : g.lineTo(xx, y);
      }
      for (let y = h + 10; y >= -10; y -= 8) {
        const xx = x + sw + Math.sin(y / h * 3.4 + ph + 0.5) * amp + Math.sin(y / h * 9.1 + ph * 2) * amp * 0.3;
        g.lineTo(xx, y);
      }
      g.closePath();
      const sg = g.createLinearGradient(x, 0, x + sw, 0);
      sg.addColorStop(0, 'rgba(60,92,32,0.9)'); sg.addColorStop(0.3, C.stripe); sg.addColorStop(0.7, C.rindLight); sg.addColorStop(1, 'rgba(60,92,32,0.9)');
      g.fillStyle = sg; g.fill();
      x += sw + 26 + rnd(i * 11.3) * 46;
    }
    // mottle + speckle
    for (let i = 0; i < 2600; i++) {
      const px = rnd(i * 1.7) * w, py = rnd(i * 2.9) * h, r = 0.6 + rnd(i * 4.3) * 2.4;
      g.fillStyle = rnd(i * 6.1) > 0.5 ? 'rgba(18,32,12,0.20)' : 'rgba(170,196,120,0.14)';
      g.beginPath(); g.arc(px, py, r, 0, 6.2832); g.fill();
    }
    for (let i = 0; i < 60; i++) {   // soft dark field spots
      const px = rnd(i * 13.7) * w, py = rnd(i * 17.3) * h, r = 20 + rnd(i * 19.1) * 70;
      const rg = g.createRadialGradient(px, py, 0, px, py, r);
      rg.addColorStop(0, 'rgba(12,24,8,0.16)'); rg.addColorStop(1, 'rgba(12,24,8,0)');
      g.fillStyle = rg; g.fillRect(px - r, py - r, r * 2, r * 2);
    }
  });
  return texture(c, rep);
}

/** a fresh cut through watermelon flesh: deep red core, paler edges, cell dapple, moisture glints, pith ring */
export function fleshTexture(withPith = true) {
  const c = canvas(1024, 1024, (g, w, h) => {
    const cx = w / 2, cy = h / 2;
    const grd = g.createRadialGradient(cx, cy, 10, cx, cy, w * 0.52);
    grd.addColorStop(0, C.fleshDeep); grd.addColorStop(0.35, C.flesh); grd.addColorStop(0.82, C.fleshPale); grd.addColorStop(1, '#f7c4ae');
    g.fillStyle = grd; g.fillRect(0, 0, w, h);
    // radial flesh structure
    for (let i = 0; i < 150; i++) {
      const a = rnd(i * 3.7) * 6.2832, r0 = rnd(i * 5.9) * 60, r1 = 300 + rnd(i * 7.3) * 210;
      g.strokeStyle = 'rgba(150,30,26,0.13)'; g.lineWidth = 2 + rnd(i * 9.1) * 7;
      g.beginPath(); g.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0);
      g.lineTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1); g.stroke();
    }
    // cells: translucent round/oval units with bright edges
    for (let i = 0; i < 5200; i++) {
      const a = rnd(i * 1.3) * 6.2832, rr = Math.sqrt(rnd(i * 2.7)) * w * 0.5;
      const px = cx + Math.cos(a) * rr, py = cy + Math.sin(a) * rr, r = 3 + rnd(i * 4.9) * 9;
      g.fillStyle = rnd(i * 8.3) > 0.5 ? 'rgba(255,190,170,0.10)' : 'rgba(150,32,28,0.10)';
      g.beginPath(); g.ellipse(px, py, r, r * (0.7 + rnd(i * 6.7) * 0.6), rnd(i * 5.1) * 3.14, 0, 6.2832); g.fill();
    }
    // moisture: tiny specular beads
    for (let i = 0; i < 900; i++) {
      const a = rnd(i * 2.1) * 6.2832, rr = Math.sqrt(rnd(i * 3.3)) * w * 0.47;
      const px = cx + Math.cos(a) * rr, py = cy + Math.sin(a) * rr, r = 1 + rnd(i * 7.9) * 2.6;
      const rg = g.createRadialGradient(px - r * 0.3, py - r * 0.3, 0, px, py, r * 1.6);
      rg.addColorStop(0, 'rgba(255,255,255,0.85)'); rg.addColorStop(1, 'rgba(255,220,210,0)');
      g.fillStyle = rg; g.fillRect(px - r * 2, py - r * 2, r * 4, r * 4);
    }
    if (withPith) {   // pale pith ring + a thin green outer line
      g.strokeStyle = C.pith; g.lineWidth = w * 0.055;
      g.beginPath(); g.arc(cx, cy, w * 0.472, 0, 6.2832); g.stroke();
      g.strokeStyle = 'rgba(206,222,160,0.95)'; g.lineWidth = w * 0.018;
      g.beginPath(); g.arc(cx, cy, w * 0.499, 0, 6.2832); g.stroke();
      g.strokeStyle = 'rgba(120,150,70,0.55)'; g.lineWidth = w * 0.006;
      g.beginPath(); g.arc(cx, cy, w * 0.44, 0, 6.2832); g.stroke();
    }
  });
  return texture(c);
}

/** seam of a cubed piece: flesh with a paler edge, used on cut faces */
export function cutFaceTexture() {
  const c = canvas(512, 512, (g, w, h) => {
    g.fillStyle = C.flesh; g.fillRect(0, 0, w, h);
    const rg = g.createRadialGradient(w / 2, h / 2, 30, w / 2, h / 2, w * 0.8);
    rg.addColorStop(0, 'rgba(200,50,42,0.55)'); rg.addColorStop(0.7, 'rgba(235,110,90,0.15)'); rg.addColorStop(1, 'rgba(250,190,170,0.55)');
    g.fillStyle = rg; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 1500; i++) {
      const px = rnd(i * 1.9) * w, py = rnd(i * 3.3) * h, r = 2 + rnd(i * 5.7) * 7;
      g.fillStyle = rnd(i * 7.1) > 0.5 ? 'rgba(255,200,185,0.10)' : 'rgba(150,30,26,0.12)';
      g.beginPath(); g.ellipse(px, py, r, r * 0.75, rnd(i * 2.3) * 3.14, 0, 6.2832); g.fill();
    }
    for (let i = 0; i < 260; i++) {
      const px = rnd(i * 4.1) * w, py = rnd(i * 6.7) * h, r = 1 + rnd(i * 8.9) * 2.2;
      const sg = g.createRadialGradient(px, py, 0, px, py, r * 1.8);
      sg.addColorStop(0, 'rgba(255,255,255,0.8)'); sg.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = sg; g.fillRect(px - r * 2, py - r * 2, r * 4, r * 4);
    }
  });
  return texture(c);
}

export function woodTexture(rep = [1, 1]) {
  const c = canvas(1024, 512, (g, w, h) => {
    g.fillStyle = '#8a5f3c'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 240; i++) {
      const y = rnd(i * 1.7) * h, a = 0.05 + rnd(i * 3.1) * 0.16;
      g.strokeStyle = rnd(i * 4.3) > 0.5 ? 'rgba(60,36,18,' + a + ')' : 'rgba(196,150,104,' + a * 0.8 + ')';
      g.lineWidth = 1 + rnd(i * 7.7) * 5;
      g.beginPath();
      for (let x = -20; x <= w + 20; x += 16) {
        const yy = y + Math.sin(x / w * 6.2 + i) * 6 + Math.sin(x / w * 15 + i * 2) * 2.2;
        x === -20 ? g.moveTo(x, yy) : g.lineTo(x, yy);
      }
      g.stroke();
    }
    for (let i = 0; i < 7; i++) {   // knots
      const px = rnd(i * 11.3) * w, py = rnd(i * 13.9) * h, r = 10 + rnd(i * 17.1) * 22;
      for (let k = 0; k < 9; k++) {
        g.strokeStyle = 'rgba(70,42,22,0.18)'; g.lineWidth = 1.4;
        g.beginPath(); g.ellipse(px, py, r * (0.3 + k * 0.14), r * (0.16 + k * 0.08), 0.3, 0, 6.2832); g.stroke();
      }
    }
  });
  return texture(c, rep);
}

// ───────────────────────────── materials ─────────────────────────────
export function makeMaterials(envMap) {
  const rindMap = rindTexture([1, 1]);        // one wrap = no mirrored tile seam on the fruit
  const fleshMap = fleshTexture(true), cutMap = cutFaceTexture();
  const wood = woodTexture([3, 2]);
  const rind = new THREE.MeshPhysicalMaterial({
    map: rindMap, color: '#ffffff', roughness: 0.42, metalness: 0.0, clearcoat: 0.12, clearcoatRoughness: 0.55,
    sheen: 0.25, sheenRoughness: 0.7, sheenColor: new THREE.Color('#9dbb72'), envMap, envMapIntensity: 0.75,
  });
  rind.bumpMap = rindMap; rind.bumpScale = 0.012; rind.roughnessMap = rindMap;
  const flesh = new THREE.MeshPhysicalMaterial({
    map: fleshMap, roughness: 0.34, metalness: 0.0, clearcoat: 0.55, clearcoatRoughness: 0.24,
    sheen: 0.45, sheenRoughness: 0.5, sheenColor: new THREE.Color('#ffb9a8'), envMap, envMapIntensity: 0.9,
  });
  flesh.bumpMap = fleshMap; flesh.bumpScale = 0.004;
  const cut = new THREE.MeshPhysicalMaterial({
    map: cutMap, roughness: 0.3, metalness: 0.0, clearcoat: 0.6, clearcoatRoughness: 0.22,
    sheen: 0.4, sheenRoughness: 0.5, sheenColor: new THREE.Color('#ffb9a8'), envMap, envMapIntensity: 0.85,
  });
  cut.bumpMap = cutMap; cut.bumpScale = 0.0035;
  const pith = new THREE.MeshStandardMaterial({ color: C.pith, roughness: 0.62, envMap, envMapIntensity: 0.5 });
  const seed = new THREE.MeshPhysicalMaterial({ color: C.seed, roughness: 0.28, metalness: 0.0, clearcoat: 0.7, clearcoatRoughness: 0.2, envMap, envMapIntensity: 1.0 });
  const steel = new THREE.MeshPhysicalMaterial({ color: '#b8c2cc', metalness: 1.0, roughness: 0.17, envMap, envMapIntensity: 1.05, clearcoat: 0.3, clearcoatRoughness: 0.1 });
  const steelDark = new THREE.MeshPhysicalMaterial({ color: '#8f9aa5', metalness: 1.0, roughness: 0.26, envMap, envMapIntensity: 1.1 });
  const handle = new THREE.MeshPhysicalMaterial({ color: '#241a16', roughness: 0.36, metalness: 0.05, clearcoat: 0.55, clearcoatRoughness: 0.3, envMap, envMapIntensity: 0.7 });
  const woodMat = new THREE.MeshPhysicalMaterial({ map: wood, roughness: 0.62, metalness: 0.0, clearcoat: 0.12, clearcoatRoughness: 0.55, envMap, envMapIntensity: 0.45 });
  woodMat.bumpMap = wood; woodMat.bumpScale = 0.006;
  const tableMat = new THREE.MeshStandardMaterial({ map: woodTexture([5, 4]), roughness: 0.78, metalness: 0.0, envMap, envMapIntensity: 0.3 });
  const juice = new THREE.MeshPhysicalMaterial({ color: '#a32b21', roughness: 0.08, metalness: 0.0, clearcoat: 1.0, clearcoatRoughness: 0.05, transparent: true, opacity: 0.82, envMap, envMapIntensity: 1.3 });
  return { rind, flesh, cut, pith, seed, steel, steelDark, handle, woodMat, tableMat, juice, envMap, rindMap, fleshMap, cutMap };
}

// ───────────────────────────── the fruit ─────────────────────────────
function lumpySphere() {
  const geo = new THREE.SphereGeometry(1, 160, 96);
  const pos = geo.attributes.position, v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    const n = v.clone().normalize();
    const d = 1
      + 0.014 * Math.sin(n.x * 5.7 + 1.3) * Math.cos(n.z * 4.9 - 0.4)
      + 0.010 * Math.sin(n.y * 6.9 + 2.1) * Math.cos(n.x * 3.7 + 1.1)
      + 0.008 * Math.sin(n.z * 9.3 + 0.7);
    pos.setXYZ(i, n.x * d, n.y * d, n.z * d);
  }
  geo.computeVertexNormals();
  return geo;
}

/** whole fruit: 32 cm long, 22 cm tall, lying on the board (its long axis along X) */
export function wholeMelon(mats) {
  const g = new THREE.Group();
  const m = new THREE.Mesh(lumpySphere(), mats.rind);
  m.scale.set(SIZE / 2, HALF, HALF);
  m.position.y = HALF * 0.98;
  m.castShadow = true; m.receiveShadow = true;
  g.add(m);
  // stem scar
  const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.009, 0.02, 12), new THREE.MeshStandardMaterial({ color: '#6b5a2c', roughness: 0.85 }));
  stem.position.set(SIZE / 2 - 0.006, HALF * 0.98 + 0.012, 0); stem.rotation.z = -0.5; stem.castShadow = true;
  g.add(stem);
  return { group: g, body: m };
}

/** two halves via clipping; setCut(0..1) walks the blade down, setSep opens the gap.
 *  y0 is the height of the board (the fruit sits on it), so the clip planes stay in world space. */
export function splitMelon(E, mats, y0 = 0.045) {
  E.renderer.localClippingEnabled = true;
  const geo = lumpySphere();
  const scale = new THREE.Vector3(SIZE / 2, HALF, HALF);
  const CY = y0 + HALF;                                   // centre of the fruit
  const topPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -(y0 + 2 * HALF));
  const lowPlane = new THREE.Plane(new THREE.Vector3(0, -1, 0), y0 + 2 * HALF);
  const leftP = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 0), rightP = new THREE.Plane(new THREE.Vector3(1, 0, 0), 0);
  const mk = (planes) => {
    const m = mats.rind.clone(); m.clippingPlanes = planes; m.clipShadows = true; m.side = THREE.DoubleSide;
    const mesh = new THREE.Mesh(geo, m); mesh.scale.copy(scale); mesh.position.y = CY; mesh.castShadow = true; mesh.receiveShadow = true;
    return mesh;
  };
  // topPlane keeps the part ABOVE the blade (already split), lowPlane keeps the part BELOW it
  // (still whole). At cut 0 the blade sits above the fruit, so the whole shell survives.
  const topMesh = mk([lowPlane]);                          // the uncut shell under the blade's edge
  const leftMesh = mk([leftP, topPlane]);
  const rightMesh = mk([rightP, topPlane]);
  // each half is a group: the sphere inside is scaled to the fruit's shape, while the cut face and
  // the seeds are added to the unscaled group so they keep real-world dimensions
  const leftHalf = new THREE.Group(), rightHalf = new THREE.Group();
  leftHalf.add(leftMesh); rightHalf.add(rightMesh);
  const g = new THREE.Group(); g.add(topMesh, leftHalf, rightHalf);

  const capGeo = new THREE.CircleGeometry(1, 128);
  const rimGeo = new THREE.RingGeometry(0.905, 1.0, 128);
  // the cut face, its pith rim and its seeds live inside the half they belong to, so a half that
  // is lifted or knocked off the board keeps its own face and seeds with it
  const caps = [-1, 1].map((s) => {
    const host = s < 0 ? leftHalf : rightHalf;
    const m = mats.flesh.clone(); m.clippingPlanes = [topPlane]; m.clipShadows = true; m.side = THREE.DoubleSide;
    const c = new THREE.Mesh(capGeo, m); c.rotation.y = s * Math.PI / 2;
    c.scale.set(HALF, HALF, 1); c.position.set(s * 0.0006, CY, 0); host.add(c);
    const rm = mats.pith.clone(); rm.clippingPlanes = [topPlane]; rm.side = THREE.DoubleSide;
    const r = new THREE.Mesh(rimGeo, rm); r.rotation.y = s * Math.PI / 2; r.scale.set(HALF, HALF, 1);
    r.position.set(s * 0.0010, CY, 0); host.add(r);
    return { c, r, s };
  });
  const seedGeo = new THREE.SphereGeometry(1, 14, 10);
  const O = new THREE.Object3D(), seedData = { '-1': [], '1': [] };
  for (let i = 0; i < 46; i++) {
    const s = i % 2 === 0 ? -1 : 1, a = rnd(i * 3.1) * 6.2832, rr = (0.34 + rnd(i * 5.7) * 0.45) * HALF;
    seedData[s].push({ y: CY + Math.sin(a) * rr, z: Math.cos(a) * rr, rot: a, sz: 0.0030 + rnd(i * 7.3) * 0.0017 });
  }
  const seeds = {};
  for (const s of [-1, 1]) {
    const im = new THREE.InstancedMesh(seedGeo, mats.seed, seedData[s].length);
    im.castShadow = false;
    (s < 0 ? leftHalf : rightHalf).add(im);
    seeds[s] = im;
  }
  const state = { cut: 0, sep: 0 };
  const apply = () => {
    const bladeY = lerp(y0 + 2 * HALF + 0.004, y0, clamp(state.cut));
    topPlane.constant = -bladeY;
    lowPlane.constant = bladeY;
    const sep = state.sep * HALF * 0.5;
    leftHalf.position.x = -sep; rightHalf.position.x = sep;
    for (const s of [-1, 1]) {
      const d = seedData[s], im = seeds[s];
      for (let i = 0; i < d.length; i++) {
        O.position.set(s * 0.0018, d[i].y, d[i].z);
        O.rotation.set(0.2, s * Math.PI / 2, d[i].rot);
        O.scale.set(d[i].sz * 0.62, d[i].sz * 1.5, d[i].sz * 0.55);
        O.updateMatrix(); im.setMatrixAt(i, O.matrix);
      }
      im.instanceMatrix.needsUpdate = true;
      im.visible = state.cut > 0.015;
    }
    // one surface at a time: before the first cut only the whole shell, after it only the two halves
    topMesh.visible = state.cut < 0.999;
    leftHalf.visible = rightHalf.visible = state.cut > 0.002;
    const show = state.cut > 0.015;
    caps.forEach((c) => { c.c.visible = show; c.r.visible = show; });
  };
  apply();
  return { group: g, halves: { left: leftHalf, right: rightHalf }, setCut: (v) => { state.cut = v; apply(); }, setSep: (v) => { state.sep = v; apply(); } };
}

/** a cube piece: outer faces keep rind, cut faces show flesh.
 *  The rind texture is cloned per piece and re-scaled to the piece's real size, so a 1.5 cm chip shows
 *  the same stripes as the whole fruit instead of the same count of stripes stretched over a smaller face. */
export function melonCube(mats, size, cutFaces) {
  const s = typeof size === 'number' ? [size, size, size] : size;
  const geo = new THREE.BoxGeometry(s[0], s[1], s[2], 1, 1, 1);
  const order = ['+x', '-x', '+y', '-y', '+z', '-z'];
  const ext = { '+x': 2, '-x': 2, '+y': 0, '-y': 0, '+z': 0, '-z': 0 };   // map u spans z for x faces, x otherwise
  const ev = { '+x': 1, '-x': 1, '+y': 2, '-y': 2, '+z': 1, '-z': 1 };   // map v spans y for x/z faces
  const rind = mats.rind.clone();
  rind.map = mats.rindMap.clone(); rind.map.needsUpdate = true;
  rind.bumpMap = rind.map; rind.roughnessMap = rind.map;
  const list = order.map((k) => {
    if (cutFaces.includes(k)) return mats.cut;
    const mm = rind.clone();
    mm.map = rind.map.clone(); mm.map.needsUpdate = true;
    // a 1.6 cm chip shows the same stripe spacing as the whole fruit, not four stripes stretched over it
    mm.map.repeat.set(Math.max(0.18, s[ext[k]] / 0.32), Math.max(0.18, s[ev[k]] / 0.22));
    mm.bumpMap = mm.map; mm.roughnessMap = mm.map;
    return mm;
  });
  const m = new THREE.Mesh(geo, list);
  m.castShadow = true; m.receiveShadow = true;
  return m;
}

/** the knife: extruded blade, polished edge, dark handle */
export function knife(mats) {
  const g = new THREE.Group();
  const shape = new THREE.Shape();
  shape.moveTo(0, 0); shape.lineTo(0, 0.058); shape.lineTo(0.19, 0.055);
  shape.quadraticCurveTo(0.268, 0.049, 0.305, 0.004); shape.lineTo(0.30, 0); shape.closePath();
  const bladeGeo = new THREE.ExtrudeGeometry(shape, { depth: 0.0045, bevelEnabled: true, bevelThickness: 0.0012, bevelSize: 0.0014, bevelSegments: 3, steps: 1 });
  bladeGeo.translate(0, 0, -0.00225);
  const blade = new THREE.Mesh(bladeGeo, mats.steel); blade.castShadow = true; blade.receiveShadow = true;
  g.add(blade);
  // bright honed edge
  const edge = new THREE.Mesh(new THREE.BoxGeometry(0.295, 0.0026, 0.0016), mats.steelDark);
  edge.position.set(0.148, 0.0008, 0); g.add(edge);
  // bolster
  const bol = new THREE.Mesh(new THREE.BoxGeometry(0.012, 0.062, 0.014), mats.steelDark);
  bol.position.set(-0.006, 0.03, 0); bol.castShadow = true; g.add(bol);
  // handle
  const h = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.012, 0.13, 24), mats.handle);
  h.rotation.z = Math.PI / 2; h.position.set(-0.076, 0.031, 0); h.castShadow = true; h.receiveShadow = true; g.add(h);
  for (const x of [-0.036, -0.074, -0.112]) {
    const r = new THREE.Mesh(new THREE.TorusGeometry(0.0135, 0.0012, 8, 28), mats.steelDark);
    r.rotation.y = Math.PI / 2; r.position.set(x, 0.031, 0); g.add(r);
  }
  return { group: g };
}

/** cutting board + table */
export function tabletop(mats) {
  const g = new THREE.Group();
  const board = new THREE.Mesh(new THREE.BoxGeometry(0.86, 0.045, 0.5), mats.woodMat);
  board.position.y = 0.0225; board.castShadow = true; board.receiveShadow = true; g.add(board);
  const brd = new THREE.Mesh(new THREE.BoxGeometry(0.88, 0.012, 0.52), mats.woodMat);
  brd.position.y = 0.005; brd.receiveShadow = true; g.add(brd);
  const table = new THREE.Mesh(new THREE.PlaneGeometry(6, 6), mats.tableMat);
  table.rotation.x = -Math.PI / 2; table.position.y = -0.001; table.receiveShadow = true; g.add(table);
  return { group: g, board };
}

/** juice: a pool ring + droplets that jump on impact */
export function juiceFX(mats, count = 90) {
  const g = new THREE.Group();
  const geo = new THREE.SphereGeometry(1, 12, 10);
  const drops = new THREE.InstancedMesh(geo, mats.juice, count);
  drops.castShadow = false; drops.frustumCulled = false; g.add(drops);
  const pool = new THREE.Mesh(new THREE.CircleGeometry(0.16, 64), mats.juice);
  pool.rotation.x = -Math.PI / 2; pool.position.y = 0.0465; pool.scale.set(1, 0.55, 1); g.add(pool);
  const O = new THREE.Object3D();
  const data = [];
  for (let i = 0; i < count; i++) {
    const a = rnd(i * 2.7) * 6.2832, sp = 0.25 + rnd(i * 4.1) * 0.9;
    data.push({ a, sp, r: 0.0016 + rnd(i * 6.3) * 0.0028, delay: rnd(i * 3.9) * 0.22, up: 0.05 + rnd(i * 8.1) * 0.12 });
  }
  const update = (t) => {
    for (let i = 0; i < count; i++) {
      const d = data[i], k = clamp((t - d.delay) * 2.6);
      const r = d.sp * k * 0.22 + 0.012;
      O.position.set(Math.cos(d.a) * r, 0.05 + Math.sin(k * Math.PI) * d.up - k * k * 0.045, Math.sin(d.a) * r * 0.7);
      O.scale.setScalar(d.r * (k > 0.02 ? 1 : 0.001)); O.rotation.set(d.a, d.a, 0); O.updateMatrix();
      drops.setMatrixAt(i, O.matrix);
    }
    drops.instanceMatrix.needsUpdate = true;
    pool.scale.set(0.34 + 0.20 * clamp(t), 0.22 + 0.16 * clamp(t), 1);
    pool.visible = t > 0.05;
  };
  update(0);
  return { group: g, update };
}