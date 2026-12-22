// DANICRAFT2000: cabeça em bloco, óculos quadrados, barba, chapéu cinza, cachecol arco-íris e o relógio poderoso.
// Medidas tiradas do desenho original (cabeça = 100 unidades de largura).
import { Path2D, TAU, TINTA, clamp, lerp, smooth, casco, arred, misturar, sombraDe, luzDe, m3, v3, multi, pincel, suave, ruido } from './nucleo.js';
import { Vista, ik, cadeia, capsula, polig, peca, linha, membro, anel, pele, mao, peCorrida } from './boneco.js';

export const COR = {
  cabelo: '#5E3201',
  cabeloL: '#7d4a12',
  pele: '#FFCE97',
  camisa: '#8C01FE',
  calca: '#2F12FF',
  sapato: '#34323a',
  chapeu: '#8a8a8f',
  pupila: '#0C02FA',
  cachecol: ['#FF1420', '#FF7D05', '#FFE00A', '#3BFF01', '#01FFBE', '#0A84FF'],
};
const HX = 50,
  HY = 49.5,
  HZ = 45;

export const BASE = {
  raiz: [0, -84, 0],
  peito: { incl: 0, lado: 0, giro: 0, est: 1 },
  quad: { giro: 0, incl: 0, lado: 0 },
  cab: { yaw: 0, pitch: 0, roll: 0, x: 0, y: 0, z: 0 },
  bE: [-9, 92, 4],
  bD: [9, 92, 4],
  cotE: [-0.5, 0.1, -1],
  cotD: [0.5, 0.1, -1],
  pE: [-17, -17, 0],
  pD: [17, -17, 0],
  peE: [-1.25, 0],
  peD: [1.25, 0],
  joE: [-0.25, 0, 1],
  joD: [0.25, 0, 1],
  maoE: 'bloco',
  maoD: 'bloco',
  angE: 0,
  angD: 0,
  rosto: {
    olho: 'aberto',
    px: 0,
    py: 0,
    pup: 1,
    palp: 0,
    ang: 0,
    sob: [-0.36, -0.6, -0.36],
    sobD: null,
    boca: 'sorriso',
    abre: 0.5,
    queixo: 0,
    bx: 0,
    by: 0,
  },
  chapeu: 1,
  hatY: 0,
  hatR: 0,
  cauda: { ang: Math.PI / 2 + 0.08, onda: 0.06, fase: 0, comp: 1 },
  vento: 0,
};
export const pose = (...ps) => ps.reduce((a, b) => juntar(a, b), BASE);
function juntar(a, b) {
  const o = { ...a };
  for (const k in b)
    o[k] = b[k] && typeof b[k] === 'object' && !Array.isArray(b[k]) && a[k] && typeof a[k] === 'object' ? { ...a[k], ...b[k] } : b[k];
  return o;
}
export const entre = (a, b, k) => misturar(a, b, k);

// ------------------------------------------------------------------ rostos prontos
export const ROSTO = {
  feliz: { boca: 'sorriso' },
  animado: { boca: 'sorrisao', abre: 0.8, sob: [-0.42, -0.7, -0.46] },
  decidido: { boca: 'serio', ang: 0.55, palp: 0.16, sob: [-0.5, -0.4, -0.16] },
  bravo: { boca: 'dentes', ang: 0.8, palp: 0.2, sob: [-0.56, -0.38, -0.1] },
  susto: { boca: 'grito', abre: 0.9, queixo: 16, pup: 0.45, sob: [-0.62, -0.86, -0.7] },
  medo: { boca: 'ondulada', pup: 0.6, sob: [-0.34, -0.55, -0.74] },
  forca: { olho: 'apertado', boca: 'dentes', sob: [-0.45, -0.36, -0.2] },
  triste: { boca: 'triste', palp: 0.34, ang: -0.45, py: 0.12, sob: [-0.3, -0.46, -0.66] },
  alivio: { olho: 'feliz', boca: 'sorrisao', abre: 0.6, sob: [-0.4, -0.68, -0.44] },
  tonto: { olho: 'x', boca: 'ondulada', sob: [-0.4, -0.6, -0.5] },
  oh: { boca: 'oh', pup: 0.8, sob: [-0.5, -0.76, -0.54] },
  brilho: { olho: 'brilho', boca: 'serio', sob: [-0.5, -0.4, -0.16] },
};

/** corrida: f = fase (0..1), forca 0..1; estilo 'anime' joga os braços para trás */
export function corrida(f, { estilo = 'normal', passada = 46, altura = 44, incl = 0.42, pulo = 9 } = {}) {
  const [zE, yE, aE] = peCorrida(f, passada, altura),
    [zD, yD, aD] = peCorrida(f + 0.5, passada, altura);
  const b = Math.sin(TAU * f),
    sobe = Math.abs(Math.sin(TAU * f + 0.6)) * pulo;
  const o = {
    raiz: [0, -80 - sobe, 2],
    quad: { giro: b * 0.22, incl: 0.1, lado: 0 },
    peito: { incl, giro: -b * 0.34, lado: 0, est: 1 },
    cab: { yaw: 0, pitch: 0.02 + Math.cos(TAU * 2 * f) * 0.04, roll: 0, x: 0, y: 0, z: 0 },
    pE: [-12, -17 + yE, zE],
    pD: [12, -17 + yD, zD],
    peE: [-0.12, aE],
    peD: [0.12, aD],
    joE: [-0.1, 0, 1],
    joD: [0.1, 0, 1],
  };
  if (estilo === 'anime')
    Object.assign(o, { bE: [-16, 34, -74], bD: [16, 34, -74], cotE: [-1, 0, 0.2], cotD: [1, 0, 0.2], maoE: 'aberta', maoD: 'aberta' });
  else
    Object.assign(o, {
      bE: [2, 44 - b * 14, 34 * -b + 14],
      bD: [-2, 44 + b * 14, 34 * b + 14],
      cotE: [-0.7, 0.4, -1],
      cotD: [0.7, 0.4, -1],
      maoE: 'punho',
      maoD: 'punho',
    });
  return o;
}

// ------------------------------------------------------------------ peças
const areaHor = (p) => {
  let a = 0;
  for (let i = 0; i < p.length; i++) {
    const q = p[(i + 1) % p.length];
    a += p[i][0] * q[1] - q[0] * p[i][1];
  }
  return a;
};
/** polígono sempre no sentido do casco (para somar com nonzero) */
const poligO = (c, p) => polig(c, areaHor(p) < 0 ? p.slice().reverse() : p);

