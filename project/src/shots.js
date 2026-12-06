// HOW MANY CUTS TO THE PLANCK LENGTH — original 3D short, 9:16.
// The fruit and the knife are real geometry that really separates; the small scales are built from
// the same physical materials, and the on-screen numbers come from one model: 0.32 m / 2^k, 3k cuts.
import * as THREE from 'three';
import { clamp, lerp, seg, eo, eio, eob } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import { camera, lightRig } from './core/engine.js';
import * as WM from './core/wm.js';
import * as MI from './core/micro.js';
import { drawHud, sizeAt, cutsAt, fmtLen } from './core/hud.js';

export const PRELOAD = null;                      // everything is generated: no models, no HDRIs, no downloads

const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
const BOARD = 0.045;                              // top of the cutting board
const rnd1 = (i) => { const x = Math.sin(i * 91.7 + 47.3) * 43758.5453; return x - Math.floor(x); };

function bgGrad(scene, top, bottom) {
  const c = document.createElement('canvas'); c.width = 8; c.height = 512;
  const g = c.getContext('2d'), gr = g.createLinearGradient(0, 0, 0, 512);
  gr.addColorStop(0, top); gr.addColorStop(1, bottom); g.fillStyle = gr; g.fillRect(0, 0, 8, 512);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  scene.background = t;
}

// ── a knife stroke: place the knife so its edge sits at the cut ─────
function knifePose(kn, pose) {
  const g = kn.group;
  g.position.set(pose.x || 0, pose.y || 0, pose.z || 0);
  g.rotation.set(pose.rx || 0, pose.ry || 0, pose.rz || 0);
  g.scale.setScalar(pose.scale || 1);
  g.visible = pose.show !== false;
}

// ── one box, halved along one axis: keep the low side, throw the high side away ──
const AXIS = { x: 0, y: 1, z: 2 };
function splitSpec(dims, axis) {
  const i = AXIS[axis], half = dims[i] / 2;
  const keep = dims.slice(), gone = dims.slice();
  keep[i] = half; gone[i] = half;
  const kp = [0, 0, 0], gp = [0, 0, 0];
  kp[i] = -half / 2; gp[i] = half / 2;
  return { keep, gone, kp, gp, half };
}
/** a knife stroke cut across the middle of a piece lying on the board (h = the piece's height):
 *  'x' cuts left↔right          → blade edge runs along z, comes straight down
 *  'z' cuts front↔back          → same, squared up by 90°
 *  'y' cuts top↔bottom (a board plane) → blade lies on its side and travels along x */
function strokePose(axis, u, p) {                 // u = the piece's edge length: the stroke scales with it
  const drop = eio(clamp(p));
  const top = u * 1.3 + 0.01, scale = u * 3.4;
  // 'x' and 'z' are downward cuts: the blade is squared so its edge lies in the cut plane, and the
  // handle (local -x) ends up on the near side of the piece
  if (axis === 'x') return { x: 0, y: lerp(top, u * 0.06, drop), z: u * 0.5, ry: Math.PI / 2, scale };
  if (axis === 'z') return { x: -u * 0.5, y: lerp(top, u * 0.06, drop), z: 0, ry: 0, scale };
  // 'y' is a horizontal slice: the blade lies flat and travels through the piece at half its height
  return { x: lerp(-u * 0.6, u * 0.5, drop), y: u * 0.5 + 0.001, z: 0, rx: -Math.PI / 2, ry: 0, scale };
}
function cutFacesFor(axis, side, extra) {
  const f = new Set(extra || []);
  f.add(side > 0 ? '-' + axis : '+' + axis);
  return [...f];
}

