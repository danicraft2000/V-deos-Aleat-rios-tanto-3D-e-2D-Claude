// Efeitos de anime: linhas de velocidade, impacto, poeira, aura, raios, portal, glitch, brilho e textos.
import {
  W,
  H,
  TAU,
  Path2D,
  TINTA,
  clamp,
  lerp,
  smooth,
  rng,
  hash,
  ruido2,
  rgb,
  mc,
  E,
  poli,
  suave,
  bolas,
  grad,
  gradR,
  tela,
  fixo,
  com,
} from './nucleo.js';

// ------------------------------------------------------------------ linhas
/** linhas de foco: triângulos vindo das bordas para o centro */
export function linhasFoco(g, cx, cy, { r0 = 380, r1 = 1300, n = 90, cor = '#000', alfa = 1, sem = 1, larg = 1, var: va = 0.5 } = {}) {
  const r = rng(sem * 131 + 7);
  g.save();
  g.globalAlpha *= alfa;
  g.fillStyle = cor;
  g.beginPath();
  for (let i = 0; i < n; i++) {
    const a = ((i + r() * 0.9) / n) * TAU,
      l = (0.004 + r() * 0.016) * larg,
      q = r0 * (1 + (r() - 0.35) * va);
    g.moveTo(cx + Math.cos(a) * q, cy + Math.sin(a) * q);
    g.lineTo(cx + Math.cos(a - l) * r1, cy + Math.sin(a - l) * r1);
    g.lineTo(cx + Math.cos(a + l) * r1, cy + Math.sin(a + l) * r1);
    g.closePath();
  }
  g.fill();
  g.restore();
}
/** riscos paralelos passando (vento, velocidade) */
export function riscos(
  g,
  t,
  { ang = 0, n = 40, vel = 5200, cor = '#fff', alfa = 0.8, comp = [200, 700], larg = [1.5, 7], sem = 3, faixa = null } = {},
) {
  g.save();
  g.translate(W / 2, H / 2);
  g.rotate(ang);
  g.fillStyle = cor;
  const D = 1500,
    alt = faixa ?? 1150;
  for (let i = 0; i < n; i++) {
    const l = lerp(comp[0], comp[1], hash(i * 5 + sem)),
      v = vel * (0.6 + hash(i * 5 + sem + 1) * 0.8),
      y = (hash(i * 5 + sem + 2) - 0.5) * alt * 2,
      w = lerp(larg[0], larg[1], hash(i * 5 + sem + 3) ** 2.2);
    const per = 2 * D + l,
      x = D - ((t * v + hash(i * 5 + sem + 4) * per) % per);
    g.globalAlpha = alfa * (0.35 + 0.65 * hash(i * 5 + sem + 6));
    g.beginPath();
    g.moveTo(x, y);
    g.lineTo(x + l * 0.3, y - w / 2);
    g.lineTo(x + l, y);
    g.lineTo(x + l * 0.3, y + w / 2);
    g.closePath();
    g.fill();
  }
  g.restore();
}
/** fundo de velocidade: faixas borradas correndo (clássico de golpe de anime) */
export function fundoVel(g, t, { ang = 0, cores = ['#102a8a', '#1c58d8', '#46a8ff', '#c9f1ff'], vel = 5200, sem = 1, n = 60 } = {}) {
  g.save();
  g.fillStyle = cores[0];
  g.fillRect(0, 0, W, H);
  g.translate(W / 2, H / 2);
  g.rotate(ang);
  const D = 1250;
  for (let i = 0; i < n; i++) {
    const c = cores[1 + Math.floor(hash(i * 9 + sem) * (cores.length - 1))],
      y = (hash(i * 9 + sem + 1) - 0.5) * 2400,
      h = 4 + hash(i * 9 + sem + 2) ** 2 * 74,
      l = 700 + hash(i * 9 + sem + 3) * 2200,
      v = vel * (0.7 + hash(i * 9 + sem + 4) * 0.9);
    const per = 2 * D + l,
      x = D - ((t * v + hash(i * 9 + sem + 5) * per) % per);
    g.globalAlpha = 0.3 + 0.6 * hash(i * 9 + sem + 6);
    const q = g.createLinearGradient(x, 0, x + l, 0);
    q.addColorStop(0, rgb(c, 0));
    q.addColorStop(0.15, c);
    q.addColorStop(0.7, c);
    q.addColorStop(1, rgb(c, 0));
    g.fillStyle = q;
    g.fillRect(x, y, l, h);
  }
  g.restore();
}
/** raios suaves girando (por cima do céu) */
export function raiosLeves(g, cx, cy, giro, cor, n = 14, r = 2300) {
  g.fillStyle = cor;
  g.beginPath();
  for (let i = 0; i < n; i++) {
    const a = (i / n) * TAU + giro,
      d = TAU / n / 2;
    g.moveTo(cx, cy);
    g.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r);
    g.lineTo(cx + Math.cos(a + d) * r, cy + Math.sin(a + d) * r);
    g.closePath();
  }
  g.fill();
}
/** raios de sol girando (sunburst) */
export function raiosSol(g, cx, cy, n, giro, c1, c2, r = 2300) {
  g.fillStyle = c1;
  g.fillRect(-200, -200, W + 400, H + 400);
  g.fillStyle = c2;
  g.beginPath();
  for (let i = 0; i < n; i++) {
    const a = (i / n) * TAU + giro,
      d = TAU / n / 2;
    g.moveTo(cx, cy);
    g.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r);
    g.lineTo(cx + Math.cos(a + d) * r, cy + Math.sin(a + d) * r);
    g.closePath();
  }
  g.fill();
}

