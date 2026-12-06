// Efeitos e elementos 2D: textos com profundidade, pílulas, carimbos, contadores, fundos, grão, brilho e transições.
import { W, H, clamp, lerp, easeOutBack, easeOutCubic, easeInCubic, easeInOutCubic, rng, canvas } from './util.js';

export const SIMB_HEX = { tri: '#2ee6a8', bola: '#ff3d5a', xis: '#5b8cff', quad: '#ff6ad5' };

export function font(size, weight = 900, fam = 'Montserrat') {
  return `${weight} ${size}px "${fam}"`;
}

/** Texto com extrusão (2.5D). o: { size, weight, fam, fill, stroke, strokeW, depth, depthColor, align, colors, tracking, glow } */
export function text3D(ctx, str, x, y, o = {}) {
  const size = o.size ?? 90, fam = o.fam ?? 'Montserrat', weight = o.weight ?? 900;
  const tracking = o.tracking ?? 0;
  ctx.save();
  ctx.font = font(size, weight, fam);
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  const chars = [...str];
  const widths = chars.map((c) => ctx.measureText(c).width + tracking);
  const total = widths.reduce((a, b) => a + b, 0) - tracking;
  const x0 = o.align === 'left' ? x : o.align === 'right' ? x - total : x - total / 2;
  const depth = o.depth ?? Math.round(size * 0.07);
  const strokeW = o.strokeW ?? 0;
  const each = (fn) => {
    let cx = x0;
    chars.forEach((c, i) => { fn(c, cx, i); cx += widths[i]; });
  };
  if (o.shadow !== false) {
    ctx.save();
    ctx.shadowColor = 'rgba(0,0,0,0.6)';
    ctx.shadowBlur = size * 0.4;
    ctx.shadowOffsetY = size * 0.12;
    ctx.fillStyle = 'rgba(0,0,0,0.01)';
    each((c, cx) => ctx.fillText(c, cx + depth * 0.5, y + depth));
    ctx.restore();
  }
  if (depth > 0) {
    ctx.fillStyle = ctx.strokeStyle = o.depthColor ?? '#0a0b12';
    ctx.lineWidth = strokeW;
    for (let k = depth; k >= 1; k--) {
      each((c, cx) => { if (strokeW) ctx.strokeText(c, cx + k * 0.5, y + k); ctx.fillText(c, cx + k * 0.5, y + k); });
    }
  }
  if (strokeW > 0) {
    ctx.strokeStyle = o.stroke ?? '#000';
    each((c, cx) => ctx.strokeText(c, cx, y));
  }
  if (o.glow) { ctx.shadowColor = o.glow; ctx.shadowBlur = size * 0.45; }
  each((c, cx, i) => {
    if (c === ' ') return;
    ctx.fillStyle = o.colors ? o.colors[i % o.colors.length] : (o.fill ?? '#fff');
    ctx.fillText(c, cx, y);
  });
  if (o.shine !== false) {
    ctx.shadowColor = 'transparent';
    ctx.globalCompositeOperation = 'source-atop';
    const g = ctx.createLinearGradient(0, y - size * 0.5, 0, y + size * 0.15);
    g.addColorStop(0, 'rgba(255,255,255,0.3)');
    g.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = g;
    each((c, cx) => ctx.fillText(c, cx, y));
  }
  ctx.restore();
  return total;
}

export function measure(str, size, weight = 900, fam = 'Montserrat', tracking = 0) {
  const c = _m.getContext('2d');
  c.font = font(size, weight, fam);
  return c.measureText(str).width + tracking * ([...str].length - 1);
}
const _m = canvas(8, 8);

/**
 * Bloco de título. linhas: [{t, size, fill, colors, fam, weight, tracking, dx}]
 * anim: 'pop' (cresce com rebote), 'slide' (desliza), 'rise' (sobe com fade). Entra em `at`, sai em `out`.
 */
