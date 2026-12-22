// Núcleo do motor: matemática, tempo, curvas, formas com sombra de anime (cel shading) e fontes.
import { createCanvas, Path2D, GlobalFonts, loadImage } from '@napi-rs/canvas';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export { createCanvas, Path2D, loadImage };
export const W = 1920,
  H = 1080;
export const TAU = Math.PI * 2;
export const RAD = Math.PI / 180;

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const FONTES = path.join(AQUI, '..', 'node_modules', '@fontsource');
for (const [arq, nome] of [
  ['titan-one/files/titan-one-latin-400-normal.woff2', 'Titan'],
  ['lilita-one/files/lilita-one-latin-400-normal.woff2', 'Lilita'],
  ['luckiest-guy/files/luckiest-guy-latin-400-normal.woff2', 'Luckiest'],
  ['bangers/files/bangers-latin-400-normal.woff2', 'Bangers'],
  ['anton/files/anton-latin-400-normal.woff2', 'Anton'],
  ['fredoka/files/fredoka-latin-600-normal.woff2', 'Fredoka'],
  ['vt323/files/vt323-latin-400-normal.woff2', 'VT323'],
]) {
  if (!GlobalFonts.registerFromPath(path.join(FONTES, arq), nome)) console.error('fonte não carregou:', arq);
}

// ------------------------------------------------------------------ números e tempo
export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const lerp = (a, b, t) => a + (b - a) * t;
export const inv = (a, b, x) => clamp((x - a) / (b - a));
export const smooth = (t) => {
  t = clamp(t);
  return t * t * (3 - 2 * t);
};
export const mix2 = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t)];

export const E = {
  lin: (t) => t,
  inQuad: (t) => t * t,
  outQuad: (t) => 1 - (1 - t) ** 2,
  io: (t) => (t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2),
  inCubic: (t) => t ** 3,
  outCubic: (t) => 1 - (1 - t) ** 3,
  ioCubic: (t) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2),
  inExpo: (t) => (t <= 0 ? 0 : 2 ** (10 * t - 10)),
  outExpo: (t) => (t >= 1 ? 1 : 1 - 2 ** (-10 * t)),
  ioExpo: (t) => (t <= 0 ? 0 : t >= 1 ? 1 : t < 0.5 ? 2 ** (20 * t - 10) / 2 : (2 - 2 ** (-20 * t + 10)) / 2),
  outBack: (t) => 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2,
  outBack2: (t) => 1 + 4 * (t - 1) ** 3 + 3 * (t - 1) ** 2,
  inBack: (t) => 2.70158 * t ** 3 - 1.70158 * t * t,
  ioBack: (t) => {
    const c = 2.5949;
    return t < 0.5 ? ((2 * t) ** 2 * ((c + 1) * 2 * t - c)) / 2 : ((2 * t - 2) ** 2 * ((c + 1) * (t * 2 - 2) + c) + 2) / 2;
  },
  outElastic: (t) => (t <= 0 ? 0 : t >= 1 ? 1 : 2 ** (-10 * t) * Math.sin((t * 10 - 0.75) * (TAU / 3)) + 1),
  outBounce: (t) => {
    const n = 7.5625,
      d = 2.75;
    if (t < 1 / d) return n * t * t;
    if (t < 2 / d) return n * (t -= 1.5 / d) * t + 0.75;
    if (t < 2.5 / d) return n * (t -= 2.25 / d) * t + 0.9375;
    return n * (t -= 2.625 / d) * t + 0.984375;
  },
  passo: (t) => (t >= 1 ? 1 : 0),
};
/** remapeia x de [a,b] para [c,d] com suavização */
export const map = (x, a, b, c, d, e = E.lin) => lerp(c, d, e(clamp((x - a) / (b - a))));
/** pulso 0→1→0 entre a e b */
export const pulso = (x, a, b) => (x <= a || x >= b ? 0 : Math.sin(((x - a) / (b - a)) * Math.PI));
/** mola que chega em 1 com balanço */
export const mola = (t, freq = 3, amort = 5) => (t <= 0 ? 0 : 1 - Math.exp(-amort * t) * Math.cos(TAU * freq * t));
/** segura o tempo em "passos" (animar em 2s/3s como no anime) */
export const passos = (t, fps) => Math.floor(t * fps + 1e-6) / fps;

