// On-screen science layer: stage, scale, cut counter. Deliberately quiet — no boxes, no clutter.
import { ctx, clamp } from './lib.js';

export const SIZE0 = 0.32;                              // metres across, the whole fruit
export const sizeAt = (k) => SIZE0 / Math.pow(2, k);    // edge length after k halvings per axis
export const cutsAt = (k) => 3 * k;                     // three axes, one halving each

const SUP = { '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹', '-': '⁻' };
const sup = (n) => String(n).split('').map((c) => SUP[c] || c).join('');

/** human length with a fixed 3 significant figures, or scientific notation below 1 am */
export function fmtLen(m) {
  if (m >= 0.01) return (m * 100).toFixed(1) + ' cm';
  if (m >= 0.0005) return (m * 1000).toFixed(2) + ' mm';
  if (m >= 1e-4) return (m * 1e3).toFixed(2) + ' mm';
  if (m >= 1e-6) return (m * 1e6).toFixed(m >= 1e-5 ? 1 : 2) + ' µm';
  if (m >= 1e-9) return (m * 1e9).toFixed(m >= 1e-8 ? 1 : 2) + ' nm';
  if (m >= 1e-12) return (m * 1e12).toFixed(m >= 1e-11 ? 1 : 2) + ' pm';
  if (m >= 1e-15) return (m * 1e15).toFixed(m >= 1e-14 ? 1 : 2) + ' fm';
  if (m >= 1e-18) return (m * 1e18).toFixed(m >= 1e-17 ? 1 : 2) + ' am';
  const e = Math.floor(Math.log10(m)), mant = m / Math.pow(10, e);
  return mant.toFixed(1) + ' × 10' + sup(e) + ' m';
}

function shadow(on, blur = 26, dy = 6, a = 0.72) {
  ctx.shadowColor = on ? 'rgba(0,0,0,' + a + ')' : 'transparent';
  ctx.shadowBlur = on ? blur : 0; ctx.shadowOffsetY = on ? dy : 0;
}

/** o = { stage, title, k, note, accent } */
export function drawHud(o) {
  const pad = 72;
  ctx.save();
  ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
  // stage index + title (top left)
  shadow(true, 18, 4, 0.6);
  ctx.fillStyle = 'rgba(255,255,255,0.96)'; ctx.font = '900 34px Inter'; ctx.letterSpacing = '7px';
  ctx.fillText(o.stage, pad, 132);
  ctx.letterSpacing = '2.5px'; ctx.font = '800 26px Inter'; ctx.fillStyle = 'rgba(255,255,255,0.80)';
  ctx.fillText(o.title, pad, 170);
  // scale (top right)
  ctx.textAlign = 'right';
  ctx.letterSpacing = '0px';
  const sizeTxt = o.size || fmtLen(sizeAt(o.k));
  ctx.font = '900 82px Inter'; ctx.fillStyle = o.accent || '#ffffff';
  shadow(true, 30, 8, 0.7);
  ctx.fillText(sizeTxt, 1080 - pad, 128);
  ctx.font = '800 24px Inter'; ctx.letterSpacing = '3px'; ctx.fillStyle = 'rgba(255,255,255,0.82)';
  ctx.fillText('CUTS ' + String(cutsAt(o.k)).padStart(3, '0') + ' / 342', 1080 - pad, 172);
  // hairline + ticks under the header
  shadow(false);
  const w = 1080 - pad * 2;
  ctx.strokeStyle = 'rgba(255,255,255,0.22)'; ctx.lineWidth = 1.4;
  ctx.beginPath(); ctx.moveTo(pad, 206); ctx.lineTo(pad + w, 206); ctx.stroke();
  for (let i = 0; i <= 16; i++) {
    const x = pad + (w * i) / 16, h = i % 4 === 0 ? 10 : 5;
    ctx.globalAlpha = i % 4 === 0 ? 0.4 : 0.22;
    ctx.beginPath(); ctx.moveTo(x, 206); ctx.lineTo(x, 206 + h); ctx.stroke();
  }
  ctx.globalAlpha = 1;
  if (o.note) {
    ctx.textAlign = 'center'; ctx.font = '800 24px Inter'; ctx.letterSpacing = '5px';
    ctx.fillStyle = 'rgba(255,255,255,0.66)'; shadow(true, 16, 3, 0.55);
    ctx.fillText(o.note, 540, 1418);
  }
  ctx.restore();
}