export function title(ctx, t, spec) {
  const { at, out = Infinity, x = W / 2, y, lines, gap = 1.06, anim = 'rise', align = 'center' } = spec;
  if (t < at || t > out + 0.35) return;
  let yy = y;
  lines.forEach((ln, i) => {
    const size = ln.size ?? 96;
    const st = at + i * (spec.stagger ?? 0.1);
    const pin = clamp((t - st) / (anim === 'pop' ? 0.32 : 0.45));
    const pout = clamp((t - out) / 0.3);
    if (pin <= 0) { yy += size * gap; return; }
    let sc = 1, dx = 0, dy = 0;
    if (anim === 'pop') sc = lerp(0.3, 1, easeOutBack(pin, 2.2));
    if (anim === 'slide') dx = (1 - easeOutCubic(pin)) * (align === 'right' ? 300 : -300);
    if (anim === 'rise') dy = (1 - easeOutCubic(pin)) * size * 0.8;
    dy -= easeInCubic(pout) * size * 0.5;
    const alpha = Math.min(1, pin * 2.2) * (1 - pout);
    ctx.save();
    ctx.globalAlpha *= alpha;
    ctx.translate(x + dx + (ln.dx ?? 0), yy + size / 2 + dy);
    ctx.scale(sc, sc);
    if (anim === 'rise' || anim === 'slide') {
      // revelação por máscara (de baixo para cima)
      ctx.beginPath();
      ctx.rect(-W, -size * 0.75, W * 2, size * 1.5);
      ctx.clip();
    }
    text3D(ctx, ln.t, 0, 0, { size, align, ...ln });
    ctx.restore();
    yy += size * gap;
  });
}

export function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

/** Pílula com texto. o: { size, bg, color, border, align, fam, weight, icon(ctx,x,y,s) } */
export function pill(ctx, str, cx, cy, o = {}) {
  const size = o.size ?? 40;
  ctx.save();
  ctx.font = font(size, o.weight ?? 800, o.fam ?? 'Montserrat');
  ctx.textBaseline = 'middle';
  const icon = o.icon ? size * 1.25 : 0;
  const w = ctx.measureText(str).width + size * 1.3 + icon, h = size * 1.8;
  const x = o.align === 'left' ? cx : o.align === 'right' ? cx - w : cx - w / 2;
  ctx.globalAlpha *= o.alpha ?? 1;
  ctx.translate(x + w / 2, cy);
  ctx.scale(o.scale ?? 1, o.scale ?? 1);
  ctx.translate(-w / 2, 0);
  ctx.shadowColor = 'rgba(0,0,0,0.5)';
  ctx.shadowBlur = 24;
  ctx.shadowOffsetY = 8;
  ctx.fillStyle = o.bg ?? 'rgba(8,10,18,0.82)';
  roundRect(ctx, 0, -h / 2, w, h, h / 2);
  ctx.fill();
  ctx.shadowColor = 'transparent';
  if (o.border) { ctx.strokeStyle = o.border; ctx.lineWidth = 3; ctx.stroke(); }
  if (o.icon) o.icon(ctx, size * 0.65 + icon / 2, 0, size * 0.85);
  ctx.fillStyle = o.color ?? '#fff';
  ctx.fillText(str, size * 0.65 + icon, 2);
  ctx.restore();
  return w;
}
/** Pílula animada (entra deslizando e some). */
export function pillAnim(ctx, t, at, out, str, cx, cy, o = {}) {
  if (t < at || t > out + 0.3) return;
  const p = easeOutBack(clamp((t - at) / 0.4), 1.6), q = clamp((t - out) / 0.3);
  ctx.save();
  ctx.globalAlpha = clamp((t - at) / 0.2) * (1 - q);
  const dx = (1 - p) * (o.from ?? 0);
  pill(ctx, str, cx + dx, cy + (1 - p) * (o.fromY ?? 30), { ...o, scale: lerp(0.85, 1, p) });
  ctx.restore();
}

/** Carimbo com batida. */
export function stamp(ctx, lines, cx, cy, lt, o = {}) {
  if (lt < 0) return;
  const p = clamp(lt / 0.16);
  const sc = lerp(o.from ?? 2.4, 1, easeInCubic(p)) * (o.scale ?? 1);
  const color = o.color ?? '#ff2d48';
  ctx.save();
  ctx.globalAlpha *= Math.min(1, p * 1.5) * (o.alpha ?? 1);
  ctx.translate(cx, cy);
  ctx.rotate(o.rot ?? -0.1);
  ctx.scale(sc, sc);
  const sizes = lines.map((l) => l.size ?? 90);
  const wmax = Math.max(...lines.map((l, i) => { ctx.font = font(sizes[i]); return ctx.measureText(l.t).width; }));
  const hTot = sizes.reduce((a, b) => a + b * 1.05, 0);
  const w = wmax + 80, h = hTot + 56;
  ctx.fillStyle = o.bg ?? 'rgba(0,0,0,0.25)';
  roundRect(ctx, -w / 2, -h / 2, w, h, 20);
  ctx.fill();
  ctx.lineWidth = 12;
  ctx.strokeStyle = color;
  ctx.stroke();
  ctx.lineWidth = 4;
  roundRect(ctx, -w / 2 + 15, -h / 2 + 15, w - 30, h - 30, 12);
  ctx.stroke();
  let y = -hTot / 2;
  ctx.textBaseline = 'middle';
  ctx.textAlign = 'center';
  lines.forEach((l, i) => {
    ctx.font = font(sizes[i]);
    ctx.fillStyle = color;
    ctx.fillText(l.t, 0, y + sizes[i] * 0.55);
    y += sizes[i] * 1.05;
  });
  ctx.globalCompositeOperation = 'destination-out';
  const r = rng(o.seed ?? 7);
  for (let i = 0; i < 140; i++) {
    ctx.globalAlpha = 0.5 * r();
    ctx.beginPath();
    ctx.arc((r() - 0.5) * w, (r() - 0.5) * h, 2 + r() * 8, 0, 6.283);
    ctx.fill();
  }
  ctx.restore();
}