/** mistura números, listas e objetos (poses) */
export function misturar(a, b, k) {
  if (typeof a === 'number' && typeof b === 'number') return a + (b - a) * k;
  if (Array.isArray(a) && Array.isArray(b)) return a.map((v, i) => (i < b.length ? misturar(v, b[i], k) : v));
  if (a && b && typeof a === 'object' && typeof b === 'object' && !Array.isArray(a) && !Array.isArray(b)) {
    const o = {};
    for (const c of new Set([...Object.keys(a), ...Object.keys(b)])) {
      o[c] = c in a ? (c in b ? misturar(a[c], b[c], k) : a[c]) : b[c];
    }
    return o;
  }
  return k < 0.5 ? (a ?? b) : (b ?? a);
}
/** quadros-chave: K(t, [[tempo, valor, suavização de chegada], ...]) */
export function K(t, chaves) {
  if (t <= chaves[0][0]) return chaves[0][1];
  for (let i = 1; i < chaves.length; i++) {
    const [t1, v1, e = E.io] = chaves[i];
    if (t < t1) {
      const [t0, v0] = chaves[i - 1];
      return misturar(v0, v1, e((t - t0) / (t1 - t0)));
    }
  }
  return chaves[chaves.length - 1][1];
}

// ------------------------------------------------------------------ acaso controlado
export function rng(seed) {
  let a = (seed * 2654435761) >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export function hash(n) {
  let x = Math.imul((n | 0) ^ 0x9e3779b9, 0x85ebca6b);
  x ^= x >>> 13;
  x = Math.imul(x, 0xc2b2ae35);
  x ^= x >>> 16;
  return (x >>> 0) / 4294967296;
}
/** ruído suave 1D em [-1,1] */
export function ruido(x, s = 0) {
  const i = Math.floor(x),
    f = x - i,
    u = f * f * f * (f * (f * 6 - 15) + 10);
  return lerp(hash(i + s * 7919), hash(i + 1 + s * 7919), u) * 2 - 1;
}
export const ruido2 = (x, s = 0) => ruido(x, s) * 0.65 + ruido(x * 2.17 + 13.7, s + 31) * 0.35;
/** tremida de câmera: devolve [dx, dy, giro] */
export const tremor = (t, amp, freq = 18, s = 0) => [
  ruido2(t * freq, s + 1) * amp,
  ruido2(t * freq, s + 2) * amp,
  ruido2(t * freq * 0.7, s + 3) * amp * 0.0006,
];

// ------------------------------------------------------------------ cores
export function hex(c) {
  if (Array.isArray(c)) return c;
  if (c[0] === 'r')
    return c
      .slice(c.indexOf('(') + 1)
      .split(',')
      .slice(0, 3)
      .map(parseFloat);
  let h = c.replace('#', '');
  if (h.length === 3)
    h = h
      .split('')
      .map((x) => x + x)
      .join('');
  return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
}
export const rgb = (c, a = 1) => {
  const [r, g, b] = hex(c);
  return a >= 1 ? `rgb(${r | 0},${g | 0},${b | 0})` : `rgba(${r | 0},${g | 0},${b | 0},${a})`;
};
export const misc = (a, b, t) => {
  const x = hex(a),
    y = hex(b);
  return [lerp(x[0], y[0], t), lerp(x[1], y[1], t), lerp(x[2], y[2], t)];
};
export const mc = (a, b, t) => rgb(misc(a, b, t));
/** escurece puxando pro roxo (sombra de anime) */
export const sombraDe = (c, k = 0.36) => {
  const [r, g, b] = hex(c);
  return rgb([lerp(r, r * 0.35 + 20, k * 1.35), lerp(g, g * 0.25 + 6, k * 1.35), lerp(b, b * 0.5 + 46, k * 1.2)]);
};
export const luzDe = (c, k = 0.35) => mc(c, '#ffffff', k);
export function hsl(h, s, l) {
  h = ((h % 360) + 360) % 360;
  s /= 100;
  l /= 100;
  const f = (n) => {
    const k = (n + h / 30) % 12;
    return l - s * Math.min(l, 1 - l) * Math.max(-1, Math.min(k - 3, 9 - k, 1));
  };
  return [f(0) * 255, f(8) * 255, f(4) * 255];
}

// ------------------------------------------------------------------ caminhos
/** curva suave por pontos; ponto [x,y,1] vira quina */
export function suave(p, fechado = true, k = 1 / 6, alvo = null) {
  const c = alvo ?? new Path2D();
  const n = p.length;
  if (n < 2) return c;
  const at = (i) => (fechado ? p[(i + n) % n] : p[clamp(i, 0, n - 1)]);
  c.moveTo(p[0][0], p[0][1]);
  for (let i = 0; i < (fechado ? n : n - 1); i++) {
    const a = at(i - 1),
      b = at(i),
      d = at(i + 1),
      e = at(i + 2);
    const kb = b[2] ? 0 : k,
      kd = d[2] ? 0 : k;
    c.bezierCurveTo(b[0] + (d[0] - a[0]) * kb, b[1] + (d[1] - a[1]) * kb, d[0] - (e[0] - b[0]) * kd, d[1] - (e[1] - b[1]) * kd, d[0], d[1]);
  }
  if (fechado) c.closePath();
  return c;
}
export function poli(p, fechado = true) {
  const c = new Path2D();
  p.forEach((q, i) => (i ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1])));
  if (fechado) c.closePath();
  return c;
}
export function circ(x, y, r, ry = r, rot = 0) {
  const c = new Path2D();
  c.ellipse(x, y, Math.abs(r), Math.abs(ry), rot, 0, TAU);
  return c;
}
/** polígono com cantos arredondados */
export function arred(p, r) {
  const n = p.length,
    c = new Path2D();
  const rr = (i) => (Array.isArray(r) ? r[i % r.length] : r);
  const m = [(p[0][0] + p[n - 1][0]) / 2, (p[0][1] + p[n - 1][1]) / 2];
  c.moveTo(m[0], m[1]);
  for (let i = 0; i < n; i++) {
    const a = p[i],
      b = p[(i + 1) % n];
    const mb = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    const prev = p[(i - 1 + n) % n];
    const lim = Math.min(Math.hypot(a[0] - prev[0], a[1] - prev[1]), Math.hypot(b[0] - a[0], b[1] - a[1])) / 2;
    c.arcTo(a[0], a[1], mb[0], mb[1], Math.max(0.01, Math.min(rr(i), lim * 0.98)));
  }
  c.closePath();
  return c;
}
/** casco convexo */
export function casco(p) {
  const s = p.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo = [],
    up = [];
  for (const q of s) {
    while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop();
    lo.push(q);
  }
  for (let i = s.length - 1; i >= 0; i--) {
    const q = s[i];
    while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], q) <= 0) up.pop();
    up.push(q);
  }
  lo.pop();
  up.pop();
  return lo.concat(up);
}
/** casco convexo reamostrado e suavizado (corpos redondos sem facetas) */
export function cascoSuave(p, n = 44) {
  const h = casco(p),
    m = h.length,
    ac = [0];
  for (let i = 0; i < m; i++) {
    const a = h[i],
      b = h[(i + 1) % m];
    ac.push(ac[i] + Math.hypot(b[0] - a[0], b[1] - a[1]));
  }
  const tot = ac[m],
    r = [];
  for (let i = 0, j = 0; i < n; i++) {
    const d = (i / n) * tot;
    while (ac[j + 1] < d) j++;
    const f = (d - ac[j]) / Math.max(1e-6, ac[j + 1] - ac[j]),
      a = h[j % m],
      b = h[(j + 1) % m];
    r.push([lerp(a[0], b[0], f), lerp(a[1], b[1], f)]);
  }
  // uma passada de média tira as quinas do polígono
  const q = r.map((a, i) => {
    const b = r[(i + n - 1) % n],
      c = r[(i + 1) % n];
    return [a[0] * 0.5 + (b[0] + c[0]) * 0.25, a[1] * 0.5 + (b[1] + c[1]) * 0.25];
  });
  return suave(q);
}
/** pontos de uma curva suave aberta (Catmull-Rom) */
export function amostrar(p, n = 16) {
  const r = [],
    m = p.length - 1;
  for (let i = 0; i <= n; i++) {
    const u = (i / n) * m,
      j = Math.min(m - 1, Math.floor(u)),
      f = u - j;
    const a = p[Math.max(0, j - 1)],
      b = p[j],
      c = p[j + 1],
      d = p[Math.min(m, j + 2)];
    r.push(
      b.map(
        (_, q) =>
          0.5 * (2 * b[q] + (c[q] - a[q]) * f + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * f * f + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * f ** 3),
      ),
    );
  }
  return r;
}
/** tubo (membro) por uma linha central com raio variável: cada ponto é [x, y, raio] */
export function tubo(c, { ini = 'redondo', fim = 'redondo' } = {}) {
  const n = c.length,
    L = [],
    R = [];
  const dirs = [];
  for (let i = 0; i < n; i++) {
    const a = c[Math.max(0, i - 1)],
      b = c[Math.min(n - 1, i + 1)];
    let dx = b[0] - a[0],
      dy = b[1] - a[1];
    const l = Math.hypot(dx, dy);
    if (l < 1e-4) {
      dx = dirs.length ? dirs[dirs.length - 1][0] : 0;
      dy = dirs.length ? dirs[dirs.length - 1][1] : 1;
    } else {
      dx /= l;
      dy /= l;
    }
    dirs.push([dx, dy]);
    L.push([c[i][0] - dy * c[i][2], c[i][1] + dx * c[i][2]]);
    R.push([c[i][0] + dy * c[i][2], c[i][1] - dx * c[i][2]]);
  }
  const pa = new Path2D();
  pa.moveTo(L[0][0], L[0][1]);
  for (let i = 1; i < n; i++) pa.lineTo(L[i][0], L[i][1]);
  const e = c[n - 1],
    de = dirs[n - 1],
    ae = Math.atan2(de[1], de[0]);
  if (fim === 'redondo') pa.arc(e[0], e[1], e[2], ae + Math.PI / 2, ae - Math.PI / 2, true);
  else pa.lineTo(R[n - 1][0], R[n - 1][1]);
  for (let i = n - 2; i >= 0; i--) pa.lineTo(R[i][0], R[i][1]);
  const s = c[0],
    ds = dirs[0],
    as = Math.atan2(ds[1], ds[0]);
  if (ini === 'redondo') pa.arc(s[0], s[1], s[2], as - Math.PI / 2, as + Math.PI / 2, true);
  pa.closePath();
  return pa;
}
/** traço de pincel: linha que afina nas pontas */
export function pincel(pontos, larg, n = 14, perfil = (u) => Math.sin(Math.PI * clamp(u * 0.92 + 0.04)) ** 0.6) {
  const a = amostrar(
    pontos.map((p) => [p[0], p[1]]),
    n,
  );
  return tubo(a.map((p, i) => [p[0], p[1], Math.max(0.15, (larg / 2) * perfil(i / n))]));
}
export function estrela(x, y, r1, r2, n, rot = 0) {
  const p = [];
  for (let i = 0; i < n * 2; i++) {
    const a = rot + (i * Math.PI) / n,
      r = i % 2 ? r2 : r1;
    p.push([x + Math.cos(a) * r, y + Math.sin(a) * r]);
  }
  return poli(p);
}