function sapato(V, tor, ang) {
  // tornozelo em coordenadas do corpo; ang = [giro, inclinação]
  const M = multi(m3.ry(ang[0]), m3.rx(-ang[1]));
  const pts = [];
  for (const [z, w, h] of [
    [-15, 7, 10],
    [-12, 11, 15],
    [-5, 13.5, 19],
    [5, 15.5, 22],
    [16, 17, 25],
    [27, 17, 25.5],
    [37, 15, 22],
    [44, 11, 16],
    [48.5, 6, 9],
  ]) {
    for (const [x, y] of [
      [-w, 17],
      [w, 17],
      [-w * 1.02, 17 - h * 0.42],
      [w * 1.02, 17 - h * 0.42],
      [-w * 0.72, 17 - h * 0.82],
      [w * 0.72, 17 - h * 0.82],
      [0, 17 - h],
    ])
      pts.push(V.p(v3.add(tor, m3.ap(M, [x, y, z]))));
  }
  return casco(pts);
}

/** chapéu solto ou na cabeça. C = centro da cabeça (vista), R = giro (vista) */
export function chapeu(g, V, C, R, o) {
  const q = (x, y, z) => V.t(v3.add(C, m3.ap(R, [x, y, z])));
  const aro = [],
    dentro = [],
    b0 = [],
    b1 = [],
    b2 = [];
  for (let i = 0; i < 26; i++) {
    const a = (i / 26) * TAU,
      c = Math.cos(a),
      s = Math.sin(a);
    aro.push(q(66 * c, -HY - 1.5 - 15 * Math.abs(c) ** 1.6, 61 * s));
    dentro.push(q(49 * c, -HY + 3, 45 * s));
    b0.push(q(46 * c, -HY - 13, 42 * s));
    b1.push(q(46.5 * c, -HY - 41, 42.5 * s));
    b2.push(q(46.5 * c, -HY - 43, 42.5 * s));
  }
  const aba = arred(casco(aro.concat(dentro)), 7),
    copa = arred(casco(b0.concat(b1)), 6);
  const cor = o.f(COR.chapeu),
    som = o.s(COR.chapeu);
  peca(g, aba, { cor, som, luz: [o.L[0] * 4, o.L[1] * 7], lw: o.lw, tinta: o.tinta });
  peca(g, copa, { cor, som, luz: [o.L[0] * 13, o.L[1] * 3], lw: o.lw, tinta: o.tinta });
  // tampo visível de cima
  const n = m3.ap(R, [0, -1, 0]);
  if (n[2] > 0.08) {
    const t = new Path2D();
    poligO(t, casco(b2));
    g.fillStyle = o.f(luzDe(COR.chapeu, 0.22));
    g.fill(t);
    g.lineWidth = o.lw * 0.8;
    g.strokeStyle = o.tinta;
    g.stroke(t);
  }
  // brilho
  g.save();
  g.clip(copa);
  g.globalAlpha *= 0.28;
  g.fillStyle = '#fff';
  const p0 = q(-30, -HY - 38, 36),
    p1 = q(-30, -HY - 16, 36);
  g.beginPath();
  capsula(g, [p0[0], p0[1], 5 * p0[2]], [p1[0], p1[1], 4 * p1[2]]);
  g.fill();
  g.restore();
}