// ------------------------------------------------------------------ impactos
/** estrela de impacto (k: 0..1) */
export function estrelaImpacto(g, x, y, r, k, { sem = 1, n = 13, cores = ['#fff', '#ffe95a', '#ff8a1c'], tinta = TINTA, lw = 6, ang = 0 } = {}) {
  if (k <= 0 || k >= 1) return;
  const some = clamp((k - 0.55) / 0.45),
    e = E.outExpo(clamp(k * 1.6)) * (1 + 0.18 * some),
    q = rng(sem * 97 + 3);
  const forma = (R, f) => {
    const p = [];
    for (let i = 0; i < n * 2; i++) {
      const a = ang + (i / (n * 2)) * TAU,
        rr = i % 2 ? R * f * (0.8 + q() * 0.3) : R * (0.72 + q() * 0.55);
      p.push([x + Math.cos(a) * rr, y + Math.sin(a) * rr]);
    }
    return poli(p);
  };
  g.save();
  let furo = null;
  if (some > 0) {
    // o miolo abre em estrela e sobram só as pontas, voando para fora
    const R = r * 2.4 * some,
      p = [];
    for (let i = 0; i < n * 2; i++) {
      const a = ang + (i / (n * 2)) * TAU,
        rr = R * (i % 2 ? 1 : 0.62);
      p.push([x + Math.cos(a) * rr, y + Math.sin(a) * rr]);
    }
    furo = poli(p);
    const fora = poli(p);
    fora.rect(x - r * 3, y - r * 3, r * 6, r * 6);
    g.clip(fora, 'evenodd');
  }
  const a = forma(r * e * 1.12, 0.52);
  g.lineWidth = lw;
  g.strokeStyle = tinta;
  g.lineJoin = 'miter';
  if (lw) g.stroke(a);
  g.fillStyle = cores[2];
  g.fill(a);
  g.fillStyle = cores[1];
  g.fill(forma(r * e * 0.88, 0.5));
  g.fillStyle = cores[0];
  g.fill(forma(r * e * 0.64, 0.48));
  if (furo && lw) {
    g.clip(a);
    g.stroke(furo);
  }
  g.restore();
}
/** onda de choque em anel */
export function onda(g, x, y, r, esp, { cor = '#fff', alfa = 1, achat = 1, rot = 0 } = {}) {
  if (alfa <= 0 || r <= 0) return;
  g.save();
  g.translate(x, y);
  g.rotate(rot);
  g.scale(1, achat);
  g.globalAlpha *= alfa;
  g.strokeStyle = cor;
  g.lineWidth = Math.max(0.5, esp);
  g.beginPath();
  g.arc(0, 0, r, 0, TAU);
  g.stroke();
  g.restore();
}
/** poeira/fumaça de cartoon: k 0..1 */
export function poeira(
  g,
  x,
  y,
  k,
  { n = 9, r = 60, esp = 160, sobe = 60, ang0 = Math.PI, ang1 = TAU, cor = '#fff3e0', som = '#d9b7a8', tinta = '#5a3550', lw = 4, sem = 1 } = {},
) {
  if (k <= 0 || k >= 1) return;
  const q = rng(sem * 53 + 11),
    cs = [];
  for (let i = 0; i < n; i++) {
    const a = lerp(ang0, ang1, (i + q() * 0.8) / n),
      v = 0.45 + q() * 0.75,
      at = q() * 0.12,
      u = clamp((k - at) / (1 - at)),
      d = esp * v * E.outCubic(u);
    const rr = r * (0.5 + q() * 0.7) * Math.sin(Math.PI * clamp(u ** 0.55)) ** 0.8;
    if (rr > 1) cs.push([x + Math.cos(a) * d, y + Math.sin(a) * d * 0.6 - sobe * u * v, rr]);
  }
  bolas(g, cs, { cor, som, tinta, lw });
}
export function faiscas(
  g,
  x,
  y,
  k,
  { n = 16, v = 420, cor = '#fff6b0', cor2 = '#ff9a2e', lw = 6, sem = 1, grav = 260, ang0 = 0, ang1 = TAU, comp = 0.16 } = {},
) {
  if (k <= 0 || k >= 1) return;
  const q = rng(sem * 71 + 5);
  g.save();
  g.lineCap = 'round';
  for (let i = 0; i < n; i++) {
    const a = lerp(ang0, ang1, q()),
      s = v * (0.35 + q() * 0.9),
      p = (u) => {
        const w = E.outQuad(clamp(u));
        return [x + Math.cos(a) * s * w, y + Math.sin(a) * s * w + grav * u * u];
      };
    const a0 = p(k),
      a1 = p(Math.max(0, k - comp));
    g.globalAlpha = 1 - k ** 3;
    g.strokeStyle = q() < 0.5 ? cor : cor2;
    g.lineWidth = lw * (1 - k) * (0.4 + q() * 0.8) + 0.6;
    g.beginPath();
    g.moveTo(a1[0], a1[1]);
    g.lineTo(a0[0], a0[1]);
    g.stroke();
  }
  g.restore();
}
/** brilho de estrela (lens glint) */
export function brilho(g, x, y, r, k, { cor = '#ffffff', cor2 = '#8fe8ff', rot = 0 } = {}) {
  if (k <= 0) return;
  g.save();
  g.translate(x, y);
  g.rotate(rot);
  g.globalCompositeOperation = 'lighter';
  g.fillStyle = gradR(g, 0, 0, 0, r * 0.6 * k, [
    [0, rgb(cor, 0.9)],
    [0.3, rgb(cor2, 0.35)],
    [1, rgb(cor2, 0)],
  ]);
  g.fillRect(-r, -r, 2 * r, 2 * r);
  g.fillStyle = cor;
  for (const [a, l, w] of [
    [0, 1, 0.045],
    [Math.PI / 2, 1, 0.045],
    [Math.PI / 4, 0.42, 0.04],
    [-Math.PI / 4, 0.42, 0.04],
  ]) {
    g.save();
    g.rotate(a);
    const L = r * l * k,
      q = r * w * k;
    g.beginPath();
    g.moveTo(-L, 0);
    g.quadraticCurveTo(0, -q * 0.6, L, 0);
    g.quadraticCurveTo(0, q * 0.6, -L, 0);
    g.fill();
    g.restore();
  }
  g.restore();
}
/** relâmpago em ziguezague */
export function raio(g, x0, y0, x1, y1, { sem = 1, amp = 60, lw = 7, cor = '#ffffff', brilhoCor = '#58c8ff', ramos = 2, alfa = 1 } = {}) {
  const gera = (a, b, am, s, prof) => {
    let p = [a, b];
    for (let i = 0; i < prof; i++) {
      const n = [p[0]];
      for (let j = 0; j < p.length - 1; j++) {
        const u = p[j],
          v = p[j + 1],
          dx = v[0] - u[0],
          dy = v[1] - u[1],
          l = Math.hypot(dx, dy) || 1,
          d = (hash(s * 1000 + i * 100 + j) - 0.5) * 2 * am;
        n.push([(u[0] + v[0]) / 2 - (dy / l) * d, (u[1] + v[1]) / 2 + (dx / l) * d], v);
      }
      p = n;
      am *= 0.52;
    }
    return p;
  };
  const pr = gera([x0, y0], [x1, y1], amp, sem, 5),
    L = [[pr, 1]];
  for (let i = 0; i < ramos; i++) {
    const j = Math.floor(pr.length * (0.25 + 0.5 * hash(sem * 31 + i))),
      p = pr[j],
      a = Math.atan2(y1 - y0, x1 - x0) + (hash(sem * 37 + i) - 0.5) * 1.8,
      d = Math.hypot(x1 - x0, y1 - y0) * (0.2 + 0.25 * hash(sem * 41 + i));
    L.push([gera(p, [p[0] + Math.cos(a) * d, p[1] + Math.sin(a) * d], amp * 0.5, sem + 50 + i, 4), 0.55]);
  }
  g.save();
  g.globalAlpha *= alfa;
  g.lineJoin = 'round';
  g.lineCap = 'round';
  for (const [w, c, al] of [
    [5.5, brilhoCor, 0.16],
    [3, brilhoCor, 0.4],
    [1, cor, 1],
  ])
    for (const [p, e] of L) {
      g.globalAlpha = alfa * al;
      g.strokeStyle = c;
      g.lineWidth = lw * w * e;
      g.beginPath();
      p.forEach((q, i) => (i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])));
      g.stroke();
    }
  g.restore();
}
/** aura de poder: labareda de anime em volta do personagem (x,y = pés; w,h = tamanho) */
export function aura(g, x, y, w, h, t, { cores = ['#1257ff', '#2fc4ff', '#dcfbff'], k = 1, sem = 1, alfa = 0.8, n = 6, vel = 1.7 } = {}) {
  if (k <= 0) return;
  g.save();
  g.translate(x, y);
  g.scale(lerp(0.6, 1, k), k);
  g.save();
  g.globalCompositeOperation = 'lighter';
  g.scale(1, h / w);
  g.fillStyle = gradR(g, 0, -w * 0.46, 0, w * 1.05, [
    [0, rgb(cores[1], 0.75 * alfa)],
    [0.45, rgb(cores[0], 0.4 * alfa)],
    [1, rgb(cores[0], 0)],
  ]);
  g.fillRect(-w * 1.2, -w * 1.7, w * 2.4, w * 2.6);
  g.restore();
  g.globalAlpha *= alfa;
  cores.forEach((c, j) => {
    const e = 1 - j * 0.17,
      rx = w * 0.46 * e,
      ry = h * 0.44 * e,
      cy = -h * 0.42 + j * h * 0.02;
    const C = (s, u, m = 1) => {
      const a = lerp(0.5, -0.5, u) * Math.PI;
      return [s * Math.cos(a) * rx * m, cy + Math.sin(a) * ry * m];
    };
    // cada lado é uma fila de línguas subindo
    const lado = (s) => {
      const v = t * vel + hash(sem * 9 + j * 5 + (s > 0 ? 1 : 0)),
        fl = Math.floor(v),
        fr = v - fl,
        r = [];
      for (let i = 0; i < n; i++) {
        const u = (i + fr) / n,
          id = i - fl,
          q = hash(id * 13 + j * 7 + (s > 0 ? 500 : 0) + sem * 31),
          L = h * (0.05 + 0.3 * u ** 1.15) * (0.65 + 0.75 * q) * smooth(u / 0.2);
        const b = C(s, u),
          v0 = C(s, Math.max(0.01, u - 0.55 / n), 0.95),
          tip = [b[0] * lerp(1.12, 0.75, u) + s * L * 0.12 + Math.sin(t * 11 + id * 2) * w * 0.012, b[1] - L];
        r.push({ v0, tip });
      }
      return r;
    };
    const D = lado(1),
      Es = lado(-1),
      p = new Path2D(),
      topo = [Math.sin(t * 7 + j) * w * 0.03, cy - ry * 0.98];
    p.moveTo(0, cy + ry);
    const sobe = (l, s) => {
      l.forEach((q, i) => {
        const nx = l[i + 1]?.v0 ?? topo;
        p.quadraticCurveTo(q.v0[0] + s * w * 0.02, q.v0[1] + h * 0.02, q.v0[0], q.v0[1]);
        p.quadraticCurveTo(q.v0[0] + s * w * 0.09, lerp(q.v0[1], q.tip[1], 0.45), q.tip[0], q.tip[1]);
        p.quadraticCurveTo(lerp(q.tip[0], nx[0], 0.55) + s * w * 0.012, lerp(q.tip[1], nx[1], 0.35), nx[0], nx[1]);
      });
    };
    sobe(D, 1);
    // desce pelo outro lado (mesmas curvas ao contrário)
    for (let i = Es.length - 1; i >= 0; i--) {
      const q = Es[i],
        nx = Es[i + 1]?.v0 ?? topo;
      p.quadraticCurveTo(lerp(q.tip[0], nx[0], 0.55) - w * 0.012, lerp(q.tip[1], nx[1], 0.35), q.tip[0], q.tip[1]);
      p.quadraticCurveTo(q.v0[0] - w * 0.09, lerp(q.v0[1], q.tip[1], 0.45), q.v0[0], q.v0[1]);
    }
    p.closePath();
    g.fillStyle = c;
    g.fill(p);
  });
  g.restore();
}
/** partículas subindo (energia) */
export function particulas(g, x, y, w, h, t, { n = 26, cor = '#9ff6ff', r = 7, vel = 0.9, sem = 1, quad = false } = {}) {
  g.save();
  g.fillStyle = cor;
  for (let i = 0; i < n; i++) {
    const u = (t * vel * (0.6 + hash(i * 3 + sem) * 0.8) + hash(i * 3 + sem + 1)) % 1,
      px = x + (hash(i * 3 + sem + 2) - 0.5) * w + Math.sin(t * 3 + i) * 12,
      py = y - u * h,
      q = r * (0.3 + hash(i * 7 + sem)) * Math.sin(Math.PI * u);
    if (quad) g.fillRect(px - q, py - q, q * 2, q * 2);
    else {
      g.beginPath();
      g.arc(px, py, q, 0, TAU);
      g.fill();
    }
  }
  g.restore();
}