// ------------------------------------------------------------------ desenhar formas
export const TINTA = '#150b1c';
/**
 * Preenche com sombra de anime: a sombra aparece do lado oposto à luz.
 * o = {cor, som, luz:[dx,dy], brilho, lw, tinta}
 */
export function forma(g, c, o) {
  const { cor, som, luz = [-6, -7], brilho, brilhoD = 0.55, lw = 0, tinta = TINTA } = o;
  if (som) {
    g.fillStyle = som;
    g.fill(c);
    g.save();
    g.clip(c);
    g.translate(luz[0], luz[1]);
    g.fillStyle = cor;
    g.fill(c);
    if (brilho) {
      // faixa de brilho do lado da luz
      g.fillStyle = brilho;
      g.fill(c);
      g.translate(-luz[0] * (1 + brilhoD), -luz[1] * (1 + brilhoD));
      g.fillStyle = cor;
      g.fill(c);
      g.translate(luz[0] * (1 + brilhoD), luz[1] * (1 + brilhoD));
      // recoloca a sombra (o preenchimento acima pode ter coberto)
      g.translate(-luz[0], -luz[1]);
      const m = new Path2D();
      m.rect(-5000, -5000, 10000, 10000);
      m.addPath(c, { a: 1, b: 0, c: 0, d: 1, e: luz[0], f: luz[1] });
      g.fillStyle = som;
      g.fill(m, 'evenodd');
    }
    g.restore();
  } else if (cor) {
    g.fillStyle = cor;
    g.fill(c);
  }
  if (lw > 0) traco(g, c, lw, tinta);
}
export function traco(g, c, lw, tinta = TINTA, cap = 'round') {
  g.lineWidth = lw;
  g.strokeStyle = tinta;
  g.lineJoin = 'round';
  g.lineCap = cap;
  g.stroke(c);
}
/** junta de bolas com um contorno só (nuvem, fumaça, espuma) */
export function bolas(g, cs, { cor, som, luz = [-0.18, -0.24], tinta, lw = 0, topo }) {
  if (lw > 0) {
    g.fillStyle = tinta;
    g.beginPath();
    for (const [x, y, r] of cs) {
      g.moveTo(x + r + lw, y);
      g.arc(x, y, r + lw, 0, TAU);
    }
    g.fill();
  }
  g.fillStyle = som ?? cor;
  g.beginPath();
  for (const [x, y, r] of cs) {
    g.moveTo(x + r, y);
    g.arc(x, y, r, 0, TAU);
  }
  g.fill();
  if (som) {
    g.fillStyle = cor;
    g.beginPath();
    for (const [x, y, r] of cs) {
      const q = r * 0.86;
      g.moveTo(x + r * luz[0] * 0.75 + q, y + r * luz[1] * 0.75);
      g.arc(x + r * luz[0] * 0.75, y + r * luz[1] * 0.75, q, 0, TAU);
    }
    g.fill();
  }
  if (topo) {
    g.fillStyle = topo;
    g.beginPath();
    for (const [x, y, r] of cs) {
      const q = r * 0.52;
      g.moveTo(x + r * luz[0] * 1.6 + q, y + r * luz[1] * 1.6);
      g.arc(x + r * luz[0] * 1.6, y + r * luz[1] * 1.6, q, 0, TAU);
    }
    g.fill();
  }
}