export function buildShots(E) {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +Math.max(0, t).toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : Math.max(0, L(i) - 0.10));
  const cam = camera(30), cam2 = camera(34);

  const mats = WM.makeMaterials(E.envMap);

  // ═══════════════════ the kitchen table ═══════════════════
  const sc = new THREE.Scene(); sc.environment = E.envMap; sc.environmentIntensity = 0.55;
  bgGrad(sc, '#241610', '#070403');
  lightRig(sc, { key: '#ffdcb4', keyI: 4.2, keyPos: [1.5, 2.6, 1.8], rimCol: '#ffb27a', rimI: 1.8, sky: '#ffe6cf', ground: '#3a2418', hemiI: 0.55, shadowBox: 1.2, target: [0, 0.1, 0] });
  const top = WM.tabletop(mats); sc.add(top.group);
  const melon = WM.splitMelon(E, mats, BOARD); sc.add(melon.group);
  const juice = WM.juiceFX(mats); sc.add(juice.group);
  const kn = WM.knife(mats); sc.add(kn.group);
  // warm out-of-focus highlights behind (the engine's DOF turns these into bokeh)
  const bokehMat = new THREE.MeshBasicMaterial({ color: '#ffbe86', toneMapped: false });
  for (let i = 0; i < 5; i++) {
    const b = new THREE.Mesh(new THREE.SphereGeometry(0.02, 12, 10), bokehMat);
    b.position.set(-0.55 + i * 0.29, 0.55 + rnd1(i) * 0.2, -1.35 - rnd1(i * 3) * 0.3);
    sc.add(b);
  }
  const LOOK = (focus, aperture = 0.0016) => ({ bloom: 0.22, bloomThreshold: 0.9, focus, aperture, maxblur: 0.008, exposure: 1.0, vignette: 0.36, grain: 0.018, ao: 0.85, aoRadius: 0.09 });

  // ═══════════════════ 01 · the whole fruit ═══════════════════
  add({ id: 'S01', at: cut(0), note: 'tabletop: whole 32 cm watermelon, knife comes in', draw(lt, d, t, blit) {
    melon.setCut(0); melon.setSep(0);
    melon.halves.right.position.set(0, 0, 0); melon.halves.right.rotation.set(0, 0, 0);
    const k = eio(clamp(lt / d));
    // far enough back that the whole 32 cm fruit sits in frame with air around it
    cam.position.set(lerp(1.40, 1.25, k), lerp(0.80, 0.72, k), lerp(1.05, 0.95, k));
    cam.lookAt(0, 0.145, 0);
    // the blade is squared up for an x-cut: edge along z, handle toward the lens, edge just above the rind
    const settle = eio(seg(lt, d * 0.30, d * 0.90));
    knifePose(kn, { x: 0, z: 0.11, ry: Math.PI / 2, rz: 0.10, scale: 0.80, y: lerp(0.78, 0.295, settle) });
    E.render(sc, cam, LOOK(cam.position.distanceTo(V3(0, 0.14, 0)), 0.0012)); blit();
    drawHud({ stage: '01', title: 'WHOLE FRUIT', k: 0 });
  } });
  cue(0.5, 'slide', { dur: 0.8, gain: 0.30 });

  // ═══════════════════ 02 · one real cut ═══════════════════
  const c1 = Wd('cut', 1);
  add({ id: 'S02', at: cut(1), transition: { type: 'dissolve', dur: 0.28 }, note: 'the blade crosses the fruit; halves separate; camera stays on the left half', draw(lt, d, t, blit) {
    const p = clamp((t - (c1 - 0.06)) / 0.40);
    melon.setCut(eio(p)); melon.setSep(0);
    // once the blade is through, the far half is pushed away to the right and tips over, leaving the
    // kept half standing with its fresh face to the lens
    const away = eio(seg(t, c1 - 0.02, c1 + 0.78));
    melon.halves.right.position.set(away * 0.03, away * 0.01, -away * 0.42);
    // turn the far half's cut face away from the lens so it never ghosts over the board
    melon.halves.right.rotation.set(away * -0.24, away * -0.75, 0);
    const y = lerp(BOARD + 2 * WM.HALF + 0.02, BOARD - 0.015, eio(p));
    knifePose(kn, { x: 0, z: 0.11, ry: Math.PI / 2, rz: 0.10, scale: 0.80, y });
    // through: the knife lifts away over the shoulder of the fruit
    if (p >= 1) { const lift = eio(seg(t, c1 + 0.50, c1 + 1.05)); knifePose(kn, { x: lift * 0.04, z: 0.11 + lift * 0.40, ry: Math.PI / 2, rz: 0.10, scale: 0.80, y: lerp(BOARD, 0.56, lift) }); }
    const swing = eio(seg(t, c1 + 0.62, c1 + 1.60));
    cam.position.set(lerp(1.25, 0.56, swing), lerp(0.72, 0.34, swing), lerp(0.95, 0.68, swing));
    cam.lookAt(lerp(0, 0, swing), lerp(0.145, 0.155, swing), 0.0);
    juice.update(clamp((t - c1) / 1.2));
    E.render(sc, cam, LOOK(cam.position.distanceTo(V3(0, 0.15, 0)), 0.0009)); blit();
    drawHud({ stage: '02', title: 'HALVED', k: 1 });
  } });
  cue(c1 - 0.05, 'whoosh', { gain: 0.4 }); cue(c1 + 0.5, 'thud', { gain: 0.5 }); cue(c1 + 0.55, 'bubbles', { dur: 1.1, gain: 0.35 });

  // ═══════════════════ 03 · three axes, six cuts ═══════════════════
  const cubeScene = new THREE.Scene(); cubeScene.environment = E.envMap; cubeScene.environmentIntensity = 0.55;
  bgGrad(cubeScene, '#1c120c', '#060403');
  lightRig(cubeScene, { key: '#ffdcb4', keyI: 4.0, keyPos: [1.4, 2.6, 1.9], rimCol: '#ffb27a', rimI: 1.6, sky: '#ffe6cf', ground: '#3a2418', hemiI: 0.5, shadowBox: 0.8, target: [0, 0.08, 0] });
  const board2 = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.045, 0.5), mats.woodMat);
  board2.position.y = BOARD / 2; board2.receiveShadow = true; cubeScene.add(board2);
  const kn2 = WM.knife(mats); cubeScene.add(kn2.group);
  const wood2 = mats.woodMat.map;

  // prebuild the pieces: 16 cm cube → 8 cm → 4 cm, one halving per axis per round
  const cutsSpec = [];
  {
    let dims = [0.16, 0.16, 0.16];
    const order = ['x', 'y', 'z', 'x', 'y', 'z'];
    for (const axis of order) {
      const sp = splitSpec(dims, axis);
      const keepMesh = WM.melonCube(mats, sp.keep, cutFacesFor(axis, -1, dims[1] < 0.16 ? ['+y'] : ['+y']));
      const goneMesh = WM.melonCube(mats, sp.gone, cutFacesFor(axis, +1, ['+y']));
      keepMesh.visible = false; goneMesh.visible = false;
      const cy0 = BOARD + dims[1] / 2;
      keepMesh.position.set(sp.kp[0], cy0 + sp.kp[1], sp.kp[2]);
      goneMesh.position.set(sp.gp[0], cy0 + sp.gp[1], sp.gp[2]);
      cubeScene.add(keepMesh, goneMesh);
      cutsSpec.push({ axis, dims, sp, keepMesh, goneMesh });
      dims = sp.keep;
    }
  }
  const C3 = [Wd('keep', 2), Wd('one', 2) + 0.55, Wd('fourteen', 2), Wd('halvings', 2) + 0.35, Wd('three', 2) - 0.15, Wd('axes', 2)];
  add({ id: 'S03', at: cut(2), transition: { type: 'zoomblur', dur: 0.32 }, note: 'the half becomes a cube and is halved on x, y, z', draw(lt, d, t, blit) {
    // which cut are we in?
    let idx = -1; for (let i = 0; i < C3.length; i++) if (t >= C3[i] - 0.12) idx = i;
    for (const c of cutsSpec) { c.keepMesh.visible = false; c.goneMesh.visible = false; }
    let hudK = 1;
    if (idx < 0) {
      // before the first cut: the 16 cm block, whole
      cutsSpec[0].keepMesh.visible = cutsSpec[0].goneMesh.visible = true;
      cutsSpec[0].keepMesh.position.set(cutsSpec[0].sp.kp[0], BOARD + cutsSpec[0].dims[1] / 2 + cutsSpec[0].sp.kp[1], cutsSpec[0].sp.kp[2]);
      cutsSpec[0].goneMesh.position.set(cutsSpec[0].sp.gp[0], BOARD + cutsSpec[0].dims[1] / 2 + cutsSpec[0].sp.gp[1], cutsSpec[0].sp.gp[2]);
    } else {
      const c = cutsSpec[idx], f = clamp((t - (C3[idx] - 0.12)) / 0.62);
      const sep = eio(clamp((f - 0.25) / 0.75)) * 0.09;
      const drop = eo(clamp((f - 0.55) / 0.45));
      const cy = BOARD + c.sp.keep[1] / 2;
      c.keepMesh.visible = true; c.goneMesh.visible = f < 0.85;
      c.keepMesh.position.set(lerp(c.sp.kp[0], 0, drop), cy, lerp(c.sp.kp[2], 0, drop));
      c.goneMesh.position.set(c.sp.gp[0] + sep * 0.6, cy + c.sp.gp[1] + sep * 0.2 - drop * 0.10, c.sp.gp[2] + sep);
      c.goneMesh.rotation.z = -sep * 4; c.goneMesh.rotation.x = sep * 2;
      hudK = idx < 2 ? 1 : idx < 5 ? 2 : 3;                  // 16 cm → 8 cm → 4 cm
      // knife stroke for this axis
      const kp = clamp(f / 0.55);
      // the knife is smaller than a chef's knife here: the pieces are 4–16 cm and the camera is close
      const sp2 = strokePose(c.axis, c.dims[0], kp);
      knifePose(kn2, { ...sp2, y: BOARD + sp2.y, show: f < 0.92 });
    }
    // frame the piece at a constant fraction of its own size, so every halving reads as the same size
    // the piece on screen is what is still there plus what is flying away, so frame that pair
    const piece = (idx >= 0 ? cutsSpec[idx].sp.keep : cutsSpec[0].dims)[0];
    const dd = Math.max(piece * 2 * 6.6, 0.10) * (1 - 0.05 * eio(clamp(lt / d)));
    const ty = BOARD + piece * 0.5;
    wood2.repeat.set(1.9 / dd, 1.35 / dd);
    // 32 deg off the x axis: the squared-up blade shows its face instead of its edge
    cam.position.set(0.42 * dd, ty + 0.44 * dd, 0.80 * dd);
    cam.lookAt(0, ty, 0);
    E.render(cubeScene, cam, LOOK(cam.position.distanceTo(V3(0, BOARD + 0.06, 0)), 0.0018)); blit();
    drawHud({ stage: '03', title: 'THREE AXES', k: hudK });
  } });
  C3.forEach((tt) => cue(tt - 0.10, 'whoosh', { gain: 0.28 }));
  cue(C3[0] + 0.5, 'thud', { gain: 0.4 });

  // ═══════════════════ 04 · the montage down to 5 mm ═══════════════════
  const mont = WM.melonCube(mats, [0.04, 0.04, 0.04], ['+y', '+x', '-x', '+z', '-z']);
  mont.position.y = BOARD + 0.02; cubeScene.add(mont);
  const M4 = [Wd('three', 3), Wd('hundred', 3), Wd('every', 3), Wd('smaller', 3)];
  add({ id: 'S04', at: cut(3), transition: { type: 'whip', dur: 0.3, dir: 1 }, note: 'rapid halving: 2 cm → 5 mm, the camera keeps the kept piece the same size', draw(lt, d, t, blit) {
    cutsSpec.forEach((c) => { c.keepMesh.visible = false; c.goneMesh.visible = false; });
    const p = clamp((t - (cut(3) + 0.1)) / Math.max(0.4, d - 0.5));
    const kf = 3 + p * 3.0;                                  // 4 cm → 5 mm (the number the next line says)
    const s = 0.32 / Math.pow(2, kf);
    mont.visible = true;
    mont.scale.setScalar(s / 0.04);
    mont.position.y = BOARD + s / 2;
    mont.rotation.y = p * 1.5;
    // the camera only glides part of the way (the piece really does get smaller on screen)
    // the camera follows the piece but not all the way, so it visibly shrinks on screen
    const dd = Math.max(1.30 * Math.pow(s, 0.52), 0.045);
    wood2.repeat.set(1.7 / dd, 1.2 / dd);
    cam.position.set(0.42 * dd, BOARD + s * 0.5 + 0.40 * dd, 0.80 * dd);
    cam.lookAt(0, BOARD + s * 0.5, 0);
    // one physical knife, scaled to the world it is cutting in
    const ks = 0.18 * (s / 0.04);
    const flash = (p * 3) % 1;
    knifePose(kn2, { x: 0, y: BOARD + s * 1.15, z: s * 0.55, ry: Math.PI / 2, scale: ks, show: flash < 0.22 });
    E.render(cubeScene, cam, LOOK(cam.position.distanceTo(V3(0, BOARD + s / 2, 0)), 0.0016)); blit();
    const kk = Math.round(kf);
    drawHud({ stage: '04', title: 'EVERY CUT 8x SMALLER', k: kk });
  } });
  [1, 2, 3, 4, 5].forEach((i) => cue(cut(3) + 0.35 + i * 0.8, 'whoosh', { gain: 0.22 }));

  // ═══════════════════ 05 · plant cells ═══════════════════
  const CELL = MI.cellWorld(E); CELL.grid.scale.setScalar(0.62);
  add({ id: 'S05', at: cut(4), transition: { type: 'zoomblur', dur: 0.34 }, note: 'inside the flesh: packed plant cells', draw(lt, d, t, blit) {
    CELL.update(t);
    const k = eio(clamp(lt / d));
    cam2.position.set(lerp(0.06, 0.02, k), lerp(0.05, 0.0, k), lerp(2.0, 1.25, k));
    cam2.lookAt(0, 0, 0);
    E.render(CELL.scene, cam2, { ...CELL.look, focus: cam2.position.distanceTo(V3(0, 0, 0.1)), aperture: 0.0022 }); blit();
    drawHud({ stage: '05', title: 'PLANT CELLS', k: 11 });
  } });
  cue(cut(4) + 0.2, 'shimmer', { dur: 1.0, gain: 0.3 });

  // ═══════════════════ 06 · cellulose ═══════════════════
  const CELLU = MI.celluloseWorld(E);
  add({ id: 'S06', at: cut(5), transition: { type: 'zoomblur', dur: 0.34 }, note: 'cellulose microfibrils: the wall itself', draw(lt, d, t, blit) {
    CELLU.update(t);
    const k = eio(clamp(lt / d));
    cam2.position.set(lerp(-0.18, 0.10, k), lerp(0.10, 0.03, k), lerp(1.15, 0.62, k));
    cam2.lookAt(0, 0, 0.25);
    E.render(CELLU.scene, cam2, { ...CELLU.look, focus: cam2.position.distanceTo(V3(0, 0, 0.3)), aperture: 0.0026 }); blit();
    drawHud({ stage: '06', title: 'CELLULOSE', k: 19 });
  } });
  cue(cut(5), 'slide', { dur: 0.9, gain: 0.25 });

  // ═══════════════════ 07 · molecules ═══════════════════
  const MOL = MI.moleculeWorld(E);
  add({ id: 'S07', at: cut(6), transition: { type: 'zoomblur', dur: 0.32 }, note: 'water and sucrose: ball-and-stick, real bond angles', draw(lt, d, t, blit) {
    MOL.update(t);
    const k = eio(clamp(lt / d));
    const a = lerp(-0.5, 0.25, k);
    cam2.position.set(Math.sin(a) * 1.15, 0.18 + 0.05 * Math.sin(t * 0.7), Math.cos(a) * 1.15);
    cam2.lookAt(0, 0.02, 0.1);
    E.render(MOL.scene, cam2, { ...MOL.look, focus: cam2.position.distanceTo(V3(0, 0, 0.1)), aperture: 0.0022 }); blit();
    drawHud({ stage: '07', title: 'MOLECULES', k: 30 });
  } });
  cue(cut(6) + 0.15, 'molecule', { gain: 0.35 }); cue(cut(6) + 0.9, 'molecule', { gain: 0.28 });

  // ═══════════════════ 08 · atoms, and empty space ═══════════════════
  const ATOM = MI.atomWorld(E);
  add({ id: 'S08', at: cut(7), transition: { type: 'zoomblur', dur: 0.34 }, note: 'the atom: a point-like nucleus, electrons, and a lot of nothing', draw(lt, d, t, blit) {
    ATOM.update(t);
    // pull back to reveal how empty it is, then drift back in
    const out = eio(seg(lt, 0.1, d * 0.62)), back = eio(seg(lt, d * 0.72, d));
    const dist = lerp(0.55, 2.35, out) * lerp(1, 0.72, back);
    cam2.position.set(Math.sin(t * 0.35) * 0.2, 0.12 + Math.sin(t * 0.5) * 0.08, dist);
    cam2.lookAt(0, 0, 0);
    E.render(ATOM.scene, cam2, { ...ATOM.look, focus: dist, aperture: 0.0018 }); blit();
    drawHud({ stage: '08', title: 'AN ATOM IS EMPTY', k: 31 });
  } });
  cue(cut(7) + 0.1, 'shimmer', { dur: 1.2, gain: 0.3 });

  // ═══════════════════ 09 · the nucleus ═══════════════════
  const NUC = MI.nucleusWorld(E);
  add({ id: 'S09', at: cut(8), transition: { type: 'zoomblur', dur: 0.32 }, note: 'the nucleus: 100,000x smaller than the atom', draw(lt, d, t, blit) {
    NUC.update(t);
    const k = eio(clamp(lt / d));
    cam2.position.set(lerp(0.56, 0.27, k), lerp(0.35, 0.09, k), lerp(6.16, 5.39, k));
    cam2.lookAt(0, 0, 0);
    E.render(NUC.scene, cam2, { ...NUC.look, focus: cam2.position.distanceTo(V3(0, 0, 0)), aperture: 0.0024 }); blit();
    drawHud({ stage: '09', title: 'THE NUCLEUS', k: 48 });
  } });
  cue(cut(8), 'thud', { gain: 0.35 });

  // ═══════════════════ 10 · quarks ═══════════════════
  const QUARK = MI.quarkWorld(E);
  add({ id: 'S10', at: cut(9), transition: { type: 'zoomblur', dur: 0.32 }, note: 'inside a proton: three quarks (illustration)', draw(lt, d, t, blit) {
    QUARK.update(t);
    const k = eio(clamp(lt / d));
    cam2.position.set(lerp(2.36, 1.50, k), lerp(0.91, 0.48, k), lerp(5.88, 4.95, k));
    cam2.lookAt(0, 0, 0);
    E.render(QUARK.scene, cam2, { ...QUARK.look, focus: cam2.position.distanceTo(V3(0, 0, 0)), aperture: 0.0026 }); blit();
    drawHud({ stage: '10', title: 'PROTONS · QUARKS', k: 52, note: 'HYPOTHETICAL ILLUSTRATION' });
  } });
  cue(cut(9) + 0.2, 'sparkle', { gain: 0.3 });

  // ═══════════════════ 11 · past the atom ═══════════════════
  const FOAM = MI.foamWorld(E, { count: 220 });
  add({ id: 'S11', at: cut(10), transition: { type: 'zoomblur', dur: 0.4 }, note: 'the part no knife can reach: a map, not a surface', draw(lt, d, t, blit) {
    FOAM.update(t, 0);
    const k = eio(clamp(lt / d));
    cam2.position.set(0.05 + Math.sin(t * 0.2) * 0.1, 0.08, lerp(2.6, 1.9, k));
    cam2.lookAt(0, 0, 0);
    E.render(FOAM.scene, cam2, { ...FOAM.look, focus: cam2.position.distanceTo(V3(0, 0, 0)), aperture: 0.0018 }); blit();
    drawHud({ stage: '11', title: 'BEYOND THE ATOM', k: 80, note: 'HYPOTHETICAL ILLUSTRATION' });
  } });
  cue(cut(10) + 0.1, 'rumble', { dur: 1.6, gain: 0.3 });

  // ═══════════════════ 12 · the Planck length ═══════════════════
  const PLANCK = MI.foamWorld(E, { count: 300, bgTop: '#120a2e' });
  add({ id: 'S12', at: cut(11), transition: { type: 'zoomblur', dur: 0.42 }, note: '1.54e-35 m: the same order as the Planck length', draw(lt, d, t, blit) {
    PLANCK.update(t, 0.15 * eio(clamp(lt / d)));
    const k = eio(clamp(lt / d));
    cam2.position.set(Math.sin(t * 0.12) * 0.2, 0.05, lerp(1.9, 1.55, k));
    cam2.lookAt(0, 0, 0);
    E.render(PLANCK.scene, cam2, { ...PLANCK.look, focus: cam2.position.distanceTo(V3(0, 0, 0)), aperture: 0.0016 }); blit();
    drawHud({ stage: '12', title: 'PLANCK LENGTH', k: 114, note: 'NOT A PROVEN SMALLEST LENGTH' });
  } });
  cue(cut(11), 'shimmer', { dur: 1.4, gain: 0.35 });

  // ═══════════════════ 13 · 342 cuts ═══════════════════
  const FIN = MI.foamWorld(E, { count: 150, bgTop: '#0a0620' });
  add({ id: 'S13', at: cut(12), transition: { type: 'dissolve', dur: 0.4 }, note: 'close: 342 cuts, and the model itself runs out', draw(lt, d, t, blit) {
    FIN.update(t, -0.1 * eio(clamp(lt / d)));
    const k = eio(clamp(lt / d));
    cam2.position.set(0, 0.02, lerp(1.5, 2.15, k));
    cam2.lookAt(0, 0, 0);
    E.render(FIN.scene, cam2, { ...FIN.look, focus: cam2.position.distanceTo(V3(0, 0, 0)), aperture: 0.0014 }); blit();
    drawHud({ stage: '13', title: '342 CUTS · 114 PER AXIS', k: 114 });
  } });
  cue(cut(12), 'shimmer', { dur: 1.8, gain: 0.4 });

  return { shots: S, cues: CUES };
}