// ------------------------------------------------------------------ portal (cores do desenho: azul, amarelo, azul forte, vermelho e roxo)
export function portal(g, x, y, R, t, { achat = 1, rot = 0, alfa = 1, forca = 1 } = {}) {
  if (R <= 2) return;
  g.save();
  g.translate(x, y);
  g.rotate(rot);
  g.scale(achat, 1);
  g.globalAlpha *= alfa;
  // clarão de fora
  g.save();
  g.globalCompositeOperation = 'lighter';
  g.fillStyle = gradR(g, 0, 0, R * 0.8, R * 1.5, [
    [0, 'rgba(90,150,255,.65)'],
    [1, 'rgba(60,80,255,0)'],
  ]);
  g.fillRect(-R * 1.6, -R * 1.6, R * 3.2, R * 3.2);
  g.restore();
  const disco = (r, c) => {
    g.fillStyle = c;
    g.beginPath();
    g.arc(0, 0, r, 0, TAU);
    g.fill();
  };
  // borda viva
  const borda = (r, am, s, c) => {
    const p = [];
    for (let i = 0; i < 40; i++) {
      const a = (i / 40) * TAU;
      p.push([Math.cos(a) * r * (1 + am * ruido2(i * 0.9 + t * 3, s)), Math.sin(a) * r * (1 + am * ruido2(i * 0.9 + t * 3, s))]);
    }
    g.fillStyle = c;
    g.fill(suave(p));
  };
  borda(R * 1.035, 0.03, 1, '#0b0820');
  borda(R, 0.018, 2, '#4E72C6');
  // textura girando
  g.save();
  g.beginPath();
  g.arc(0, 0, R, 0, TAU);
  g.clip();
  const espiral = (n, r0, r1, cor, al, v, tor, lar, s) => {
    g.globalAlpha = alfa * al;
    g.fillStyle = cor;
    for (let i = 0; i < n; i++) {
      const a0 = (i / n) * TAU + t * v + hash(i + s) * 0.5;
      g.beginPath();
      for (let j = 0; j <= 10; j++) {
        const u = j / 10,
          r = lerp(r0, r1, u),
          a = a0 + tor * (1 - u);
        g.lineTo(Math.cos(a) * r, Math.sin(a) * r);
      }
      for (let j = 10; j >= 0; j--) {
        const u = j / 10,
          r = lerp(r0, r1, u),
          a = a0 + tor * (1 - u) + lar * u * (0.5 + hash(i * 3 + s));
        g.lineTo(Math.cos(a) * r, Math.sin(a) * r);
      }
      g.closePath();
      g.fill();
    }
    g.globalAlpha = alfa;
  };
  espiral(16, R * 0.7, R * 1.05, '#7f9be0', 0.55, -1.6 * forca, 1.1, 0.16, 3);
  const anel = (r, esp, c) => {
    g.lineWidth = esp;
    g.strokeStyle = c;
    g.beginPath();
    g.arc(0, 0, r, 0, TAU);
    g.stroke();
  };
  const w = (i) => 1 + 0.018 * Math.sin(t * 9 + i * 2);
  anel(R * 0.745 * w(1), R * 0.066, '#FDCE04');
  anel(R * 0.745 * w(1) - R * 0.045, R * 0.022, '#fff3a0');
  disco(R * 0.68, '#5d86dd');
  espiral(14, R * 0.3, R * 0.7, '#92b4ff', 0.6, -2.6 * forca, 1.5, 0.2, 9);
  anel(R * 0.49 * w(2), R * 0.058, '#0033FF');
  disco(R * 0.445, '#3f63d6');
  espiral(12, R * 0.15, R * 0.46, '#a77be8', 0.6, -3.8 * forca, 1.9, 0.26, 15);
  disco(R * 0.285, '#8A67A8');
  anel(R * 0.262 * w(3), R * 0.056, '#FD0003');
  espiral(9, 0, R * 0.235, '#e6b8ff', 0.65, -5.5 * forca, 2.6, 0.4, 21);
  g.fillStyle = gradR(g, 0, 0, 0, R * 0.24, [
    [0, 'rgba(255,255,255,1)'],
    [0.35, 'rgba(255,225,255,.75)'],
    [1, 'rgba(180,120,255,0)'],
  ]);
  g.fillRect(-R * 0.25, -R * 0.25, R * 0.5, R * 0.5);
  g.restore();
  g.lineWidth = 5;
  g.strokeStyle = '#0b0820';
  g.beginPath();
  g.arc(0, 0, R * 1.002, 0, TAU);
  g.stroke();
  g.restore();
}