function cabeca(g, V, C, R, r, o, P) {
  const J = r.queixo ?? 0;
  const jaw = (y) => y + J * smooth((y - 12) / 26);
  const q3 = (x, y, z) => v3.add(C, m3.ap(R, [x, jaw(y), z]));
  const q = (x, y, z) => V.t(q3(x, y, z));
  const F = (u, v, dz = 0) => q(u * HX, v * HY, HZ + dz);
  const L = o.L,
    lw = o.lw,
    tinta = o.tinta;
  // casco arredondado
  const cant = [];
  for (const x of [-HX, HX]) for (const y of [-HY, HY]) for (const z of [-HZ, HZ]) cant.push(q(x, y, z));
  const hull = arred(casco(cant), 9.5);
  // tufos de cabelo ao vento (quando o chapéu voa)
  const tufos = new Path2D();
  const vento = P.vento ?? 0;
  if (Math.abs(vento) > 0.02) {
    const s = Math.sign(vento),
      k = Math.abs(vento),
      tr = (i) => ruido(o.t * 9, i) * 5 * k;
    for (const [bx, by, cx, cy, tx, ty] of [
      [-8, -48, 26, -48, 40, -86],
      [8, -46, 40, -44, 66, -72],
      [20, -44, 48, -30, 92, -46],
      [34, -40, 49, -12, 90, -22],
    ]) {
      const a = q(bx * s, by, 20),
        b = q(cx * s, cy, 10),
        c = q(lerp((bx + cx) / 2, tx, k) * s, lerp(-50, ty, k) + tr(tx), 14);
      const m1 = [lerp(a[0], c[0], 0.55), lerp(a[1], c[1], 0.55) - 7 * k],
        m2 = [lerp(b[0], c[0], 0.5), lerp(b[1], c[1], 0.5) - 5 * k];
      poligO(tufos, [a, m1, c, m2, b]);
    }
    g.lineWidth = lw * 2;
    g.strokeStyle = tinta;
    g.lineJoin = 'round';
    g.stroke(tufos);
  }
  g.lineWidth = lw * 2;
  g.strokeStyle = tinta;
  g.lineJoin = 'round';
  g.stroke(hull);
  if (vento) {
    g.fillStyle = o.f(COR.cabelo);
    g.fill(tufos);
  }

  const cPele = o.f(COR.pele),
    cCab = o.f(COR.cabelo),
    sPele = o.s(COR.pele, 0.3),
    sCab = o.s(COR.cabelo, 0.5);
  g.save();
  g.clip(hull);
  g.fillStyle = cCab;
  g.fill(hull);
  const vis = (n, c) => {
    const nn = m3.ap(R, n),
      cc = q3(...c);
    return v3.dot(nn, v3.sub([0, cc[1], V.persp], cc)) > 0;
  };
  const face = (pts, cor) => {
    g.beginPath();
    pts.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])));
    g.closePath();
    g.fillStyle = cor;
    g.fill();
  };
  const quad = (a, b, c, d, cor) => face([a, b, c, d], cor);
  // lados
  for (const s of [-1, 1]) {
    if (!vis([s, 0, 0], [s * HX, 0, 0])) continue;
    const S = (w, v) => q(s * HX, v * HY, -w * HZ);
    const escuro = s * L[0] < 0;
    quad(S(-1, -1), S(1, -1), S(1, 1), S(-1, 1), escuro ? sCab : cCab);
    const pele3 = arred([S(-1.02, -0.38), S(0.2, -0.38), S(0.24, 0.4), S(-1.02, 0.4)], [1, 5, 5, 1]);
    g.fillStyle = escuro ? sPele : cPele;
    g.fill(pele3);
    // orelha
    const e0 = S(-0.02, -0.12),
      e1 = S(0.26, 0.02),
      e2 = S(-0.02, 0.22);
    const or = new Path2D();
    or.moveTo(e0[0], e0[1]);
    or.bezierCurveTo(lerp(e0[0], e1[0], 1.3), e0[1] - 3, lerp(e0[0], e1[0], 1.3), e2[1] + 3, e2[0], e2[1]);
    g.fillStyle = escuro ? sPele : cPele;
    g.fill(or);
    g.lineWidth = lw * 0.8;
    g.strokeStyle = tinta;
    g.stroke(or);
  }
  // frente
  const frente = vis([0, 0, 1], [0, 0, HZ]);
  if (frente) {
    quad(F(-1, -1), F(1, -1), F(1, 1), F(-1, 1), cCab);
    // janela de pele (testa + faixa dos óculos + boca), igual ao desenho
    const jan = arred(
      [
        F(-0.52, -0.8),
        F(0.52, -0.8),
        F(0.5, -0.38),
        F(1.03, -0.38),
        F(1.03, 0.4),
        F(0.53, 0.4),
        F(0.52, 0.84),
        F(-0.52, 0.84),
        F(-0.53, 0.38),
        F(-1.03, 0.38),
        F(-1.03, -0.38),
        F(-0.5, -0.38),
      ],
      [6, 6, 5, 0.1, 0.1, 5, 6, 6, 5, 0.1, 0.1, 5],
    );
    g.fillStyle = cPele;
    g.fill(jan);
    // sombra do cabelo na testa e no lado sem luz
    g.save();
    g.clip(jan);
    g.fillStyle = sPele;
    const dx = -L[0] * 5,
      dy = 6.5;
    const m = new Path2D();
    m.rect(-900, -900, 1800, 1800);
    m.addPath(jan, { a: 1, b: 0, c: 0, d: 1, e: dx * -1, f: dy });
    g.fill(m, 'evenodd');
    g.restore();
    g.lineWidth = lw * 0.55;
    g.strokeStyle = '#3a1c02';
    g.stroke(jan);
  } else {
    // nuca: mechas
    g.lineWidth = lw * 0.6;
    g.strokeStyle = sCab;
    for (const u of [-0.5, 0, 0.5]) {
      const a = q(u * HX, HY * 0.2, -HZ),
        b = q(u * HX * 1.05, HY * 0.86, -HZ);
      g.beginPath();
      g.moveTo(a[0], a[1]);
      g.lineTo(b[0], b[1]);
      g.stroke();
    }
  }
  // luz no canto de cima e sombra embaixo (como no desenho do portal)
  g.save();
  g.globalAlpha *= 0.13;
  g.fillStyle = '#fff';
  g.translate(L[0] * -30, L[1] * -30); // recorte deslocado
  g.restore();
  g.save();
  g.globalAlpha *= 0.42;
  g.fillStyle = o.s(COR.cabelo, 0.9);
  const mm = new Path2D();
  mm.rect(-900, -900, 1800, 1800);
  mm.addPath(hull, { a: 1, b: 0, c: 0, d: 1, e: L[0] * 5, f: L[1] * 6 });
  g.fill(mm, 'evenodd');
  g.restore();
  g.restore();
  // hastes dos óculos
  g.lineCap = 'round';
  for (const s of [-1, 1]) {
    const a = q(s * 43.5, 1, HZ + 3),
      b = q(s * (HX + 6), -9, 3);
    if (a[3] < b[3] - 4 && !vis([s, 0, 0], [s * HX, 0, 0])) continue;
    const lado = vis([s, 0, 0], [s * HX, 0, 0]);
    if (frente || lado) {
      g.beginPath();
      g.moveTo(a[0], a[1]);
      g.lineTo(b[0], b[1]);
      g.lineWidth = lw * 0.85;
      g.strokeStyle = tinta;
      g.stroke();
    }
  }
  if (!frente) return;

  // ---- óculos
  const G = (u, v) => F(u, v, 3);
  const lentes = [
    [-0.875, -0.03],
    [0.03, 0.875],
  ];
  const olho = r.olho ?? 'aberto';
  lentes.forEach(([a, b], i) => {
    const c = arred([G(a, -0.285), G(b, -0.285), G(b, 0.35), G(a, 0.35)], 1.8);
    const s = i ? 1 : -1;
    const fechado = olho === 'apertado' || olho === 'feliz' || olho === 'fechado' || olho === 'x';
    g.fillStyle = fechado ? o.f(luzDe(COR.pele, 0.22)) : o.f('#ffffff');
    g.fill(c);
    g.save();
    g.clip(c);
    if (!fechado && olho !== 'brilho') {
      // pupilas azuis coladas no meio, como no desenho
      const k = r.pup ?? 1,
        cx = s * 0.145 + (r.px ?? 0) * 0.42,
        cy = 0.1 + (r.py ?? 0) * 0.2;
      const p = G(cx, cy),
        px = G(cx + 0.118 * k, cy),
        py = G(cx, cy + 0.165 * k);
      const pp = new Path2D();
      pp.ellipse(
        p[0],
        p[1],
        Math.hypot(px[0] - p[0], px[1] - p[1]),
        Math.hypot(py[0] - p[0], py[1] - p[1]),
        Math.atan2(px[1] - p[1], px[0] - p[0]),
        0,
        TAU,
      );
      g.fillStyle = o.f(COR.pupila);
      g.fill(pp);
      g.lineWidth = lw * 0.45;
      g.strokeStyle = tinta;
      g.stroke(pp);
      const br = G(cx - 0.035 * k, cy - 0.07 * k);
      g.fillStyle = 'rgba(255,255,255,.92)';
      g.beginPath();
      g.arc(br[0], br[1], 1.75 * k * p[2], 0, TAU);
      g.fill();
      // sombra leve em cima da lente
      quad(G(a, -0.3), G(b, -0.3), G(b, -0.2), G(a, -0.2), 'rgba(90,80,160,.22)');
      // pálpebra
      const pl = r.palp ?? 0,
        an = (r.ang ?? 0) * 0.17;
      if (pl > 0.01 || Math.abs(an) > 0.01) {
        const y = -0.285 + pl * 0.64,
          yi = y + an,
          ye = y - an,
          vi = s < 0 ? ye : yi,
          vd = s < 0 ? yi : ye;
        quad(G(a - 0.02, -0.4), G(b + 0.02, -0.4), G(b + 0.02, vd), G(a - 0.02, vi), o.f(COR.pele));
        const l0 = G(a - 0.02, vi),
          l1 = G(b + 0.02, vd);
        linha(g, [l0, l1], lw * 1.05, tinta);
      }
    } else if (olho === 'brilho') {
      const a0 = G(a, -0.285),
        b0 = G(b, 0.35);
      const gr = g.createLinearGradient(a0[0], a0[1], b0[0], b0[1]);
      gr.addColorStop(0, '#ffffff');
      gr.addColorStop(0.45, o.brilhoCor ?? '#9ff4ff');
      gr.addColorStop(1, '#3aa0ff');
      g.fillStyle = gr;
      g.fill(c);
      const w = b - a,
        d = ((r.varre ?? 0.35) * 2 - 0.5) * w;
      g.fillStyle = 'rgba(255,255,255,.95)';
      for (const [x0, x1] of [
        [0, 0.24],
        [0.32, 0.4],
      ])
        face(
          [G(a + d + x0 * w + 0.22, -0.3), G(a + d + x1 * w + 0.22, -0.3), G(a + d + x1 * w - 0.1, 0.36), G(a + d + x0 * w - 0.1, 0.36)],
          'rgba(255,255,255,.92)',
        );
    } else if (olho === 'apertado') {
      // olhos espremidos do desenho do portal: linhas descendo para o nariz
      const A = (u, v) => G(u, v);
      const c1 = s < 0 ? [A(-0.86, -0.2), A(-0.5, -0.05), A(-0.1, 0.32)] : [A(0.1, 0.32), A(0.34, -0.1), A(0.86, -0.08)];
      g.beginPath();
      g.moveTo(c1[0][0], c1[0][1]);
      g.quadraticCurveTo(c1[1][0], c1[1][1], c1[2][0], c1[2][1]);
      g.lineWidth = lw * 1.05;
      g.strokeStyle = tinta;
      g.stroke();
      for (const [u0, v0, u1, v1] of [
        [0.18, 0.02, 0.27, 0.12],
        [0.24, 0.17, 0.36, 0.22],
      ]) {
        const p0 = A(s * u0, v0 + 0.08),
          p1 = A(s * u1, v1 - 0.14);
        linha(g, [p0, p1], lw * 0.7, tinta);
      }
    } else if (olho === 'x') {
      const m0 = (a + b) / 2;
      for (const d of [-1, 1]) linha(g, [G(m0 - 0.2, 0.03 - 0.17 * d), G(m0 + 0.2, 0.03 + 0.17 * d)], lw * 1.4, tinta);
    } else {
      const m0 = (a + b) / 2,
        sg = olho === 'feliz' ? -1 : 1,
        p0 = G(m0 - 0.27, 0.06),
        p1 = G(m0, 0.06 + 0.3 * sg),
        p2 = G(m0 + 0.27, 0.06);
      g.beginPath();
      g.moveTo(p0[0], p0[1]);
      g.quadraticCurveTo(p1[0], p1[1], p2[0], p2[1]);
      g.lineWidth = lw * 1.25;
      g.strokeStyle = tinta;
      g.stroke();
    }
    // reflexo na lente
    if (o.reflexo && !fechado) {
      g.globalAlpha *= o.reflexo;
      const w = b - a;
      face([G(a + w * 0.1, -0.3), G(a + w * 0.34, -0.3), G(a + w * 0.08, 0.36), G(a - w * 0.16, 0.36)], o.reflexoCor ?? '#bfeaff');
    }
    g.restore();
    g.lineWidth = lw * 1.05;
    g.strokeStyle = tinta;
    g.lineJoin = 'round';
    g.stroke(c);
  });

  // ---- sobrancelhas
  [
    [-1, r.sob ?? BASE.rosto.sob],
    [1, r.sobD ?? r.sob ?? BASE.rosto.sob],
  ].forEach(([s, b]) => {
    const p = [
      F(s * 0.62, b[0], 4),
      F(s * 0.56, lerp(b[0], b[1], 0.72), 4),
      F(s * 0.35, b[1], 4),
      F(s * 0.13, lerp(b[2], b[1], 0.62), 4),
      F(s * 0.07, b[2], 4),
    ];
    g.fillStyle = tinta;
    g.fill(pincel(p, lw * 1.75, 16));
  });

  // ---- boca
  boca(g, F, r, o);
  // suor / lágrima
  if (r.suor) {
    for (const [u, v, k, s0] of [
      [-0.9, -0.5, 1, 0],
      [0.92, -0.34, 0.8, 1],
    ]) {
      const f = (o.t * 1.6 + s0 * 0.5) % 1;
      const p = F(u, v + f * 0.4, 6),
        e = p[2] * k * 5.2 * Math.sin(Math.PI * clamp(f * 1.1 + 0.08));
      gota(g, p[0], p[1], e, lw, tinta);
    }
  }
}
export function gota(g, x, y, e, lw, tinta) {
  if (e < 0.4) return;
  const c = new Path2D();
  c.moveTo(x, y - e * 1.7);
  c.bezierCurveTo(x + e * 0.3, y - e * 0.8, x + e, y - e * 0.2, x + e, y + e * 0.35);
  c.arc(x, y + e * 0.35, e, 0, Math.PI, false);
  c.bezierCurveTo(x - e, y - e * 0.2, x - e * 0.3, y - e * 0.8, x, y - e * 1.7);
  c.closePath();
  g.fillStyle = '#9fe6ff';
  g.fill(c);
  g.lineWidth = lw * 0.6;
  g.strokeStyle = tinta;
  g.stroke(c);
  g.fillStyle = '#fff';
  g.beginPath();
  g.arc(x - e * 0.32, y + e * 0.2, e * 0.26, 0, TAU);
  g.fill();
}