export function grad(g, x0, y0, x1, y1, st) {
  const q = g.createLinearGradient(x0, y0, x1, y1);
  st.forEach(([o, c]) => q.addColorStop(o, c));
  return q;
}
export function gradR(g, x, y, r0, r1, st) {
  const q = g.createRadialGradient(x, y, r0, x, y, r1);
  st.forEach(([o, c]) => q.addColorStop(o, c));
  return q;
}
export function com(g, f) {
  g.save();
  f();
  g.restore();
}

// ------------------------------------------------------------------ telas auxiliares
const _telas = new Map();
/** tela auxiliar reaproveitada (limpa a cada uso) */
export function tela(nome, w = W, h = H) {
  const id = `${nome}|${w}|${h}`;
  let c = _telas.get(id);
  if (!c) {
    c = createCanvas(w, h);
    _telas.set(id, c);
  }
  const g = c.getContext('2d');
  g.reset?.();
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.globalAlpha = 1;
  g.globalCompositeOperation = 'source-over';
  g.filter = 'none';
  g.clearRect(0, 0, w, h);
  return [c, g];
}
const _fixos = new Map();
/** pinta uma vez e guarda (cenário parado) */
export function fixo(nome, w, h, pintar) {
  let c = _fixos.get(nome);
  if (!c) {
    c = createCanvas(w, h);
    pintar(c.getContext('2d'), w, h);
    c.getContext('2d').getImageData(0, 0, 1, 1);
    _fixos.set(nome, c);
  }
  return c;
}