// ------------------------------------------------------------------ nuvens e céu
/** nuvem fofa de anime em 3 tons */
export function nuvem(g, x, y, e, sem, { cor = '#ffffff', som = '#b9d6f7', topo = null, base = null, larg = 1, alfa = 1 } = {}) {
  const q = rng(sem * 29 + 3),
    n = 9 + Math.floor(q() * 6),
    cs = [];
  for (let i = 0; i < n; i++) {
    const u = (i + 0.5) / n - 0.5,
      h = Math.cos(u * Math.PI) ** 0.8;
    cs.push([x + u * 420 * e * larg + (q() - 0.5) * 40 * e, y - h * (60 + q() * 90) * e, (46 + h * 58 + q() * 26) * e]);
    cs.push([x + u * 480 * e * larg, y - 8 * e, (32 + h * 26) * e]);
  }
  g.save();
  g.globalAlpha *= alfa;
  g.beginPath();
  g.rect(-9999, -9999, 19998, 9999 + y + 26 * e);
  g.clip();
  g.fillStyle = som;
  g.beginPath();
  cs.forEach(([a, b, r]) => {
    g.moveTo(a + r, b);
    g.arc(a, b, r, 0, TAU);
  });
  g.fill();
  g.fillStyle = cor;
  g.beginPath();
  cs.forEach(([a, b, r]) => {
    const z = r * 0.9;
    g.moveTo(a - r * 0.16 + z, b - r * 0.2);
    g.arc(a - r * 0.16, b - r * 0.2, z, 0, TAU);
  });
  g.fill();
  if (topo) {
    g.fillStyle = topo;
    g.beginPath();
    cs.forEach(([a, b, r]) => {
      const z = r * 0.55;
      g.moveTo(a - r * 0.3 + z, b - r * 0.42);
      g.arc(a - r * 0.3, b - r * 0.42, z, 0, TAU);
    });
    g.fill();
  }
  if (base) {
    g.fillStyle = grad(g, 0, y - 60 * e, 0, y + 26 * e, [
      [0, rgb(base, 0)],
      [1, base],
    ]);
    g.beginPath();
    cs.forEach(([a, b, r]) => {
      g.moveTo(a + r, b);
      g.arc(a, b, r, 0, TAU);
    });
    g.fill();
  }
  g.restore();
}
/** céu do Fall Guys guardado em tela fixa */
export function ceu(nome, cores, { nuvens = [], sol = null, bruma = null, w = 2700, h = 1500 } = {}) {
  return fixo('ceu_' + nome, w, h, (g) => {
    g.fillStyle = grad(g, 0, 0, 0, h, cores);
    g.fillRect(0, 0, w, h);
    if (sol) {
      g.globalCompositeOperation = 'lighter';
      g.fillStyle = gradR(g, sol[0], sol[1], 0, sol[2], [
        [0, rgb(sol[3], 0.95)],
        [0.12, rgb(sol[3], 0.6)],
        [0.4, rgb(sol[3], 0.18)],
        [1, rgb(sol[3], 0)],
      ]);
      g.fillRect(0, 0, w, h);
      g.globalCompositeOperation = 'source-over';
    }
    nuvens.forEach((n, i) => {
      nuvem(g, ...n);
      if (bruma && (i === nuvens.length - 1 || nuvens[i + 1][1] - n[1] > 120)) {
        const y = n[1];
        g.fillStyle = grad(g, 0, y - 190, 0, y + 60, [
          [0, rgb(bruma, 0)],
          [0.75, rgb(bruma, 0.75)],
          [1, rgb(bruma, 0)],
        ]);
        g.fillRect(0, y - 190, w, 250);
      }
    });
  });
}
export function confete(
  g,
  t,
  {
    n = 90,
    sem = 1,
    vel = 260,
    cores = ['#ff3f9a', '#ffd23c', '#2ad4ff', '#59e04c', '#ff7a2f', '#9b5cff'],
    w = W,
    h = H,
    tam = 13,
    x = 0,
    y = 0,
  } = {},
) {
  g.save();
  for (let i = 0; i < n; i++) {
    const v = vel * (0.6 + hash(i * 4 + sem) * 0.8),
      py = ((hash(i * 4 + sem + 1) * (h + 100) + t * v) % (h + 100)) - 50,
      px = hash(i * 4 + sem + 2) * w + Math.sin(t * 2.2 + i) * 34,
      a = t * (3 + hash(i) * 5) + i,
      q = tam * (0.6 + hash(i * 4 + sem + 3) * 0.8);
    g.save();
    g.translate(x + px, y + py);
    g.rotate(a * 0.6);
    g.scale(1, Math.cos(a));
    g.fillStyle = cores[i % cores.length];
    g.fillRect(-q / 2, -q / 3, q, q * 0.66);
    g.restore();
  }
  g.restore();
}
/** luzes desfocadas */
export function bokeh(g, t, { n = 26, sem = 1, cores = ['#fff'], r = [14, 60], alfa = 0.16, vx = 14, vy = -10 } = {}) {
  g.save();
  g.globalCompositeOperation = 'lighter';
  for (let i = 0; i < n; i++) {
    const q = lerp(r[0], r[1], hash(i * 6 + sem)),
      x = ((((hash(i * 6 + sem + 1) * 2200 + t * vx * (0.4 + hash(i))) % 2200) + 2200) % 2200) - 140,
      y = ((((hash(i * 6 + sem + 2) * 1300 + t * vy * (0.4 + hash(i + 9))) % 1300) + 1300) % 1300) - 110;
    g.globalAlpha = alfa * (0.4 + 0.6 * Math.sin(t * 1.3 + i * 2) ** 2);
    g.fillStyle = cores[i % cores.length];
    g.beginPath();
    g.arc(x, y, q, 0, TAU);
    g.fill();
  }
  g.restore();
}