function boca(g, F0, r, o) {
  const F = (u, v) => F0(u * (r.larg ?? 1) + (r.bx ?? 0), v + (r.by ?? 0), 1.5);
  const lw = o.lw,
    tinta = o.tinta,
    ab = r.abre ?? 0.5;
  const mv = (c, p) => c.moveTo(p[0], p[1]),
    bz = (c, a, b, d) => c.bezierCurveTo(a[0], a[1], b[0], b[1], d[0], d[1]),
    qd = (c, a, b) => c.quadraticCurveTo(a[0], a[1], b[0], b[1]);
  const cheia = (c, fundo, extras) => {
    g.fillStyle = fundo;
    g.fill(c);
    g.save();
    g.clip(c);
    extras?.();
    g.restore();
    g.lineWidth = lw;
    g.strokeStyle = tinta;
    g.lineJoin = 'round';
    g.stroke(c);
  };
  const enche = (pts, cor) => {
    g.beginPath();
    pts.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])));
    g.closePath();
    g.fillStyle = cor;
    g.fill();
  };
  const lingua = (u, v, ru, rv) => {
    const p = F(u, v),
      a = F(u + ru, v),
      b = F(u, v + rv);
    g.beginPath();
    g.ellipse(p[0], p[1], Math.abs(a[0] - p[0]) + 0.1, Math.abs(b[1] - p[1]) + 0.1, 0, 0, TAU);
    g.fillStyle = '#ff5b6e';
    g.fill();
  };
  const t = r.boca;
  const tr = (pts) => {
    const c = new Path2D();
    mv(c, pts[0]);
    pts.length === 4 ? bz(c, pts[1], pts[2], pts[3]) : qd(c, pts[1], pts[2]);
    g.lineWidth = lw * 1.1;
    g.strokeStyle = tinta;
    g.lineCap = 'round';
    g.stroke(c);
  };
  if (t === 'sorriso') tr([F(-0.29, 0.45), F(-0.3, 0.62), F(-0.02, 0.84), F(0.17, 0.73)]);
  else if (t === 'serio') tr([F(-0.2, 0.62), F(0, 0.585), F(0.2, 0.6)]);
  else if (t === 'torto') tr([F(-0.22, 0.6), F(0.05, 0.72), F(0.3, 0.5)]);
  else if (t === 'triste') tr([F(-0.22, 0.7), F(0, 0.44), F(0.22, 0.7)]);
  else if (t === 'ondulada') {
    const c = new Path2D();
    mv(c, F(-0.32, 0.62));
    for (let i = 0; i < 4; i++) {
      const u = -0.32 + i * 0.16;
      qd(c, F(u + 0.08, 0.62 + (i % 2 ? 0.13 : -0.13)), F(u + 0.16, 0.62));
    }
    g.lineWidth = lw * 1.1;
    g.strokeStyle = tinta;
    g.lineCap = 'round';
    g.stroke(c);
  } else if (t === 'oh') {
    const c = new Path2D();
    const p = F(0, 0.62),
      a = F(0.11 + ab * 0.08, 0.62),
      b = F(0, 0.62 + 0.1 + ab * 0.12);
    c.ellipse(p[0], p[1], Math.abs(a[0] - p[0]), Math.abs(b[1] - p[1]), 0, 0, TAU);
    cheia(c, '#4a0d1c', () => lingua(0, 0.62 + ab * 0.18, 0.1, 0.08));
  } else if (t === 'sorrisao' || t === 'fala') {
    const w = t === 'fala' ? 0.25 + ab * 0.05 : 0.4,
      h = t === 'fala' ? 0.05 + ab * 0.36 : 0.12 + ab * 0.34,
      y0 = t === 'fala' ? 0.52 : 0.45;
    const c = new Path2D();
    mv(c, F(-w, y0));
    qd(c, F(0, y0 + 0.07), F(w, y0));
    bz(c, F(w * 0.95, y0 + h * 1.15), F(-w * 0.95, y0 + h * 1.15), F(-w, y0));
    c.closePath();
    cheia(c, '#5a0f22', () => {
      lingua(0.02, y0 + h * 0.86, w * 0.62, h * 0.34);
      if (h > 0.14) enche([F(-w, y0 - 0.05), F(w, y0 - 0.05), F(w, y0 + 0.1), F(0, y0 + 0.14), F(-w, y0 + 0.1)], '#fff');
    });
  } else if (t === 'grito') {
    const w = 0.26 + ab * 0.12,
      y0 = 0.46 - ab * 0.03,
      y1 = 0.6 + ab * 0.24;
    const c = new Path2D();
    mv(c, F(-w * 0.82, y0));
    bz(c, F(-w * 0.3, y0 - 0.05), F(w * 0.3, y0 - 0.05), F(w * 0.82, y0));
    bz(c, F(w * 1.25, y0 + 0.14), F(w * 1.1, y1), F(w * 0.55, y1 + 0.02));
    bz(c, F(w * 0.2, y1 + 0.05), F(-w * 0.2, y1 + 0.05), F(-w * 0.55, y1 + 0.02));
    bz(c, F(-w * 1.1, y1), F(-w * 1.25, y0 + 0.14), F(-w * 0.82, y0));
    c.closePath();
    cheia(c, '#4a0b1c', () => {
      lingua(0, y1 - 0.02, w * 0.66, 0.1);
      enche([F(-w * 1.2, y0 - 0.1), F(w * 1.2, y0 - 0.1), F(w * 1.2, y0 + 0.045), F(0, y0 + 0.07), F(-w * 1.2, y0 + 0.045)], '#fff');
    });
  } else if (t === 'dentes') {
    // dentes cerrados do desenho do portal
    const c = suave([
      F(-0.34, 0.66),
      F(-0.3, 0.5),
      F(-0.06, 0.42),
      F(0.22, 0.47),
      F(0.37, 0.62),
      F(0.34, 0.76),
      F(0.18, 0.7),
      F(-0.02, 0.76),
      F(-0.24, 0.78),
    ]);
    cheia(c, '#ffffff', () => {
      linha(g, [F(-0.4, 0.71), F(-0.05, 0.63), F(0.4, 0.58)], lw * 0.75, tinta);
      for (const u of [-0.2, -0.06, 0.08, 0.22]) linha(g, [F(u - 0.01, 0.4), F(u + 0.02, 0.82)], lw * 0.45, 'rgba(30,10,30,.55)');
    });
  }
}