// ------------------------------------------------------------------ 3D
export const v3 = {
  add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]],
  sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  mul: (a, k) => [a[0] * k, a[1] * k, a[2] * k],
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  len: (a) => Math.hypot(a[0], a[1], a[2]),
  norm: (a) => {
    const l = Math.hypot(a[0], a[1], a[2]) || 1;
    return [a[0] / l, a[1] / l, a[2] / l];
  },
  lerp: (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)],
};
/** matrizes 3x3 em lista de linhas */
export const m3 = {
  id: () => [1, 0, 0, 0, 1, 0, 0, 0, 1],
  mul: (a, b) => {
    const r = [];
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) r.push(a[i * 3] * b[j] + a[i * 3 + 1] * b[3 + j] + a[i * 3 + 2] * b[6 + j]);
    return r;
  },
  ap: (m, p) => [m[0] * p[0] + m[1] * p[1] + m[2] * p[2], m[3] * p[0] + m[4] * p[1] + m[5] * p[2], m[6] * p[0] + m[7] * p[1] + m[8] * p[2]],
  /** gira em torno do eixo vertical: a frente (0,0,1) vai para (sen, 0, cos) */
  ry: (a) => {
    const c = Math.cos(a),
      s = Math.sin(a);
    return [c, 0, s, 0, 1, 0, -s, 0, c];
  },
  /** inclina o topo na direção de quem vê (y para baixo): câmera de cima = positivo */
  rx: (a) => {
    const c = Math.cos(a),
      s = Math.sin(a);
    return [1, 0, 0, 0, c, s, 0, -s, c];
  },
  rz: (a) => {
    const c = Math.cos(a),
      s = Math.sin(a);
    return [c, -s, 0, s, c, 0, 0, 0, 1];
  },
};
export const multi = (...ms) => ms.reduce((a, b) => m3.mul(a, b));

// ------------------------------------------------------------------ câmera 2D em camadas (multiplano)
/** cam = {x, y (deslocamento do centro), z (zoom), r (giro)}; prof 1 = plano dos personagens, <1 longe, >1 na frente */
export function plano(g, cam, prof, f) {
  g.save();
  g.translate(W / 2 + (cam.dx ?? 0), H / 2 + (cam.dy ?? 0));
  if (cam.r) g.rotate(cam.r);
  const z = Math.max(0.05, 1 + (cam.z - 1) * prof);
  g.scale(z, z);
  g.translate(-W / 2 - cam.x * prof, -H / 2 - cam.y * prof);
  f(g, z);
  g.restore();
}