// ------------------------------------------------------------------ pós-produção (mexem na tela inteira)
export function vinheta(g, k = 0.5, cor = '#0a0018') {
  if (k <= 0) return;
  g.fillStyle = gradR(g, W / 2, H / 2, 480, 1180, [
    [0, rgb(cor, 0)],
    [1, rgb(cor, k)],
  ]);
  g.fillRect(0, 0, W, H);
}
export function bloom(g, canvas, k = 0.35, raioB = 9, corte = 0) {
  if (k <= 0) return;
  const w = W / 4,
    h = H / 4;
  const [a, ga] = tela('bloomA', w, h);
  ga.drawImage(canvas, 0, 0, w, h);
  if (corte > 0) {
    ga.globalCompositeOperation = 'multiply';
    ga.drawImage(canvas, 0, 0, w, h);
    if (corte > 1) ga.drawImage(canvas, 0, 0, w, h);
    ga.globalCompositeOperation = 'source-over';
  }
  const [b, gb] = tela('bloomB', w, h);
  gb.filter = `blur(${raioB}px)`;
  gb.drawImage(a, 0, 0);
  gb.filter = 'none';
  g.save();
  g.globalCompositeOperation = 'screen';
  g.globalAlpha = k;
  g.imageSmoothingEnabled = true;
  g.drawImage(b, 0, 0, W, H);
  g.restore();
}
/** separa as cores nas bordas */
export function aberracao(g, canvas, d, dy = 0) {
  if (Math.abs(d) < 0.3) return;
  const [c, gc] = tela('abA');
  gc.drawImage(canvas, 0, 0);
  const [r, gr] = tela('abB');
  const canal = (cor, dx, dyy) => {
    gr.globalCompositeOperation = 'copy';
    gr.drawImage(c, 0, 0);
    gr.globalCompositeOperation = 'multiply';
    gr.fillStyle = cor;
    gr.fillRect(0, 0, W, H);
    g.drawImage(r, dx, dyy, W, H);
  };
  g.save();
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.globalAlpha = 1;
  g.globalCompositeOperation = 'source-over';
  g.fillStyle = '#000';
  g.fillRect(0, 0, W, H);
  g.globalCompositeOperation = 'lighter';
  canal('#ff0000', -d, -dy);
  g.getImageData(0, 0, 1, 1);
  canal('#00ff00', 0, 0);
  g.getImageData(0, 0, 1, 1);
  canal('#0000ff', d, dy);
  g.restore();
}
/** glitch: faixas deslocadas + blocos (o rastro do hacker) */
export function glitch(g, canvas, k, sem, { cores = ['#ff2a6d', '#05f0ff', '#ff8903'], blocos = 1 } = {}) {
  if (k <= 0) return;
  const [c, gc] = tela('glA');
  gc.drawImage(canvas, 0, 0);
  const q = rng(sem * 17 + 1);
  g.save();
  g.setTransform(1, 0, 0, 1, 0, 0);
  const n = Math.floor(4 + 16 * k);
  for (let i = 0; i < n; i++) {
    const y = q() * H,
      h = 6 + q() * 90 * k,
      dx = (q() - 0.5) * 420 * k;
    g.drawImage(c, 0, y, W, h, dx, y, W, h);
  }
  for (let i = 0; i < 14 * k * blocos; i++) {
    g.globalAlpha = 0.35 + q() * 0.6;
    g.fillStyle = cores[Math.floor(q() * cores.length)];
    g.fillRect(q() * W, q() * H, 20 + q() * 260 * k, 4 + q() * 34 * k);
  }
  g.globalAlpha = 0.18 * k;
  g.fillStyle = '#000';
  for (let y = (sem * 3) % 6; y < H; y += 6) g.fillRect(0, y, W, 2);
  g.restore();
}
/** borrão de zoom a partir de um ponto */
export function zoomBorrado(g, canvas, cx, cy, k, n = 7) {
  if (k <= 0.002) return;
  const [c, gc] = tela('zbA');
  gc.drawImage(canvas, 0, 0);
  g.save();
  g.setTransform(1, 0, 0, 1, 0, 0);
  for (let i = 1; i <= n; i++) {
    const e = 1 + (k * i) / n;
    g.globalAlpha = 1 / (i + 1);
    g.drawImage(c, cx - cx * e, cy - cy * e, W * e, H * e);
  }
  g.restore();
}
/** quadro de impacto: reduz a cena a duas cores */
export function duasCores(g, claro, escuro, { corte = 118, inv = false } = {}) {
  const im = g.getImageData(0, 0, W, H),
    d = im.data,
    a = claro,
    b = escuro;
  for (let i = 0; i < d.length; i += 4) {
    const l = d[i] * 0.3 + d[i + 1] * 0.55 + d[i + 2] * 0.15,
      c = l > corte !== inv ? a : b;
    d[i] = c[0];
    d[i + 1] = c[1];
    d[i + 2] = c[2];
    d[i + 3] = 255;
  }
  g.putImageData(im, 0, 0);
}
/** barras de cinema */
export function barras(g, h) {
  if (h <= 0.5) return;
  g.fillStyle = '#000';
  g.fillRect(0, 0, W, h);
  g.fillRect(0, H - h, W, h);
}
export function tingir(g, cor, alfa, modo = 'multiply') {
  if (alfa <= 0) return;
  g.save();
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.globalCompositeOperation = modo;
  g.globalAlpha = alfa;
  g.fillStyle = cor;
  g.fillRect(0, 0, W, H);
  g.restore();
}
export const clarao = (g, alfa, cor = '#ffffff') => {
  if (alfa <= 0) return;
  g.save();
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.globalAlpha = clamp(alfa);
  g.fillStyle = cor;
  g.fillRect(0, 0, W, H);
  g.restore();
};