function relogio(g, V, el, pu, o, brilho) {
  // pulseira e mostrador perto do pulso
  const c3 = v3.lerp(el, pu, 0.84),
    d3 = v3.lerp(el, pu, 0.98);
  const a = V.t(c3),
    b = V.t(d3),
    lw = o.lw;
  const c = new Path2D();
  capsula(c, [a[0], a[1], 10.8 * a[2]], [b[0], b[1], 10.8 * b[2]]);
  peca(g, c, { cor: o.f('#2a2740'), som: o.s('#2a2740'), luz: [o.L[0] * 3, o.L[1] * 3], lw, tinta: o.tinta });
  const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2],
    e = (a[2] + b[2]) / 2;
  if (brilho > 0) {
    g.save();
    g.globalCompositeOperation = 'lighter';
    const gr = g.createRadialGradient(m[0], m[1], 0, m[0], m[1], 46 * e * (0.6 + brilho));
    gr.addColorStop(0, `rgba(120,255,255,${0.9 * brilho})`);
    gr.addColorStop(0.35, `rgba(40,190,255,${0.4 * brilho})`);
    gr.addColorStop(1, 'rgba(0,120,255,0)');
    g.fillStyle = gr;
    g.fillRect(m[0] - 90 * e, m[1] - 90 * e, 180 * e, 180 * e);
    g.restore();
  }
  g.fillStyle = o.tinta;
  g.beginPath();
  g.arc(m[0], m[1], 10.6 * e, 0, TAU);
  g.fill();
  g.fillStyle = o.f('#ffd23c');
  g.beginPath();
  g.arc(m[0], m[1], 9 * e, 0, TAU);
  g.fill();
  g.fillStyle = brilho > 0.05 ? '#d8ffff' : o.f('#46d9ff');
  g.beginPath();
  g.arc(m[0], m[1], 6.6 * e, 0, TAU);
  g.fill();
  // patinha
  g.fillStyle = brilho > 0.05 ? '#0a6cff' : o.f('#10508a');
  g.beginPath();
  g.ellipse(m[0], m[1] + 1.5 * e, 2.5 * e, 2 * e, 0, 0, TAU);
  for (const [dx, dy] of [
    [-2.9, -0.8],
    [-1.1, -2.6],
    [1.1, -2.6],
    [2.9, -0.8],
  ]) {
    g.moveTo(m[0] + dx * e + e, m[1] + dy * e);
    g.arc(m[0] + dx * e, m[1] + dy * e, 1.05 * e, 0, TAU);
  }
  g.fill();
}