/** Contador grande: número subindo de 0 até v. */
export function counter(ctx, t, at, v, x, y, o = {}) {
  if (t < at) return;
  const dur = o.dur ?? 1.6;
  const p = easeOutCubic(clamp((t - at) / dur));
  const val = v * p;
  const dec = o.dec ?? 0;
  const s = (o.prefix ?? '') + val.toFixed(dec).replace('.', ',').replace(/\B(?=(\d{3})+(?!\d))/g, '.') + (o.suffix ?? '');
  const a = clamp((t - at) / 0.25) * (o.alpha ?? 1);
  const pop = t - at - dur;
  const sc = pop > 0 && pop < 0.35 ? 1 + 0.12 * Math.sin((pop / 0.35) * Math.PI) : 1;
  ctx.save();
  ctx.globalAlpha *= a;
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  text3D(ctx, s, 0, 0, { size: o.size ?? 150, fill: o.fill ?? '#fff', align: o.align ?? 'center', glow: o.glow, fam: o.fam, weight: o.weight, depth: o.depth });
  ctx.restore();
}

// ------------------------------------------------------------------ fundos e luz
export function gradientBg(ctx, inner, outer, cx = W / 2, cy = H * 0.45, r = W * 0.7) {
  const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, r);
  g.addColorStop(0, inner);
  g.addColorStop(1, outer);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
}
/** Feixes de luz vindos de cima (holofotes) */
export function beams(ctx, t, o = {}) {
  const n = o.n ?? 5, r = rng(o.seed ?? 3);
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  for (let i = 0; i < n; i++) {
    const x0 = (o.x0 ?? 0) + r() * W, sw = 120 + r() * 220, ang = (r() - 0.5) * 0.5 + Math.sin(t * 0.25 + i) * 0.08;
    const g = ctx.createLinearGradient(0, -50, 0, H);
    g.addColorStop(0, o.color ?? 'rgba(120,160,255,0.16)');
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.globalAlpha = (o.alpha ?? 1) * (0.5 + 0.5 * Math.sin(t * 0.6 + i * 2.1));
    ctx.beginPath();
    ctx.moveTo(x0, -50);
    ctx.lineTo(x0 + sw * 0.15, -50);
    ctx.lineTo(x0 + Math.tan(ang) * H + sw, H);
    ctx.lineTo(x0 + Math.tan(ang) * H - sw, H);
    ctx.closePath();
    ctx.fill();
  }
  ctx.restore();
}
/** Raios girando (para coroas e números). */
export function rays(ctx, cx, cy, t, o = {}) {
  const n = o.n ?? 18, rot = (o.speed ?? 0.08) * t, len = o.len ?? W * 0.8;
  const colors = o.colors ?? ['rgba(255,255,255,1)'];
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  ctx.globalAlpha = o.alpha ?? 0.12;
  for (let i = 0; i < n; i++) {
    const a = rot + (i / n) * Math.PI * 2, w = (o.width ?? 0.07) * (0.6 + 0.4 * Math.sin(i * 2.3));
    const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, len);
    g.addColorStop(0, colors[i % colors.length]);
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(cx + Math.cos(a - w) * len, cy + Math.sin(a - w) * len);
    ctx.lineTo(cx + Math.cos(a + w) * len, cy + Math.sin(a + w) * len);
    ctx.closePath();
    ctx.fill();
  }
  ctx.restore();
}
/** Partículas (poeira de luz) subindo. */
export function particles(ctx, t, seed, o = {}) {
  const r = rng(seed), n = o.n ?? 50;
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  for (let i = 0; i < n; i++) {
    const x = r() * W, y0 = r() * H, sp = 15 + r() * 50, ph = r() * 6.28, s = 1 + r() * (o.size ?? 3);
    const y = (((y0 - t * sp) % H) + H) % H;
    const xx = x + Math.sin(t * 0.5 + ph) * 20;
    ctx.globalAlpha = Math.max(0, (0.35 + 0.65 * Math.sin(t * 2 + ph)) * (o.alpha ?? 0.6));
    ctx.fillStyle = o.color ?? '#9fc0ff';
    ctx.beginPath();
    ctx.arc(xx, y, s, 0, 6.283);
    ctx.fill();
  }
  ctx.restore();
}
/** Grade de "planta técnica" (anos 80). */
export function blueprint(ctx, t, alpha = 1) {
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.fillStyle = '#071a33';
  ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = 'rgba(120,180,255,0.10)';
  ctx.lineWidth = 1;
  const off = (t * 12) % 40;
  for (let x = -40 + off; x < W; x += 40) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
  for (let y = -40 + off; y < H; y += 40) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
  ctx.strokeStyle = 'rgba(120,180,255,0.2)';
  for (let x = -200 + off * 5; x < W; x += 200) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
  for (let y = -200 + off * 5; y < H; y += 200) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
  ctx.restore();
}
/** Ondas de luz (fitas senoidais). */
export function waves(ctx, t, o = {}) {
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  const n = o.n ?? 5;
  for (let k = 0; k < n; k++) {
    ctx.strokeStyle = o.color ?? 'rgba(255,255,255,0.12)';
    ctx.lineWidth = 2 + k * 1.5;
    ctx.globalAlpha = (o.alpha ?? 1) * (0.4 + 0.15 * k);
    ctx.beginPath();
    for (let i = 0; i <= 80; i++) {
      const x = (i / 80) * W;
      const y = (o.y ?? H * 0.62) + Math.sin(i * 0.09 + t * (0.4 + k * 0.07) + k * 0.8) * (40 + k * 18) + Math.sin(i * 0.031 - t * 0.3) * 50;
      ctx[i ? 'lineTo' : 'moveTo'](x, y);
    }
    ctx.stroke();
  }
  ctx.restore();
}