/**
 * Luz de recorte (rim light) em volta de um desenho inteiro.
 * desenha(g) pinta na tela auxiliar; rim = [{cor, dx, dy, alfa}], tom = {cor, alfa} multiplica
 */
export function comLuz(g, nome, desenha, { rim = [], tom = null, sombra = null } = {}) {
  const [c, gc] = tela('luz_' + nome);
  gc.setTransform(g.getTransform());
  desenha(gc);
  gc.setTransform(1, 0, 0, 1, 0, 0);
  const [m, gm] = tela('luzM_' + nome);
  if (tom) {
    gm.drawImage(c, 0, 0);
    gm.globalCompositeOperation = 'source-in';
    gm.fillStyle = tom.cor;
    gm.fillRect(0, 0, W, H);
    gc.save();
    gc.globalCompositeOperation = 'multiply';
    gc.globalAlpha = tom.alfa ?? 1;
    gc.drawImage(m, 0, 0);
    gc.restore();
    gm.globalCompositeOperation = 'source-over';
  }
  if (sombra) {
    gm.clearRect(0, 0, W, H);
    gm.drawImage(c, 0, 0);
    gm.globalCompositeOperation = 'destination-out';
    gm.drawImage(c, sombra.dx, sombra.dy);
    gm.globalCompositeOperation = 'source-in';
    gm.fillStyle = sombra.cor;
    gm.fillRect(0, 0, W, H);
    gm.globalCompositeOperation = 'source-over';
    gc.save();
    gc.globalCompositeOperation = 'source-atop';
    gc.globalAlpha = sombra.alfa ?? 0.5;
    gc.drawImage(m, 0, 0);
    gc.restore();
  }
  for (const r of rim) {
    gm.globalCompositeOperation = 'source-over';
    gm.clearRect(0, 0, W, H);
    gm.drawImage(c, 0, 0);
    gm.globalCompositeOperation = 'destination-out';
    gm.drawImage(c, r.dx, r.dy);
    gm.globalCompositeOperation = 'source-in';
    gm.fillStyle = r.cor;
    gm.fillRect(0, 0, W, H);
    gm.globalCompositeOperation = 'source-over';
    gc.save();
    gc.globalCompositeOperation = 'source-atop';
    gc.globalAlpha = r.alfa ?? 1;
    gc.drawImage(m, 0, 0);
    gc.restore();
  }
  g.save();
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.drawImage(c, 0, 0);
  g.restore();
  return c;
}