/** ponta do cachecol: segmentos coloridos com a ponta desfiada */
export function caudaCachecol(g, x, y, e, c, o, cores = COR.cachecol.slice(3), larg = 7) {
  const n = cores.length * 3,
    seg = ((17.5 * (c.comp ?? 1) * cores.length) / n) * e;
  const pts = [[x, y]];
  let a = c.ang;
  for (let i = 1; i <= n + 1; i++) {
    const d = a + Math.sin(c.fase - i * 0.62) * c.onda * (0.35 + i * 0.13);
    const p = pts[i - 1];
    pts.push([p[0] + Math.cos(d) * seg, p[1] + Math.sin(d) * seg]);
  }
  const N = pts.map((p, i) => {
    const q = pts[Math.min(i + 1, n + 1)],
      r = pts[Math.max(0, i - 1)],
      l = Math.hypot(q[0] - r[0], q[1] - r[1]) || 1;
    return [-(q[1] - r[1]) / l, (q[0] - r[0]) / l];
  });
  const w = (i) => (larg * 0.82 + (i / n) * larg * 0.34) * e;
  for (let k = cores.length - 1; k >= 0; k--) {
    const i0 = k * 3,
      i1 = i0 + 3,
      A = [],
      B = [];
    for (let i = i0; i <= i1; i++) {
      A.push([pts[i][0] + N[i][0] * w(i), pts[i][1] + N[i][1] * w(i)]);
      B.push([pts[i][0] - N[i][0] * w(i), pts[i][1] - N[i][1] * w(i)]);
    }
    let fim = [];
    if (k === cores.length - 1) {
      const d = [pts[n + 1][0] - pts[n][0], pts[n + 1][1] - pts[n][1]],
        z = pts[n],
        ww = w(n);
      fim = [
        [1, 1.5],
        [0.5, 0.3],
        [0.05, 1.8],
        [-0.45, 0.35],
        [-1, 1.4],
      ].map(([s, f]) => [z[0] + N[n][0] * ww * s + d[0] * f, z[1] + N[n][1] * ww * s + d[1] * f]);
    }
    const c2 = new Path2D();
    poligO(c2, A.concat(fim, B.reverse()));
    peca(g, c2, { cor: o.f(cores[k]), som: o.s(cores[k], 0.42), luz: [o.L[0] * 3.4 * e, o.L[1] * 3.4 * e], lw: o.lw * 0.85, tinta: o.tinta });
  }
}

function golaCachecol(g, V, N3, M, o, atras) {
  const pt = (a, dy, k = 1) => V.p(v3.add(N3, m3.ap(M, [Math.cos(a) * 25 * k, dy, Math.sin(a) * 23 * k])));
  // 6 cores em volta do pescoço; na frente: vermelho, laranja, amarelo
  const cs = COR.cachecol,
    lim = [180, 128, 58, 12, -60, -120, -180].map((d) => (d * Math.PI) / 180);
  const partes = cs
    .map((c, i) => ({ c, a0: lim[i], a1: lim[i + 1] }))
    .map((s) => ({ ...s, z: V.v(v3.add(N3, m3.ap(M, [Math.cos((s.a0 + s.a1) / 2) * 25, 0, Math.sin((s.a0 + s.a1) / 2) * 23])))[2] - V.v(N3)[2] }));
  partes
    .filter((s) => (atras ? s.z <= 0 : s.z > 0))
    .sort((a, b) => a.z - b.z)
    .forEach((s) => {
      const A = [],
        B = [];
      for (let i = 0; i <= 5; i++) {
        const a = lerp(s.a0, s.a1, i / 5);
        A.push(pt(a, -5));
        B.push(pt(a, 9.5, 1.04));
      }
      const c = new Path2D();
      poligO(c, A.concat(B.reverse()));
      peca(g, c, { cor: o.f(s.c), som: o.s(s.c, 0.42), luz: [o.L[0] * 2, -4.5], lw: o.lw * 0.85, tinta: o.tinta });
    });
}

/**
 * Desenha o DANICRAFT2000.
 * o = {x, y (chão), s (px por unidade), yaw, pitch, roll, persp, piv, luz:[x,y], tom: fn(cor)->cor, t, relogio (brilho 0..1), reflexo}
 */