// ------------------------------------------------------------------ símbolos 2D
export function drawSymbol(ctx, kind, cx, cy, s, color, lw) {
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = lw ?? s * 0.22;
  ctx.lineJoin = 'miter';
  ctx.beginPath();
  if (kind === 'bola') ctx.arc(cx, cy, s * 0.82, 0, Math.PI * 2);
  else if (kind === 'quad') ctx.rect(cx - s * 0.7, cy - s * 0.7, s * 1.4, s * 1.4);
  else if (kind === 'tri') {
    const R = s * 0.95, oy = s * 0.12;
    for (let k = 0; k < 3; k++) {
      const a = -Math.PI / 2 + k * 2.0944;
      ctx[k ? 'lineTo' : 'moveTo'](cx + R * Math.cos(a), cy + oy + R * Math.sin(a));
    }
    ctx.closePath();
  } else {
    const L = s * 0.78;
    ctx.moveTo(cx - L, cy - L); ctx.lineTo(cx + L, cy + L);
    ctx.moveTo(cx + L, cy - L); ctx.lineTo(cx - L, cy + L);
  }
  ctx.stroke();
  ctx.restore();
}
/** Transição: os 4 símbolos atravessam a tela (centro em tc). */
export function symbolSweep(ctx, t, tc) {
  const p = (t - (tc - 0.55)) / 1.1;
  if (p <= 0 || p >= 1) return;
  const kinds = ['tri', 'bola', 'xis', 'quad'];
  ctx.save();
  // escurece no meio da passagem (esconde o corte)
  const d = 1 - Math.abs(p - 0.5) / 0.5;
  ctx.globalAlpha = clamp(d * 1.8 - 0.5) * 0.9;
  ctx.fillStyle = '#05060a';
  ctx.fillRect(0, 0, W, H);
  kinds.forEach((k, i) => {
    const pi = clamp((p - i * 0.06) / 0.76);
    if (pi <= 0 || pi >= 1) return;
    const e = easeInOutCubic(pi);
    const x = lerp(W + 500, -500, e);
    const y = H / 2 + (i - 1.5) * 230 + Math.sin(pi * 3 + i) * 40;
    const s = 300;
    for (let tr = 4; tr >= 0; tr--) {
      ctx.globalAlpha = tr === 0 ? 1 : 0.12;
      ctx.save();
      ctx.translate(x + tr * 70, y);
      ctx.rotate((1 - e) * 2.4 * (i % 2 ? 1 : -1));
      if (tr === 0) { ctx.shadowColor = SIMB_HEX[k]; ctx.shadowBlur = 50; }
      drawSymbol(ctx, k, 0, 0, s, SIMB_HEX[k], 70);
      ctx.restore();
    }
  });
  ctx.restore();
}