// ------------------------------------------------------------------ textos
/**
 * Letreiro com camadas. o = {fonte, tam, cor | grad:[[p,cor]], bordas:[[esp,cor],...] de fora para dentro, fundo:{dx,dy,cor,n}, alinh, ang, esp, esc}
 */
export function letreiro(g, s, x, y, o = {}) {
  const {
    fonte = 'Titan',
    tam = 100,
    cor = '#fff',
    bordas = [],
    fundo = null,
    alinh = 'center',
    ang = 0,
    esp = 0,
    esc = 1,
    escY = null,
    alfa = 1,
    incl = 0,
  } = o;
  if (esc <= 0.001 || alfa <= 0) return 0;
  g.save();
  g.translate(x, y);
  g.rotate(ang);
  g.transform(1, 0, incl, 1, 0, 0);
  g.scale(esc, escY ?? esc);
  g.globalAlpha *= alfa;
  g.font = `${tam}px ${fonte}`;
  g.textAlign = alinh;
  g.textBaseline = 'middle';
  g.letterSpacing = `${esp}px`;
  g.lineJoin = 'round';
  g.miterLimit = 2;
  if (fundo)
    for (let i = fundo.n ?? 1; i >= 1; i--) {
      const dx = (fundo.dx * i) / (fundo.n ?? 1),
        dy = (fundo.dy * i) / (fundo.n ?? 1);
      g.fillStyle = g.strokeStyle = fundo.cor;
      if (bordas.length) {
        g.lineWidth = bordas[0][0] * 2;
        g.strokeText(s, dx, dy);
      }
      g.fillText(s, dx, dy);
    }
  for (const [e, c] of bordas) {
    g.lineWidth = e * 2;
    g.strokeStyle = c;
    g.strokeText(s, 0, 0);
  }
  g.fillStyle = o.grad ? grad(g, 0, -tam * 0.45, 0, tam * 0.42, o.grad) : cor;
  g.fillText(s, 0, 0);
  const w = g.measureText(s).width;
  g.restore();
  return w;
}
export function medir(g, s, fonte, tam, esp = 0) {
  g.save();
  g.font = `${tam}px ${fonte}`;
  g.letterSpacing = `${esp}px`;
  const w = g.measureText(s).width;
  g.restore();
  return w;
}
/** letras entrando uma a uma: f(i, n) devolve {dx,dy,esc,ang,alfa} */
export function letras(g, s, x, y, o, f) {
  const { fonte = 'Titan', tam = 100, esp = 0 } = o;
  g.save();
  g.font = `${tam}px ${fonte}`;
  g.letterSpacing = '0px';
  const ws = [...s].map((c, i) => g.measureText(s.slice(0, i + 1)).width - g.measureText(s.slice(0, i)).width),
    tot = ws.reduce((a, b) => a + b, 0) + esp * (s.length - 1);
  g.restore();
  let cx = x - tot / 2;
  const its = [...s].map((c, i) => {
    const r = { c, x: cx + ws[i] / 2, i };
    cx += ws[i] + esp;
    return r;
  });
  for (const k of its) {
    if (k.c === ' ') continue;
    const m = f(k.i, s.length);
    if (!m) continue;
    letreiro(g, k.c, k.x + (m.dx ?? 0), y + (m.dy ?? 0), {
      ...o,
      esp: 0,
      esc: (o.esc ?? 1) * (m.esc ?? 1),
      escY: m.escY != null ? (o.esc ?? 1) * m.escY : null,
      ang: (o.ang ?? 0) + (m.ang ?? 0),
      alfa: (o.alfa ?? 1) * (m.alfa ?? 1),
      cor: m.cor ?? o.cor,
      grad: m.cor ? null : o.grad,
    });
  }
}
/** legenda na barra de baixo */
export function legenda(g, quem, s, alfa = 1, solta = false) {
  // solta = sem a barra preta atrás: maior e com contorno grosso
  if (alfa <= 0) return;
  const tam = solta ? 48 : 38;
  g.save();
  g.globalAlpha *= alfa;
  g.textBaseline = 'middle';
  g.font = `${tam}px Fredoka`;
  g.letterSpacing = '0px';
  const a = quem ? quem + ': ' : '',
    wa = g.measureText(a).width,
    wb = g.measureText(s).width,
    x = W / 2 - (wa + wb) / 2,
    y = solta ? H - 74 : H - 45;
  g.textAlign = 'left';
  g.lineJoin = 'round';
  g.lineWidth = solta ? 14 : 8;
  g.strokeStyle = solta ? 'rgba(20,8,40,.92)' : 'rgba(0,0,0,.85)';
  g.strokeText(a + s, x, y);
  g.fillStyle = '#ffd23c';
  g.fillText(a, x, y);
  g.fillStyle = '#fff';
  g.fillText(s, x + wa, y);
  g.restore();
}
export { mc, com, smooth };