export function danicraft(g, P, op = {}) {
  const { x = 0, y = 0, s = 1, yaw = 0, pitch = 0, roll = 0, persp = 1100, piv = [0, -150, 0], luz = [-0.62, -0.78], tom = null, t = 0 } = op;
  const f = tom ?? ((c) => c);
  const o = {
    f,
    s: (c, k = 0.4) => f(sombraDe(c, k)),
    L: luz,
    lw: op.lw ?? 2.3,
    tinta: op.tinta ?? TINTA,
    t,
    reflexo: op.reflexo,
    reflexoCor: op.reflexoCor,
    brilhoCor: op.brilhoCor,
  };
  g.save();
  g.translate(x, y);
  g.scale(s * (op.sx ?? 1), s * (op.sy ?? 1));
  if (op.smear) {
    const { ang, k } = op.smear,
      c = Math.cos(ang),
      q = Math.sin(ang),
      e = 1 + k,
      m = 1 / Math.sqrt(1 + k);
    g.translate(0, piv[1]);
    g.transform(c * c * e + q * q * m, c * q * (e - m), c * q * (e - m), q * q * e + c * c * m, 0, 0);
    g.translate(0, -piv[1]);
  }
  const V = new Vista({ yaw, pitch, roll, persp, piv });
  // tronco
  const Mq = multi(m3.ry(P.quad.giro), m3.rx(-P.quad.incl), m3.rz(P.quad.lado));
  const Mp = multi(m3.ry(P.peito.giro), m3.rx(P.peito.incl), m3.rz(P.peito.lado));
  const A = P.raiz,
    est = P.peito.est ?? 1;
  const N = v3.add(A, m3.ap(Mp, [0, -101 * est, 0]));
  const meio = v3.add(v3.lerp(A, N, 0.5), m3.ap(Mq, [0, 0, 0]));
  const aneis = [];
  const larg = 1 / Math.sqrt(est);
  for (const [u, rx, rz] of [
    [-0.02, 32, 19],
    [0.25, 32.5, 19.5],
    [0.55, 32.5, 20],
    [0.86, 32, 19.5],
    [0.985, 28.5, 17],
  ]) {
    const w = 1 - u,
      c = [0, 1, 2].map((k) => w * w * A[k] + 2 * w * u * (meio[k] + (v3.lerp(A, N, 0.5)[k] - meio[k])) + u * u * N[k]);
    const k = smooth(u),
      ax0 = m3.ap(Mq, [rx * larg, 0, 0]),
      ax1 = m3.ap(Mp, [rx * larg, 0, 0]),
      az0 = m3.ap(Mq, [0, 0, rz * larg]),
      az1 = m3.ap(Mp, [0, 0, rz * larg]);
    aneis.push(anel(V, V.v(c), m3.ap(V.R, v3.lerp(ax0, ax1, k)), m3.ap(V.R, v3.lerp(az0, az1, k)), 18, 3.4));
  }
  const tronco = pele(aneis);
  // juntas (em coordenadas do corpo)
  const omb = [-1, 1].map((k) => v3.add(A, m3.ap(Mp, [k * 37 * larg, -91 * est, 0])));
  const qua = [-1, 1].map((k) => v3.add(A, m3.ap(Mq, [k * 15.5, 2, 0])));
  const alvo = (h, i) => {
    if (!Array.isArray(h) && h.tela) {
      // mão presa num ponto da tela (unidades do boneco)
      return { v: [h.tela[0], h.tela[1], h.z ?? 20] };
    }
    if (!Array.isArray(h) && h.corpo) return { v: V.v(h.corpo) };
    return { v: V.v(v3.add(omb[i], m3.ap(Mp, h))) };
  };
  const bracos = [0, 1].map((i) => {
    const S = V.v(omb[i]),
      Hd = alvo(i ? P.bD : P.bE, i).v;
    const dica = m3.ap(V.R, m3.ap(Mp, i ? P.cotD : P.cotE));
    const El = ik(S, Hd, 40, 40, dica);
    return { S, El, Hd, i, z: (S[2] * 0.6 + El[2] + Hd[2] * 1.2) / 2.8 };
  });
  const pernas = [0, 1].map((i) => {
    const Q = V.v(qua[i]),
      T = V.v(i ? P.pD : P.pE),
      dica = m3.ap(V.R, i ? P.joD : P.joE);
    const Jo = ik(Q, T, 36, 35, dica);
    return { Q, Jo, T, i, tor: i ? P.pD : P.pE, ang: i ? P.peD : P.peE, z: (Q[2] + Jo[2] + T[2]) / 3 };
  });
  const desPerna = (p) => {
    const cs = sapato(V, p.tor, p.ang);
    peca(g, arred(cs, 5), { cor: f(COR.sapato), som: f('#121016'), luz: [luz[0] * 5, luz[1] * 7], lw: o.lw, tinta: o.tinta });
    // brilho do sapato
    g.save();
    g.clip(arred(cs, 5));
    g.globalAlpha *= 0.35;
    g.fillStyle = f('#8f8ca6');
    const tp = V.p(v3.add(p.tor, m3.ap(multi(m3.ry(p.ang[0]), m3.rx(-p.ang[1])), [luz[0] * 9, -5, 26])));
    g.beginPath();
    g.ellipse(tp[0], tp[1], 7.5 * tp[2], 3.6 * tp[2], -0.25, 0, TAU);
    g.fill();
    g.restore();
    const c = cadeia(membro(V, p.Q, p.Jo, p.T, 15.8, 15, 14.2));
    peca(g, c, { cor: f(COR.calca), som: o.s(COR.calca, 0.5), luz: [luz[0] * 9, luz[1] * 4], lw: o.lw, tinta: o.tinta });
  };
  const desBraco = (b) => {
    const m = membro(V, b.S, b.El, b.Hd, 11.4, 11, 10.4),
      h = V.t(b.Hd),
      e2 = V.t(b.El);
    const tipo = b.i ? P.maoD : P.maoE,
      extra = (b.i ? P.angD : P.angE) ?? 0;
    const ang = Math.atan2(h[1] - e2[1], h[0] - e2[0]) + extra;
    const lado = (b.i ? -1 : 1) * (P.virarMao ? -1 : 1);
    const oh = { cor: f(COR.pele), som: o.s(COR.pele, 0.32), luz: [luz[0] * 5, luz[1] * 5], lw: o.lw * h[2], tinta: o.tinta };
    const manga = () =>
      peca(g, cadeia(m), { cor: f(COR.camisa), som: o.s(COR.camisa, 0.5), luz: [luz[0] * 7, luz[1] * 5], lw: o.lw, tinta: o.tinta });
    const paraFrente = b.Hd[2] > b.El[2] + 26;
    if (!paraFrente) {
      mao(g, tipo, h[0], h[1], ang, h[2] * (P.maoEsc ?? 1), lado, oh);
      manga();
    } else {
      manga();
      mao(g, tipo, h[0], h[1], ang, h[2] * (P.maoEsc ?? 1), lado, oh);
    }
    if (b.i && !op.semRelogio) relogio(g, V, b.El, b.Hd, o, op.relogio ?? 0);
  };
  // pontas de roupa rasgando no vento (desenho do portal): op.esvoaca = {ang (na tela), k}
  const esv = op.esvoaca,
    desVento = [];
  if (esv && esv.k > 0.02) {
    const dx = Math.cos(esv.ang),
      dy = Math.sin(esv.ang),
      farrapo = (a, b, n, L, sem, cor) => {
        // pontas entre dois pontos da tela
        const p = [[a[0], a[1]]];
        for (let i = 0; i < n; i++) {
          const u0 = (i + 0.5) / n,
            u1 = (i + 1) / n,
            l = L * esv.k * (0.62 + 0.5 * Math.abs(ruido(o.t * 10 + i * 3.1, sem + i))),
            w = ruido(o.t * 13 + i, sem + 9) * L * 0.22;
          p.push([lerp(a[0], b[0], u0) + dx * l - dy * w, lerp(a[1], b[1], u0) + dy * l + dx * w]);
          if (i < n - 1) p.push([lerp(a[0], b[0], u1) + dx * l * 0.3, lerp(a[1], b[1], u1) + dy * l * 0.3]);
        }
        p.push([b[0], b[1]], [b[0] - dx * 12, b[1] - dy * 12], [a[0] - dx * 12, a[1] - dy * 12]);
        const c = new Path2D();
        p.forEach((q, i) => (i ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1])));
        c.closePath();
        peca(g, c, { cor: f(cor), som: o.s(cor, 0.5), luz: [luz[0] * 5, luz[1] * 5], lw: o.lw, tinta: o.tinta });
      };
    const h0 = V.p(v3.add(A, m3.ap(Mq, [-31, 2, 6]))),
      h1 = V.p(v3.add(A, m3.ap(Mq, [31, 2, 6])));
    desVento.push(() => farrapo(h0, h1, 3, 40, 3, COR.camisa));
    for (const p of pernas) {
      const k0 = V.t(p.Jo),
        t0 = V.t(p.T),
        m = [lerp(k0[0], t0[0], 0.55), lerp(k0[1], t0[1], 0.55)],
        nx = -(t0[1] - k0[1]),
        ny = t0[0] - k0[0],
        l = Math.hypot(nx, ny) || 1,
        q = 14;
      desVento.push(() =>
        farrapo([m[0] + (nx / l) * q, m[1] + (ny / l) * q], [t0[0] + (nx / l) * q * 0.9, t0[1] + (ny / l) * q * 0.9], 2, 30, 11 + p.i * 7, COR.calca),
      );
    }
    for (const b of bracos) {
      const e0 = V.t(b.El),
        t0 = V.t(b.Hd),
        s = -1,
        nx = -(t0[1] - e0[1]) * s,
        ny = (t0[0] - e0[0]) * s,
        l = Math.hypot(nx, ny) || 1;
      desVento.push(() =>
        farrapo(
          [lerp(e0[0], t0[0], 0.15) + (nx / l) * 9, lerp(e0[1], t0[1], 0.15) + (ny / l) * 9],
          [lerp(e0[0], t0[0], 0.8) + (nx / l) * 9, lerp(e0[1], t0[1], 0.8) + (ny / l) * 9],
          2,
          26,
          31 + b.i * 9,
          COR.camisa,
        ),
      );
    }
  }
  // cabeça
  const cab = P.cab;
  let gy = cab.yaw;
  if (op.trapaca !== 0) {
    // de perfil, a cabeça vira um pouco para quem vê
    let tot = ((((yaw + gy) % TAU) + TAU + Math.PI) % TAU) - Math.PI;
    const lim = op.trapaca ?? 0.92,
      a = Math.abs(tot);
    if (a > lim && a < 2.1) tot = Math.sign(tot) * lerp(lim, a, smooth((a - 1.75) / 0.35));
    gy = tot - yaw;
  }
  const Rc = multi(V.R, m3.ry(gy), m3.rx(-cab.pitch), m3.rz(cab.roll));
  const base = v3.add(N, [cab.x ?? 0, (cab.y ?? 0) + 3, cab.z ?? 0]);
  const C = v3.add(V.v(base), m3.ap(Rc, [0, -HY, 0]));
  const zt = V.v(v3.lerp(A, N, 0.5))[2];
  const desTronco = () => {
    golaCachecol(g, V, N, Mp, o, true);
    peca(g, tronco, { cor: f(COR.camisa), som: o.s(COR.camisa, 0.5), luz: [luz[0] * 13, luz[1] * 7], lw: o.lw, tinta: o.tinta });
  };
  const frenteCab = bracos.filter((b) => b.Hd[2] > C[2] + 40 || op.bracoFrente?.[b.i] > 90);
  const fila = [];
  pernas.forEach((p) =>
    fila.push({ z: p.Jo[2] - zt > 24 && p.Jo[1] < p.Q[1] + 26 ? p.z + 4 : Math.min(p.z, zt) - 10 + p.z * 0.01, d: () => desPerna(p) }),
  );
  fila.push({ z: zt + 2, d: desTronco });
  bracos.forEach((b) => {
    if (!frenteCab.includes(b)) fila.push({ z: b.z + (op.bracoFrente?.[b.i] ?? 0) + (Math.abs(b.z - zt) < 4 ? 5 : 0), d: () => desBraco(b) });
  });
  desVento.forEach((d) => d());
  fila.sort((a, b) => a.z - b.z).forEach((q) => q.d());
  // cachecol
  const cauda = P.cauda;
  const cAnc = v3.add(N, m3.ap(Mp, [19, 7, 15]));
  const desCauda = () => {
    if (cauda) {
      const q = V.p(cAnc);
      caudaCachecol(g, q[0], q[1], q[2], cauda, o);
    }
  };
  const costas = V.v(cAnc)[2] < zt - 4;
  if (!costas) desCauda();
  golaCachecol(g, V, N, Mp, o, false);
  cabeca(g, V, C, Rc, P.rosto, o, P);
  if (P.chapeu) {
    const Rh = multi(Rc, m3.rz(P.hatR ?? 0));
    chapeu(g, V, v3.add(C, m3.ap(Rc, [0, -(P.hatY ?? 0), 0])), Rh, o);
  }
  if (costas) desCauda();
  frenteCab.sort((a, b) => a.z - b.z).forEach(desBraco);
  g.restore();
}