// ------------------------------------------------------------------ pós: brilho, grão, vinheta, tubo de TV
const _gl = canvas(480, 270);
/** Brilho (bloom barato): só as partes claras, desfocadas e somadas. */
export function bloom(ctx, src, strength = 0.5, thr = 4) {
  const g = _gl.getContext('2d');
  g.globalCompositeOperation = 'copy';
  g.filter = `brightness(0.85) contrast(${thr}) blur(5px)`;
  g.drawImage(src, 0, 0, 480, 270);
  g.filter = 'none';
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  ctx.globalAlpha = strength;
  ctx.drawImage(_gl, 0, 0, W, H);
  ctx.restore();
}
let _noise = [], _vig = null, _scan = null;
export function initFx() {
  for (let k = 0; k < 6; k++) {
    const c = canvas(480, 270), x = c.getContext('2d'), d = x.createImageData(480, 270), r = rng(100 + k);
    for (let i = 0; i < d.data.length; i += 4) {
      const v = r() * 255;
      d.data[i] = d.data[i + 1] = d.data[i + 2] = v;
      d.data[i + 3] = 255;
    }
    x.putImageData(d, 0, 0);
    _noise.push(c);
  }
  _vig = canvas(W, H);
  const v = _vig.getContext('2d');
  const g = v.createRadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, W * 0.62);
  g.addColorStop(0, 'rgba(0,0,0,0)');
  g.addColorStop(1, 'rgba(0,0,0,0.65)');
  v.fillStyle = g;
  v.fillRect(0, 0, W, H);
  _scan = canvas(W, H);
  const s = _scan.getContext('2d');
  s.fillStyle = 'rgba(0,0,0,0.22)';
  for (let y = 0; y < H; y += 3) s.fillRect(0, y, W, 1);
}
export function finish(ctx, t, o = {}) {
  const frame = Math.floor(t * 30);
  ctx.save();
  ctx.globalAlpha = o.grain ?? 0.05;
  ctx.globalCompositeOperation = 'overlay';
  ctx.drawImage(_noise[frame % _noise.length], 0, 0, W, H);
  ctx.globalCompositeOperation = 'source-over';
  ctx.globalAlpha = o.vignette ?? 1;
  ctx.drawImage(_vig, 0, 0);
  if (o.scan) { ctx.globalAlpha = o.scan; ctx.drawImage(_scan, 0, 0); }
  ctx.restore();
}
/** Flash de cor. */
export function flash(ctx, t, t0, dur = 0.45, max = 1, color = '255,255,255') {
  const p = (t - t0) / dur;
  if (p < -0.12 || p > 1) return;
  const a = p < 0 ? (1 + p / 0.12) * max : (1 - easeOutCubic(p)) * max;
  ctx.fillStyle = `rgba(${color},${clamp(a)})`;
  ctx.fillRect(0, 0, W, H);
}
/** Fade para preto (0..1). */
export function fadeBlack(ctx, a) {
  if (a <= 0) return;
  ctx.fillStyle = `rgba(0,0,0,${clamp(a)})`;
  ctx.fillRect(0, 0, W, H);
}
/** Separação RGB + fatias (glitch). */
const _snap = canvas(W, H);
export function glitch(ctx, t, amount = 1, seed = 3) {
  if (amount <= 0) return;
  const s = _snap.getContext('2d');
  s.globalCompositeOperation = 'copy';
  s.drawImage(ctx.canvas, 0, 0);
  const r = rng(Math.floor(t * 30) * 31 + seed);
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  ctx.globalAlpha = 0.3 * amount;
  ctx.filter = 'sepia(1) saturate(8) hue-rotate(-50deg)';
  ctx.drawImage(_snap, 12 * amount, 0);
  ctx.filter = 'sepia(1) saturate(8) hue-rotate(150deg)';
  ctx.drawImage(_snap, -12 * amount, 0);
  ctx.restore();
  for (let i = 0; i < 6 * amount; i++) {
    const y = r() * H, h = 16 + r() * 90, dx = (r() - 0.5) * 140 * amount;
    ctx.drawImage(_snap, 0, y, W, h, dx, y, W, h);
  }
}
/** Tremida de câmera em pixels. */
export function shake(t, t0, dur = 0.35, amp = 16) {
  const p = (t - t0) / dur;
  if (p < 0 || p > 1) return [0, 0];
  const k = amp * (1 - p) * (1 - p);
  return [Math.sin(t * 91) * k, Math.cos(t * 77) * k];
}