/** só a cabeça (ícones de "chances", closes) */
export function cabecaSolta(g, rosto, op = {}) {
  const { x = 0, y = 0, s = 1, yaw = 0, pitch = 0, roll = 0, luz = [-0.62, -0.78], tom = null, t = 0 } = op;
  const f = tom ?? ((c) => c);
  const o = {
    f,
    s: (c, k = 0.4) => f(sombraDe(c, k)),
    L: luz,
    lw: op.lw ?? 2.3,
    tinta: op.tinta ?? TINTA,
    t,
    reflexo: op.reflexo,
    reflexoCor: op.reflexoCor,
    brilhoCor: op.brilhoCor,
  };
  g.save();
  g.translate(x, y);
  g.scale(s, s);
  const V = new Vista({ persp: op.persp ?? 1100 }),
    R = multi(m3.rz(roll), m3.rx(pitch), m3.ry(yaw));
  if (op.cachecol) {
    golaCachecol(g, V, [0, HY + 6, 0], m3.id(), o, true);
    golaCachecol(g, V, [0, HY + 6, 0], m3.id(), o, false);
  }
  cabeca(g, V, [0, 0, 0], R, { ...BASE.rosto, ...rosto }, o, { vento: op.vento ?? 0 });
  if (op.chapeu !== 0) chapeu(g, V, m3.ap(R, [0, -(op.hatY ?? 0), 0]), multi(R, m3.rz(op.hatR ?? 0)), o);
  g.restore();
}
/** chapéu voando sozinho */
export function chapeuSolto(g, op = {}) {
  const { x = 0, y = 0, s = 1, yaw = 0, pitch = 0, roll = 0, luz = [-0.62, -0.78], tom = null } = op;
  const f = tom ?? ((c) => c);
  const o = { f, s: (c, k = 0.4) => f(sombraDe(c, k)), L: luz, lw: op.lw ?? 2.3, tinta: op.tinta ?? TINTA, t: 0 };
  g.save();
  g.translate(x, y);
  g.scale(s, s);
  const V = new Vista({}),
    R = multi(m3.rz(roll), m3.rx(pitch), m3.ry(yaw));
  chapeu(g, V, m3.ap(R, [0, 68, 0]), R, o);
  g.restore();
}
