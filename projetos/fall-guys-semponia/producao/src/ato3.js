// ATO 3 — a virada: transformação, Coroa Montanha, a coroa, o título e "Em breve!" (77 a 114,5 s).
import {
  W,
  H,
  TAU,
  TINTA,
  Path2D,
  clamp,
  lerp,
  smooth,
  hash,
  tremor,
  mc,
  rgb,
  grad,
  gradR,
  suave,
  poli,
  arred,
  E,
  K,
  map,
  pulso,
  tela,
  sombraDe,
} from './nucleo.js';
import {
  linhasFoco,
  riscos,
  fundoVel,
  onda,
  poeira,
  brilho,
  vinheta,
  zoomBorrado,
  glitch,
  clarao,
  tingir,
  estrelaImpacto,
  duasCores,
  nuvem,
  raiosSol,
  raiosLeves,
  letreiro,
  comLuz,
  particulas,
  raio,
  aura,
} from './fx.js';
import { linha, curva, peca, capsula, cadeia, mao } from './boneco.js';
import { danicraft, pose, ROSTO, cabecaSolta, chapeuSolto } from './danicraft.js';
import { cachorro, poseC, ROSTO_C, cabecaCao, galope, galopeFrente, rabo, colar } from './cachorro.js';
import { amongo, poseA } from './amongo.js';
import { poseJ, corridaJ } from './jujuba.js';
import './rino.js';
import { PAD, giroW } from './cena3.js';
import { mundo, CEUS, COR3, pista, martelo, ilha, chances, cartelaFase, frase } from './arenas.js';
import { bocaFala } from './sala.js';
import { relogioGrande } from './ato1.js';
import { jj, bate, coroa } from './ato2.js';

const B = 0.4,
  PI = Math.PI;
export const ARCO = ['#ff2a3c', '#ff8a12', '#ffe01c', '#4dff2e', '#1cf0c8', '#1c8cff'];

// ------------------------------------------------------------------ efeitos da transformação
/** fita arco-íris enrolada em volta do personagem. lado -1 = pedaço de trás, 1 = pedaço da frente */
function fita(g, { cx, cy, R, alt, voltas = 2.2, fase = 0, larg = 66, lado = 1, k = 1, abre = 0, achat = 0.26, lw = 5 }) {
  const n = 72,
    corridas = [];
  let cur = null;
  for (let i = 0; i <= n; i++) {
    const u = i / n;
    if (u > k) break;
    const a = fase + u * voltas * TAU,
      r = R * (0.62 + 0.38 * Math.sin(u * PI)) * (1 + abre),
      p = [
        cx + Math.cos(a) * r,
        cy + alt * (0.5 - u) * (1 + abre * 0.6) + Math.sin(a) * r * achat,
        larg * Math.min(1, Math.sin(Math.min(1, u / Math.max(k, 0.01)) * PI) * 2.4 + 0.06),
      ];
    if (Math.sign(Math.sin(a)) === lado) {
      cur ??= [];
      cur.push(p);
    } else if (cur) {
      cur.push(p);
      corridas.push(cur);
      cur = null;
    }
  }
  if (cur) corridas.push(cur);
  for (const q of corridas) {
    if (q.length < 2) continue;
    const F = (f0, f1) => poli([...q.map((p) => [p[0], p[1] + p[2] * f0]), ...[...q].reverse().map((p) => [p[0], p[1] + p[2] * f1])]);
    const t = F(-0.5, 0.5);
    g.lineWidth = lw * 2;
    g.strokeStyle = lado > 0 ? '#ffffff' : '#7fb0ff';
    g.lineJoin = 'round';
    g.stroke(t);
    for (let j = 0; j < 6; j++) {
      g.fillStyle = lado > 0 ? ARCO[j] : mc(ARCO[j], '#2a1a8c', 0.42);
      g.fill(F(-0.5 + j / 6, -0.5 + (j + 1.06) / 6));
    }
  }
}
function fundoHenshin(g, t, [c0, c1, c2, c3] = ['#f0fdff', '#58ccff', '#2a50f0', '#250a8c'], cx = 960, cy = 540) {
  g.fillStyle = gradR(g, cx, cy, 40, 1250, [
    [0, c0],
    [0.24, c1],
    [0.6, c2],
    [1, c3],
  ]);
  g.fillRect(0, 0, W, H);
  g.save();
  g.globalCompositeOperation = 'lighter';
  raiosLeves(g, cx, cy, t * 0.5, 'rgba(255,255,255,.13)', 11);
  raiosLeves(g, cx, cy, -t * 0.32, 'rgba(255,255,255,.08)', 7);
  g.restore();
  for (let i = 0; i < 46; i++) {
    const v = 700 + hash(i + 3) * 2100,
      y = H + 80 - ((hash(i * 7) * 1300 + t * v) % (H + 260)),
      x = hash(i * 13 + 5) * W,
      r = (5 + hash(i + 9) * 17) * (0.7 + 0.3 * Math.sin(t * 20 + i));
    g.fillStyle = i % 4 ? '#ffffff' : ARCO[i % 6];
    g.beginPath();
    g.moveTo(x, y - r * 1.7);
    g.quadraticCurveTo(x, y, x + r, y);
    g.quadraticCurveTo(x, y, x, y + r * 1.7);
    g.quadraticCurveTo(x, y, x - r, y);
    g.quadraticCurveTo(x, y, x, y - r * 1.7);
    g.fill();
  }
  riscos(g, t, { ang: -PI / 2, n: 26, vel: 5200, alfa: 0.5, larg: [2, 7] });
}
/** patinha mostrando as almofadas */
function patinha(g, x, y, s, roll = 0) {
  g.save();
  g.translate(x, y);
  g.rotate(roll);
  g.scale(s, s);
  const c = new Path2D();
  c.ellipse(0, 24, 122, 104, 0, 0, TAU);
  capsula(c, [0, 60, 84], [0, 420, 96]);
  for (const [a, b, r] of [
    [-104, -66, 50],
    [-38, -120, 54],
    [38, -120, 54],
    [104, -66, 50],
  ])
    capsula(c, [a, b, r], [a * 0.6, b * 0.35, r]);
  peca(g, c, { cor: '#ffffff', som: '#b9b6de', luz: [-16, -18], lw: 7 });
  const rosa = { cor: '#ff8fbc', som: '#d8508f', luz: [-7, -8], lw: 5 },
    pt = suave([
      [-62, 66],
      [-56, 20],
      [-24, -8],
      [0, -14],
      [24, -8],
      [56, 20],
      [62, 66],
      [34, 84],
      [0, 74],
      [-34, 84],
    ]);
  peca(g, pt, rosa);
  for (const [a, b, r, q] of [
    [-104, -76, 24, 0.4],
    [-38, -132, 27, 0.12],
    [38, -132, 27, -0.12],
    [104, -76, 24, -0.4],
  ]) {
    const e = new Path2D();
    e.ellipse(a, b, r, r * 1.3, -q, 0, TAU);
    peca(g, e, rosa);
  }
  g.fillStyle = 'rgba(255,255,255,.75)';
  g.beginPath();
  g.ellipse(-24, 14, 17, 9, -0.5, 0, TAU);
  g.fill();
  g.restore();
}
const estouro = (g, x, y, k, c = ['#fff', '#fff3a0', '#ff5ab0'], r = 900) =>
  estrelaImpacto(g, x, y, r, Math.min(0.54, k * 2.4), { cores: c, n: 16, sem: 6, lw: 9, ang: k * 0.3 });
const onoma = (g, s, x, y, k, o = {}) =>
  letreiro(g, s, x, y, {
    fonte: 'Bangers',
    tam: 190,
    cor: '#fff',
    ang: -0.14,
    bordas: [
      [20, TINTA],
      [10, '#ff3f9a'],
    ],
    esc: E.outBack2(clamp(k * 6)),
    ...o,
  });

/** chão rachado brilhando em volta do ponto c */
function rachas(cn, c, k, { n = 11, r = 5.2, cor = '#8ff4ff' } = {}) {
  if (k <= 0) return;
  for (let i = 0; i < n; i++) {
    const a = (i / n) * TAU + hash(i + 2) * 0.5,
      L = r * (0.5 + hash(i) * 0.6) * E.outExpo(clamp(k * 5)),
      p = [[c[0], c[1] + 0.02, c[2]]];
    for (let j = 1; j <= 5; j++) {
      const b = a + (hash(i * 9 + j) - 0.5) * 0.6;
      p.push([c[0] + (Math.sin(b) * L * j) / 5, c[1] + 0.02, c[2] + (Math.cos(b) * L * j) / 5]);
    }
    cn.linha3(p, 9, '#1a0a3c');
    cn.linha3(p, 3.6, cor);
  }
}

// ------------------------------------------------------------------ 18. transformação
const AGACHA = (k = 0) =>
  poseC({
    raiz: [0, lerp(-44, -60, k), 0],
    peito: { incl: lerp(0.62, 0.3, k), lado: 0.06 },
    cab: { roll: lerp(0.34, -0.02, k), x: 8, y: lerp(14, 4, k), gy: 0.2 },
    dir: 1,
    pE: [-46, -16, 22],
    pD: [34, -16, -30],
    joE: [-0.7, -0.2, 1],
    joD: [0.8, 0, 0.7],
    peE: [-0.5, 0],
    peD: [0.7, 0.35],
    bE: { corpo: [-26, -13, 64] },
    bD: [58, -30, -34],
    cotE: [-1, -0.2, 0],
    cotD: [1, -0.4, 0],
    maoE: 'punho',
    maoD: 'aberta',
    rosto: { ...ROSTO_C.bravo },
    rabo: -0.5,
    orelha: 0.2,
  });
const cTransforma = {
  nome: 'transforma',
  dur: 6.4,
  sons: [
    [0, 'energia_sobe', 0.9],
    [0.98, 'tapa_relogio', 1],
    [1.2, 'explosao_luz', 0.9],
    [1.25, 'fitas', 0.7],
    [2.0, 'boing_magico', 0.9],
    [2.4, 'pof', 0.9],
    [2.8, 'swish', 0.9],
    [3.2, 'plim', 0.9],
    [3.6, 'explosao_luz', 0.8],
    [3.85, 'mergulho', 0.8],
    [4.0, 'pouso_heroi', 1],
    [4.8, 'brilho_oculos', 0.8],
    [5.2, 'uivo', 1],
  ],
  vozes: [
    [0.02, 'dani_modo'],
    [1.22, 'dani_ativar'],
  ],
  bloom: 0.26,
  f(g, c, t, T) {
    if (t < 0.8) {
      // levanta o relógio
      const k = E.outBack(clamp(t * 4)),
        tr = tremor(t, 4 + t * 14),
        fala = bocaFala(t, 0.02, 1.0);
      fundoVel(g, t, { ang: -PI / 2, cores: ['#0a0c4c', '#1430b0', '#1f7cf0', '#8ff0ff'], vel: 4200, n: 60 });
      g.fillStyle = gradR(g, 960, 1000, 60, 1200, [
        [0, 'rgba(180,250,255,.75)'],
        [0.5, 'rgba(60,160,255,.25)'],
        [1, 'rgba(20,0,90,.45)'],
      ]);
      g.fillRect(0, 0, W, H);
      aura(g, 930 + tr[0], 1090, 1150, 1080, t, { k: clamp(t * 4), alfa: 0.75 });
      comLuz(
        g,
        'vil',
        (q) =>
          danicraft(
            q,
            pose({
              rosto: { ...ROSTO.bravo, boca: 'grito', abre: 0.35 + fala * 0.6 },
              peito: { incl: -0.06, giro: -0.2 },
              bE: [-46, lerp(50, 20, k), 30],
              bD: { tela: [lerp(60, 74, k), lerp(-90, -236, k)], z: 40 },
              cotD: [1, 0.4, 0.2],
              maoD: 'punho',
              maoE: 'punho',
              pE: [-34, -17, 14],
              pD: [36, -17, -10],
              cab: { yaw: 0.1, pitch: -0.06 },
              cauda: { ang: -PI / 2 - 0.5, onda: 0.5, fase: t * 24, comp: 2 },
              vento: 0.5,
              hatY: 4 + 3 * Math.sin(t * 40),
            }),
            {
              x: 900 + tr[0],
              y: 1190 + tr[1],
              s: lerp(3.1, 3.35, t),
              yaw: 0.2,
              pitch: -0.12,
              persp: 760,
              t,
              relogio: 1,
              esvoaca: { ang: -PI / 2, k: 0.7 },
            },
          ),
        { rim: [{ cor: '#bffcff', dx: 0, dy: -11, alfa: 0.9 }] },
      );
      for (let i = 0; i < 3; i++)
        raio(g, 1170, 380, 1170 + Math.cos(i * 2.1 + Math.floor(t * 20)) * 620, 380 + Math.sin(i * 2.1 + Math.floor(t * 20)) * 460, {
          sem: i + Math.floor(t * 20) * 5,
          amp: 60,
          lw: 6,
        });
      particulas(g, 960, 1080, 1900, 1100, t, { n: 50, cor: '#bff8ff', r: 10, vel: 1.6 });
      linhasFoco(g, 960, 520, { r0: 640, n: 80, cor: '#ffffff', alfa: 0.7, sem: Math.floor(t * 20) });
      clarao(g, 1 - t * 9);
      return;
    }
    if (t < 1.2) {
      // a mão bate no relógio
      const u = t - 0.8,
        d = E.inExpo(clamp(u / 0.2)),
        bt = u > 0.2,
        tr = bt ? tremor(t, 44 * Math.exp(-(u - 0.2) * 9)) : [0, 0];
      g.fillStyle = gradR(g, 960, 540, 60, 1200, [
        [0, '#5fd0ff'],
        [0.5, '#1f4ae0'],
        [1, '#12087c'],
      ]);
      g.fillRect(0, 0, W, H);
      g.save();
      g.translate(960 + tr[0], 560 + tr[1]);
      g.scale(1.06 + u * 0.3, 1.06 + u * 0.3);
      relogioGrande(g, 0, 0, 1.1, T * 3, bt ? 1 : 0.7);
      g.restore();
      if (bt) {
        onda(g, 960, 560, 260 + (u - 0.2) * 6200, 60 * (1 - (u - 0.2) * 4), { cor: '#dffcff' });
        estrelaImpacto(g, 960, 560, 900, 0.18 + (u - 0.2) * 1.6, { cores: ['#ffffff', '#bff6ff', '#46b4ff'], n: 17, lw: 0, sem: 3 });
      }
      const hx = lerp(560, 900, d) + tr[0],
        hy = lerp(-420, 420, d) + tr[1];
      g.save();
      peca(
        g,
        cadeia([
          [hx - 620, hy - 760, 120],
          [hx - 120, hy - 150, 96],
        ]),
        { cor: '#8C01FE', som: '#4a0a9c', luz: [-26, -10], lw: 9 },
      );
      mao(g, 'aberta', hx - 60, hy - 80, 0.86, 9.6, 1, { cor: '#FFCE97', som: '#d98f72', luz: [-24, -20], lw: 9 });
      g.restore();
      linhasFoco(g, 960, 560, { r0: bt ? 480 : 640, n: 80, cor: '#fff', alfa: 0.85, sem: Math.floor(t * 26) });
      if (bt && u < 0.24) duasCores(g, [255, 255, 255], [20, 70, 220]);
      clarao(g, map(u, 0.24, 0.4, 0, 1));
      return;
    }
    if (t < 2.0) {
      // corpo de luz girando nas fitas
      const u = t - 1.2,
        br = E.outCubic(clamp(u * 2.6)),
        cy = 560 - 26 * Math.sin(u * 4),
        gi = 1.4 + 11 * E.outQuad(clamp(u / 0.8));
      fundoHenshin(g, T);
      aura(g, 960, 1010, 900, 1060, t, { k: 0.9, alfa: 0.55, cores: ['#4fa8ff', '#aef0ff', '#ffffff'] });
      const F = (lado) => {
        for (const [f, R, l] of [
          [0, 470, 62],
          [2.5, 600, 74],
        ])
          fita(g, { cx: 960, cy, R, alt: 900, fase: f + u * 9, larg: l, lado, k: clamp(u * 2.2), voltas: 2 });
      };
      F(-1);
      danicraft(
        g,
        pose({
          rosto: { boca: 'serio', olho: 'feliz' },
          chapeu: 1,
          hatY: 6 + u * 16,
          peito: { incl: -0.2 },
          cab: { pitch: -0.3 },
          bE: [-62, -14, 0],
          bD: [62, -20, 0],
          maoE: 'aberta',
          maoD: 'aberta',
          pE: [-14, -16, -6],
          pD: [16, -40, -26],
          peE: [-0.2, -0.8],
          peD: [0.2, -0.8],
          cauda: { ang: -0.6, onda: 0.4, fase: u * 20, comp: 1.6 },
          vento: 0.4,
        }),
        { x: 960, y: cy + 158 * 2.5, s: 2.5, yaw: gi, t, tom: (q) => mc(q, '#ffffff', br), tinta: mc(TINTA, '#3cb4ff', br), relogio: 1 },
      );
      F(1);
      brilho(g, 960, cy - 40, 760, 0.25 + 0.25 * Math.sin(u * 18), { rot: u, cor2: '#ffffff' });
      clarao(g, 1 - u * 6);
      return;
    }
    if (t < 2.4) {
      // orelhas!
      const u = t - 2.0,
        k = E.outBack2(clamp((u - 0.03) * 5.5)),
        dobra = E.outBack(clamp((u - 0.17) * 6)),
        sq = 1 + 0.12 * Math.sin(clamp(u * 5) * PI);
      fundoHenshin(g, T, ['#ffffff', '#ff9ed8', '#f03fa8', '#7a0a8c']);
      estouro(g, 960, 420, u, ['#ffffff', '#fff3a0', '#ffb02a'], 860);
      const s = 4.5;
      g.save();
      g.translate(960, 730);
      g.scale(s / Math.sqrt(sq), s * sq);
      for (const d of [-1, 1]) {
        const p0 = [d * 32, -40],
          a1 = -PI / 2 + d * 0.3,
          L1 = 44 * k,
          p1 = [p0[0] + Math.cos(a1) * L1, p0[1] + Math.sin(a1) * L1],
          a2 = lerp(-PI / 2 + d * 0.15, d > 0 ? 0.95 : PI - 0.95, dobra * 0.8 + 0.06 * Math.sin(u * 40)),
          L2 = 46 * k,
          p2 = [p1[0] + Math.cos(a2) * L2, p1[1] + Math.sin(a2) * L2];
        peca(
          g,
          cadeia(
            [
              [p0[0], p0[1], 15],
              [p1[0], p1[1], 17 * clamp(k)],
              [p2[0], p2[1], 10 * clamp(k)],
            ].map((q) => [q[0], q[1], Math.max(0.1, q[2])]),
          ),
          { cor: '#ffffff', som: '#a8dcff', luz: [-4, -5], lw: 2.6, tinta: '#2a5cd8' },
        );
      }
      g.restore();
      cabecaSolta(
        g,
        { olho: u > 0.2 ? 'aberto' : 'feliz', boca: 'oh', pup: 0.7 },
        { x: 960, y: 730, s, yaw: 0.1, chapeu: 0, tom: (q) => mc(q, '#ffffff', 0.93), tinta: '#2a5cd8', lw: 2.6 },
      );
      chapeuSolto(g, { x: 960 + u * 260, y: 440 - E.outQuad(clamp(u * 3)) * 400, s: s * 0.8, roll: u * 3.4, tom: (q) => mc(q, '#ffffff', 0.5) });
      onoma(g, 'POP!', 1500, 330, u - 0.03);
      clarao(g, 0.8 - u * 14);
      return;
    }
    if (t < 2.8) {
      // mão vira pata
      const u = t - 2.4,
        v = u > 0.1;
      fundoHenshin(g, T, ['#ffffff', '#ffe95a', '#ff9a1c', '#c0308c']);
      if (v) estouro(g, 900, 560, u - 0.08, ['#ffffff', '#ffb4de', '#ff3f9a'], 960);
      if (!v)
        mao(g, 'punho', 900, 760 - u * 900, -PI / 2, 15 + u * 20, 1, { cor: '#ffffff', som: '#bfe4ff', luz: [-30, -26], lw: 9, tinta: '#2a5cd8' });
      else {
        const k = E.outBack2(clamp((u - 0.1) * 5));
        patinha(g, 900, 610, 2.5 * (0.5 + 0.5 * k), 0.1 + 0.16 * Math.sin(u * 22) * Math.exp(-u * 5));
      }
      onoma(g, 'POF!', 1520, 320, u - 0.1, {
        bordas: [
          [20, TINTA],
          [10, '#ff7a1c'],
        ],
      });
      if (v && u < 0.14) clarao(g, 0.7);
      return;
    }
    if (t < 3.2) {
      // rabinho
      const u = t - 2.8,
        k = E.outBack2(clamp((u - 0.04) * 4.5));
      fundoHenshin(g, T, ['#ffffff', '#a8ff7a', '#1fc8a0', '#0a4a9c']);
      estouro(g, 860, 560, u, ['#ffffff', '#ffe95a', '#3cff9a'], 900);
      const reb = Math.sin(u * 46) * 0.05;
      cachorro(
        g,
        poseC({
          rosto: { ...ROSTO_C.feliz },
          peito: { lado: -0.14 + reb },
          dir: 1,
          bE: [-10, 30, 34],
          bD: [40, 20, 10],
          maoE: 'punho',
          maoD: 'punho',
          pE: [-24, -16, 4],
          pD: [22, -16, -4],
          rabo: -0.5 + Math.sin(u * 46) * 0.5,
          raboEsc: 2.5 * k,
          orelha: reb * 3,
          cauda: { ang: 0.5, onda: 0.4, fase: u * 24, comp: 1.5 },
        }),
        { x: 1010, y: 1080, s: 4.3, yaw: 0.5, lw: 2 },
      );
      for (const d of [-1, 1])
        curva(
          g,
          [
            [640 + d * 260, 400 - d * 20],
            [650 + d * 310, 500],
            [640 + d * 280, 610 + d * 20],
          ],
          9,
          '#ffffff',
        );
      onoma(g, 'SWISH!', 420, 270, u - 0.05, {
        bordas: [
          [20, TINTA],
          [10, '#10b88c'],
        ],
      });
      clarao(g, 0.7 - u * 14);
      return;
    }
    if (t < 3.6) {
      // os olhos abrem
      const u = t - 3.2,
        ab = u > 0.13,
        k = 1 + 0.05 * E.outExpo(clamp((u - 0.13) * 5)) + u * 0.05;
      fundoHenshin(g, T, ['#ffffff', '#9ff0ff', '#2f8cff', '#1a1aa0'], 960, 560);
      g.save();
      g.translate(960, 560);
      g.scale(k, k);
      peca(
        g,
        suave([
          [-620, 900, 1],
          [-420, 480],
          [-200, 330],
          [120, 330],
          [330, 470],
          [520, 900, 1],
        ]),
        { cor: '#ffffff', som: '#b9b6de', luz: [-30, -20], lw: 9 },
      );
      g.save();
      g.translate(-30, 372);
      g.scale(9, 9);
      colar(g, 0, 0, 27, { f: (q) => q, s: (q, z) => sombraDe(q, z), L: [-0.6, -0.8], lw: 1.4, tinta: TINTA });
      g.restore();
      cabecaCao(
        g,
        { ...(ab ? ROSTO_C.bravo : ROSTO_C.calmo), olho: ab ? undefined : 'fechado' },
        { x: 0, y: -40, s: 5.7, roll: -0.03, lw: 1.9, orelha: 0.1 + 0.24 * Math.sin(u * 26) * Math.exp(-u * 6), gx: 0.1, gy: 0.1 },
      );
      g.restore();
      if (ab) {
        brilho(g, 1130, 420, 420, pulso(u, 0.13, 0.36) * 1.1, { rot: 0.3 });
        brilho(g, 1110, 660, 230, pulso(u, 0.17, 0.36), { rot: 0.1 });
      }
      linhasFoco(g, 960, 540, { r0: 680, n: 70, cor: '#ffffff', alfa: 0.8, sem: Math.floor(t * 22) });
      clarao(g, 0.7 - u * 14);
      return;
    }
    if (t < 4.0) {
      // forma completa e mergulho
      const u = t - 3.6,
        e = E.outBack(clamp(u * 5)),
        sai = E.inQuad(clamp((u - 0.24) / 0.16));
      fundoHenshin(g, T);
      const F = (lado) => {
        for (const [f, R] of [
          [0, 480],
          [2.5, 640],
        ])
          fita(g, { cx: 960, cy: 540, R, alt: 900, fase: f + u * 12, larg: 74 * (1 - sai), lado, abre: sai * 2.4, voltas: 2 });
      };
      aura(g, 960, 1050, 1000, 1080, t, { k: e, alfa: 0.7, cores: ['#58b0ff', '#bff4ff', '#ffffff'] });
      F(-1);
      cachorro(
        g,
        poseC({
          rosto: ROSTO_C.grito,
          dir: 1,
          raiz: [0, -100, 0],
          peito: { incl: -0.18 },
          bE: [-52, -34, 22],
          bD: [50, -40, 22],
          maoE: 'punho',
          maoD: 'punho',
          pE: [-28, -34, 14],
          pD: [26, -50, -16],
          peE: [-0.6, 0.3],
          peD: [0.6, -0.4],
          rabo: 0.3,
          orelha: 0.4,
          cauda: { ang: -0.5, onda: 0.4, fase: u * 30, comp: 1.8 },
        }),
        { x: 960, y: 960 - 60 * e + sai * 900, s: 2.55 * e, yaw: 0.25, relogio: 1, smear: { ang: PI / 2, k: sai * 0.9 } },
      );
      F(1);
      brilho(g, 960, 420, 900, 0.7 * (1 - u * 2), { rot: u * 2 });
      clarao(g, 0.8 - u * 12);
      clarao(g, map(u, 0.32, 0.4, 0, 1));
      return;
    }
    if (t < 5.2) {
      // pouso de herói na base da montanha
      const u = t - 4.0,
        tr = tremor(t, 46 * Math.exp(-u * 6)),
        lev = smooth((u - 0.72) / 0.22),
        emp = E.outCubic(clamp(u * 2)),
        cn = mundo(g, 'epico', {
          pos: [lerp(-1.6, -0.7, E.outCubic(clamp(u))), 0.62, lerp(-5.0, -5.7, emp) + u * 0.4],
          alvo: [0.15, 1.55, 3],
          fov: 47,
          roll: lerp(0.09, 0.02, emp),
          dx: tr[0],
          dy: tr[1],
        });
      montanhaLonge(cn, T);
      ilha(cn, [0, 0, 0], 10, {
        cor: '#7a48e0',
        cor2: '#9a62f4',
        lado: '#4a26a8',
        aneis: [
          [1, '#7a48e0'],
          [0.92, '#a06cf8'],
          [0.7, '#6c3cd4'],
          [0.4, '#8a55ec'],
        ],
      });
      rachas(cn, [0, 0, 0], u);
      for (let i = 0; i < 11; i++) {
        const a = -1.15 + i * 0.23,
          r = 7 + (i % 2) * 1.1,
          rec = Math.exp(-u * 3.2);
        jj(
          cn,
          [Math.sin(a) * (r + rec * 1.2), rec * 0.5 * Math.abs(Math.sin(u * 9 + i)), Math.cos(a) * (r + rec * 1.2)],
          PI + a,
          poseJ({ incl: -0.42 * rec, bE: [-40, lerp(20, -44, rec), 10], bD: [40, lerp(20, -44, rec), 10], olho: 'susto' }),
          i + 1,
          { chao: 0 },
        );
      }
      cn.desenhar();
      const p = cn.p([0, 0, 0]),
        s = (p[2] / 100) * 1.16;
      onda(g, p[0], p[1], 1500 * E.outQuad(clamp(u * 1.6)), 44 * (1 - clamp(u * 1.6)), { achat: 0.2, cor: '#bff6ff', alfa: 0.95 });
      poeira(g, p[0], p[1] + 10, clamp(u * 1.05 + 0.08), {
        r: 120,
        esp: 720,
        n: 15,
        sobe: 70,
        cor: '#e6d4ff',
        som: '#9a78d8',
        tinta: '#2a1258',
        lw: 6,
      });
      aura(g, p[0], p[1] + 30, 640, 660, t, { k: clamp(1.1 - u * 0.5), alfa: 0.55 });
      comLuz(
        g,
        'vil',
        (q) =>
          cachorro(q, poseC(AGACHA(lev), { cauda: { ang: -2.5 - 0.2 * lev, onda: 0.42, fase: t * 13, comp: 2.1 } }), {
            x: p[0],
            y: p[1],
            s,
            yaw: 0.3,
            relogio: 0.9,
            luz: [0.3, -0.9],
          }),
        {
          tom: { cor: '#d8ccff', alfa: 0.5 },
          rim: [
            { cor: '#ffe6a0', dx: 9, dy: 7, alfa: 0.75 },
            { cor: '#9ff4ff', dx: -8, dy: 6, alfa: 0.9 },
          ],
        },
      );
      for (let i = 0; i < 12; i++) {
        const v = u * 1.5 + hash(i) * 0.1,
          a = -PI * (0.1 + 0.8 * hash(i + 4)),
          d = 500 * v * (0.7 + hash(i + 7));
        if (v < 1.1) {
          g.save();
          g.translate(p[0] + Math.cos(a) * d, p[1] + Math.sin(a) * d * 1.3 + 900 * v * v);
          g.rotate(v * 8 + i);
          peca(
            g,
            poli(
              [
                [-17, -12],
                [14, -18],
                [20, 9],
                [-8, 17],
              ].map((q) => [q[0] * (0.7 + hash(i)), q[1] * (0.7 + hash(i))]),
            ),
            { cor: '#8a55ec', som: '#3c1f80', luz: [-3, -4], lw: 4 },
          );
          g.restore();
        }
      }
      if (u > 0.78) brilho(g, p[0] + 60 * s, p[1] - 182 * s, 330, pulso(u, 0.78, 1.1), { rot: 0.2 });
      particulas(g, 960, 1080, 1900, 900, t, { n: 40, cor: '#bff6ff', r: 8, vel: 0.8 });
      if (u < 0.05) duasCores(g, [255, 255, 255], [70, 20, 190]);
      clarao(g, 0.9 - u * 9);
      vinheta(g, 0.4, '#0a0030');
      return;
    }
    // uivo
    const u = t - 5.2,
      z = lerp(1.0, 1.12, E.outCubic(clamp(u / 1.2))),
      abre = E.outExpo(clamp((u - 0.05) * 3)),
      tr = tremor(t, 9 * abre);
    g.fillStyle = grad(g, 0, 0, 0, H, [
      [0, '#0c0846'],
      [0.5, '#3a1e9c'],
      [1, '#a04ad0'],
    ]);
    g.fillRect(0, 0, W, H);
    for (let i = 0; i < 90; i++) {
      const x = hash(i) * W,
        y = hash(i + 50) * 760,
        r = 1.4 + hash(i + 7) * 2.8;
      g.globalAlpha = 0.5 + 0.5 * Math.sin(T * 4 + i);
      g.fillStyle = '#fff';
      g.beginPath();
      g.arc(x, y, r, 0, TAU);
      g.fill();
    }
    g.globalAlpha = 1;
    g.save();
    g.translate(W / 2 + tr[0], H / 2 + tr[1]);
    g.scale(z, z);
    g.translate(-W / 2, -H / 2);
    g.fillStyle = gradR(g, 1010, 440, 300, 900, [
      [0, 'rgba(255,244,190,.75)'],
      [0.4, 'rgba(255,190,220,.25)'],
      [1, 'rgba(120,60,220,0)'],
    ]);
    g.fillRect(-200, -200, W + 400, H + 400);
    g.fillStyle = '#fff4c4';
    g.beginPath();
    g.arc(1010, 440, 380, 0, TAU);
    g.fill();
    g.fillStyle = 'rgba(232,196,140,.55)';
    for (const [a, b, r] of [
      [-170, -120, 74],
      [120, 130, 96],
      [-60, 190, 46],
      [190, -150, 52],
      [30, -250, 38],
      [-260, 60, 40],
    ]) {
      g.beginPath();
      g.arc(1010 + a, 440 + b, r, 0, TAU);
      g.fill();
    }
    for (let i = 0; i < 5; i++) nuvem(g, -100 + i * 520 + u * 26, 900 + (i % 2) * 60, 1.1, i + 71, { cor: '#8a5ae0', som: '#4a2aa0' });
    peca(
      g,
      suave([
        [-300, 1400, 1],
        [-300, 1010, 1],
        [300, 980],
        [700, 930],
        [1010, 868],
        [1150, 866, 1],
        [1110, 960],
        [980, 1060],
        [900, 1400, 1],
      ]),
      { cor: '#2c1668', som: '#170a40', luz: [-10, -22], lw: 8 },
    ); // penhasco
    comLuz(
      g,
      'vil',
      (q) =>
        cachorro(
          q,
          poseC({
            rosto: { ...ROSTO_C.uivo, abre: 0.5 + 0.6 * abre },
            dir: 1,
            raiz: [0, -80, 0],
            peito: { incl: 0, lado: -0.16 * abre, est: 1 + 0.06 * abre },
            cab: { roll: lerp(0.3, -0.86, abre), x: lerp(4, -8, abre), y: lerp(6, -2, abre) },
            bE: [lerp(-20, -44, abre), lerp(50, 34, abre), -10],
            bD: [lerp(20, 34, abre), lerp(50, 40, abre), -14],
            maoE: 'punho',
            maoD: 'punho',
            pE: [-22, -16, 6],
            pD: [20, -16, -4],
            rabo: -0.2 + 0.1 * Math.sin(t * 20),
            orelha: 0.5 * abre,
            cauda: { ang: PI - 0.3, onda: 0.36, fase: t * 11, comp: 2.3 },
          }),
          { x: 960, y: 892, s: 2.15, yaw: 0.5, relogio: 0.8 },
        ),
      { tom: { cor: '#dcd2fb', alfa: 0.7 }, rim: [{ cor: '#fff6cc', dx: -9, dy: 7, alfa: 0.95 }] },
    );
    if (u > 0.06)
      for (let i = 0; i < 6; i++) {
        const v = (u * 1.7 - i * 0.16) % 1.1;
        if (v <= 0) continue;
        g.strokeStyle = `rgba(255,255,255,${0.9 * (1 - v / 1.1)})`;
        g.lineWidth = 22 * (1 - v * 0.8);
        g.lineCap = 'round';
        g.beginPath();
        g.arc(1080, 420, 70 + v * 1050, -1.42, -0.32);
        g.stroke();
      }
    g.restore();
    'AUUUUU!'.split('').forEach((l, i) => {
      const k = E.outBack(clamp((u - 0.1 - i * 0.055) * 7));
      if (k > 0)
        letreiro(g, l, 1210 + i * 98, 470 - i * 42 + Math.sin(u * 26 + i) * 7, {
          fonte: 'Bangers',
          tam: 120 + i * 17,
          cor: '#fff',
          ang: -0.36,
          esc: k,
          bordas: [
            [14, '#1a0a4c'],
            [6, '#34d0f5'],
          ],
        });
    });
    clarao(g, 0.8 - u * 12);
    clarao(g, map(u, 1.12, 1.2, 0, 1));
    vinheta(g, 0.35, '#0a0030');
  },
};

/** a Coroa Montanha lá no fundo */
export function montanhaLonge(cn, T, { p = [0, -6, 74], k = 1 } = {}) {
  cn.add(
    cn.prof(p),
    () => {
      for (let i = 0; i < 7; i++)
        cn.cil({
          c: [p[0], p[1] + i * 5.4 * k, p[2]],
          r: (22 - i * 3) * k,
          h: 5.4 * k,
          cor: i % 2 ? '#8a4ae0' : '#5a2ab8',
          topo: i % 2 ? '#ff8fd0' : '#ffc83c',
          padLado: (a, m, f) => {
            if (a % 6 < 3) f(0.22, 0.78, i % 2 ? '#a874f4' : '#7440d0');
          },
        });
      const q = cn.p([p[0], p[1] + 41 * k, p[2]]);
      if (q) {
        brilho(cn.g, q[0], q[1], 300, 0.8 + 0.2 * Math.sin(T * 6), { cor2: '#ffe27a', rot: T * 0.3 });
        coroa(cn.g, q[0], q[1], (q[2] * k) / 26, T);
      }
    },
    -4,
  );
}

// ------------------------------------------------------------------ 19. Coroa Montanha
/** cachorro galopando dentro da cena 3D (câmera de lado), com fantasmas de velocidade */
function caoCorre(cn, p, f, { incl = 0, rosto = ROSTO_C.bravo, e = 1.12, fant = 3, passo = 0.9, smear = 0.06, cauda, giro = 0, chao = null } = {}) {
  const y0 = chao ?? p[1];
  cn.add(cn.prof(p) + 0.05, () => cn.sombra([p[0], y0 + 0.02, p[2]], 1.0, 0.35));
  const q = cn.p(p);
  if (!q) return null;
  const s = (q[2] / 100) * e;
  cn.add(
    q[3],
    (g) => {
      for (let i = fant; i >= 0; i--) {
        const pp = cn.p([p[0], p[1] - i * passo * Math.tan(incl), p[2] - i * passo]);
        if (!pp) continue;
        g.save();
        if (i) g.globalAlpha = 0.34 * (1 - i / (fant + 1));
        g.translate(pp[0], pp[1]);
        if (giro) {
          g.translate(0, -90 * s);
          g.rotate(giro - i * 0.35);
          g.translate(0, 90 * s);
        }
        galope(g, f - i * 0.05, { s, incl, rosto, smear, cauda, ...(i ? { tom: (c) => mc(c, '#7fe6ff', 0.82), tinta: '#4fc4ff' } : {}) });
        g.restore();
      }
    },
    0.4,
  );
  return [q[0], q[1], s];
}
/** rastro de luz por uma lista de pontos da tela [x, y] (o último é a cabeça) */
function rastro(g, pts, larg, { cor = '#7fe8ff', miolo = '#ffffff', alfa = 1 } = {}) {
  if (pts.length < 2) return;
  const F = (k) => {
    const A = [],
      C = [];
    pts.forEach((p, i) => {
      const a = pts[Math.max(0, i - 1)],
        b = pts[Math.min(pts.length - 1, i + 1)],
        l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1,
        w = larg * k * (i / (pts.length - 1)) ** 1.3 * (p[2] ?? 1);
      A.push([p[0] - ((b[1] - a[1]) / l) * w, p[1] + ((b[0] - a[0]) / l) * w]);
      C.push([p[0] + ((b[1] - a[1]) / l) * w, p[1] - ((b[0] - a[0]) / l) * w]);
    });
    return poli([...A, ...C.reverse()]);
  };
  g.save();
  g.globalAlpha *= alfa;
  g.globalCompositeOperation = 'lighter';
  g.fillStyle = rgb(cor, 0.28);
  g.fill(F(2.4));
  g.fillStyle = rgb(cor, 0.6);
  g.fill(F(1.35));
  g.globalCompositeOperation = 'source-over';
  g.fillStyle = miolo;
  g.fill(F(0.7));
  g.restore();
}
/** cubo de dados corrompidos do AMONGO */
function cuboGlitch(cn, p, l, M, t, sem) {
  const f = Math.floor(t * 18) + sem * 7,
    cor = ['#ff2a6d', '#17e6ff', '#2a0a4c'][sem % 3];
  cn.add(cn.prof(p), () =>
    cn.caixa({
      c: p,
      t: [l, l, l],
      M,
      cor,
      r: 0.05,
      pad: (nome, q, c) => {
        for (let i = 0; i < 7; i++) {
          const u = hash(f + i * 3),
            v = hash(f * 3 + i),
            w = 0.12 + hash(i + f) * 0.4,
            h = 0.05 + hash(i * 5 + f) * 0.13;
          c.face([q(u, v), q(u + w, v), q(u + w, v + h), q(u, v + h)], ['#ffffff', '#ff8903', '#17e6ff', '#0a0414'][i % 4]);
        }
      },
    }),
  );
}
/** o placar vira cabeça de cachorro */
function placarFinal(g, T, k) {
  chances(g, 1, T);
  if (k <= 0) return;
  const e = E.outBack2(clamp(k * 3));
  g.save();
  g.translate(100, 192 - Math.abs(Math.sin(T * PI * 2.5)) ** 6 * 5);
  g.scale(e * 0.72, e * 0.72);
  g.fillStyle = '#34d0f5';
  g.beginPath();
  g.arc(0, 0, 84, 0, TAU);
  g.fill();
  g.lineWidth = 12;
  g.strokeStyle = '#fff';
  g.stroke();
  g.lineWidth = 5;
  g.strokeStyle = TINTA;
  g.beginPath();
  g.arc(0, 0, 91, 0, TAU);
  g.stroke();
  cabecaCao(g, ROSTO_C.bravo, { x: 4, y: 2, s: 1.0, lw: 2.4 });
  g.restore();
  if (k < 0.4) brilho(g, 100, 192, 260 * (1 - k), 1 - k * 2.5);
}

/** montanha vista de perto, andar por andar */
const ANDAR = (i) => ({ r: 25 - i * 3.3, y: i * 5.4 });
function montanhaPerto(cn, T, z) {
  for (let i = 0; i < 7; i++) {
    const a = ANDAR(i),
      c1 = [COR3.roxo, '#6a3fe0'][i % 2];
    cn.add(200 - i, () =>
      cn.cil({
        c: [0, a.y, z],
        r: a.r,
        h: 5.4,
        cor: c1,
        topo: i % 2 ? '#ff8fd0' : '#ffc83c',
        padLado: (n, m, f) => {
          if (n % 6 < 3) f(0.2, 0.8, i % 2 ? '#8a62f4' : '#b98cff');
          if (n % 12 === 9) f(0.3, 0.62, '#ffe27a');
        },
      }),
    );
    cn.add(199.8 - i, () =>
      cn.cil({
        c: [0, a.y + 4.3, z],
        r: a.r + 0.55,
        h: 1.15,
        cor: [COR3.rosa, COR3.amar, COR3.ciano][i % 3],
        topo: i % 2 ? '#ff8fd0' : '#ffc83c',
        padLado: (n, m, f) => {
          if (n % 4 < 2) f(0, 1, ['#ff9ad8', '#fff0a0', '#a8f4ff'][i % 3]);
        },
      }),
    );
    if (i > 0) {
      for (const s of [-1, 1]) {
        const ang = Math.sin(T * 4 + i + s) * 1.1,
          x = s * a.r * 0.45;
        cn.add(199.5 - i, () => {
          const cc = [x, a.y + 5.2, z - Math.sqrt(a.r * a.r - x * x) - 0.7],
            d = [Math.sin(ang), -Math.cos(ang), 0],
            fim = [cc[0] + d[0] * 3.1, cc[1] + d[1] * 3.1, cc[2]];
          cn.tubo(cc, fim, 0.22, '#fff6ff', { cor2: COR3.azul, n: 6 });
          cn.caixa({
            c: [fim[0], fim[1] - 0.6, fim[2]],
            t: [2.3, 1.3, 1.3],
            M: giroW(0, 0, ang),
            cor: i % 2 ? COR3.rosa : COR3.laranja,
            r: 0.2,
            pad: PAD.listras(5, '#fff6ff', ['frente']),
          });
        });
      }
      const v = (T * 0.35 + i * 0.3) % 1,
        bx = lerp(-a.r * 0.9, a.r * 0.9, i % 2 ? v : 1 - v);
      cn.add(199.4 - i, () =>
        cn.bola([bx, a.y + 6.4, z - Math.sqrt(Math.max(0, a.r * a.r - bx * bx)) + 2.2], 1.1, [COR3.ciano, COR3.verde, COR3.amar][i % 3]),
      );
    }
  }
}
const PISTA_COR = [
  ['#7a48e8', '#9468f6'],
  ['#ff5fb0', '#ff8ac8'],
];
const cMontanha = {
  nome: 'montanha',
  dur: 14.4,
  sons: [
    [0.05, 'coro', 0.8],
    [0.25, 'rastro_sobe', 0.9],
    [0.55, 'quique', 0.6, -0.4],
    [0.85, 'quique', 0.6, 0.4],
    [1.15, 'quique', 0.6, -0.3],
    [1.45, 'quique', 0.6, 0.3],
    [2.4, 'galope_cao', 0.9],
    [2.9, 'whoosh', 0.8],
    [3.55, 'whoosh', 0.9],
    [4.3, 'bola_estoura', 1],
    [4.8, 'galope_cao', 0.8],
    [5.2, 'glitch', 0.7],
    [5.6, 'glitch', 0.7],
    [6.0, 'risco_manga', 0.8],
    [6.85, 'latido', 1],
    [7.2, 'whoosh', 0.9],
    [7.6, 'choque', 1],
    [7.85, 'rajada', 1],
    [8.85, 'pancada_final', 1],
    [9.6, 'glitch_forte', 0.8],
    [9.6, 'cresce', 0.9],
    [10.4, 'soco_chao', 1],
    [10.8, 'galope_cao', 1],
    [12.0, 'silencio_carga', 0.8],
    [12.72, 'impacto_total', 1],
    [13.0, 'vidro', 0.8],
    [13.3, 'pixels', 0.8],
    [13.35, 'voando', 0.6],
    [13.8, 'estrelinha', 0.9],
  ],
  vozes: [
    [0.6, 'narrador_ultima'],
    [2.75, 'narrador_rapido'],
    [5.75, 'amongo_impossivel'],
    [8.75, 'narrador_forte'],
    [10.95, 'amongo_ei'],
    [12.0, 'dani_acabou'],
    [13.2, 'amongo_nao'],
  ],
  bloom: 0.26,
  f(g, c, t, T) {
    if (t < 2.4) {
      // a montanha inteira e o raio branco subindo em zigue-zague
      const k = E.io(clamp(t / 2.4)),
        v = map(t, 0.25, 2.35, 0, 0.8, E.inQuad),
        cn = mundo(
          g,
          'epico',
          { pos: [lerp(9, -4, k), lerp(5, 13, k), -40], alvo: [0, lerp(17, 24, k), 26], fov: 52, roll: lerp(-0.05, 0.03, k) },
          { nev: { cor: '#b050a8', z0: 60, z1: 200, max: 0.55 } },
        );
      raiosLeves(g, 960, 300, T * 0.12, 'rgba(255,226,150,.10)', 12);
      for (let i = 0; i < 9; i++)
        cn.nuvem([-44 + i * 11, -6 + (i % 2) * 3, 4 + (i % 3) * 5], 9, i + 21, { cor: '#c070d0', som: '#5a2c9c', topo: '#ffb0b8' });
      montanhaPerto(cn, T, 26);
      cn.desenhar();
      const topo = cn.p([0, 41, 26]);
      if (topo) {
        brilho(g, topo[0], topo[1], 420, 0.75 + 0.2 * Math.sin(T * 7), { cor2: '#ffe27a', rot: T * 0.4 });
        coroa(g, topo[0], topo[1], topo[2] / 24, T);
      }
      const Z = 8,
        onde = (q) => {
          const n = q * Z,
            i = Math.floor(n),
            f = n - i,
            y = q * 36,
            an = ANDAR(clamp(y / 5.4, 0, 6)),
            x = (i % 2 ? 1 - 2 * f : 2 * f - 1) * an.r * 0.72;
          return [x, y + 1.2 + Math.sin(f * PI) * 1.6, 26 - Math.sqrt(Math.max(0, an.r * an.r - x * x)) - 1.6];
        };
      if (v > 0.004) {
        const pts = [];
        for (let i = 0; i <= 26; i++) {
          const q = v - 0.2 * (1 - i / 26);
          if (q < 0) continue;
          const p = cn.p(onde(q));
          if (p) pts.push([p[0], p[1], 1]);
        }
        rastro(g, pts, 17);
        const h = pts[pts.length - 1];
        if (h) brilho(g, h[0], h[1], 150, 1, { rot: t * 6 });
        for (let i = 1; i < Z; i++) {
          const d = (v * Z - i) / 1.1;
          if (d > 0 && d < 1) {
            const p = cn.p(onde(i / Z));
            if (p) {
              estrelaImpacto(g, p[0], p[1], 90, d * 0.9, { cores: ['#fff', '#bff6ff', '#46b4ff'], n: 9, lw: 4, sem: i });
              onda(g, p[0], p[1], 130 * d, 9 * (1 - d));
            }
          }
        }
      }
      particulas(g, 960, 1080, 1900, 1100, t, { n: 40, cor: '#ffe9a8', r: 8, vel: 0.5 });
      vinheta(g, 0.45, '#0a0030');
      placarFinal(g, T, t - 0.75);
      cartelaFase(g, t - 0.1, 'CHANCE 5', 'CORRIDA FINAL: COROA MONTANHA', { dur: 2.2, cor: '#ff3f9a', y: 930 });
      clarao(g, 1 - t * 8);
      if (t > 2.28) zoomBorrado(g, c, 960, 440, (t - 2.28) * 5, 6);
      return;
    }
    if (t < 4.8) {
      // galope de lado: pula, gira e estoura a bola
      const u = t - 2.4,
        inc = 0.26,
        incl = Math.atan(inc),
        w = K(u, [
          [0, 0],
          [0.85, 0.85],
          [1.35, 1.0],
          [1.6, 1.25],
          [2.4, 2.05],
        ]),
        V = 22,
        zz = w * V,
        lento = pulso(u, 0.82, 1.42),
        salto = (a, d, h) => h * Math.max(0, Math.sin(PI * clamp((w - a) / d))),
        alt = salto(0.3, 0.34, 2.2) + salto(0.76, 0.42, 3.0),
        gira = smooth((w - 0.84) / 0.26) * TAU,
        tr = u > 1.9 ? tremor(t, 30 * Math.exp(-(u - 1.9) * 7)) : [0, 0],
        y = zz * inc;
      const cn = mundo(
        g,
        'epico',
        {
          pos: [lerp(10.5, 8.2, lento), y + 1.2 + alt * 0.3, zz + 1.2],
          alvo: [0, y + 1.7 + alt * 0.45, zz + 1.5],
          fov: 50,
          roll: -0.05 + 0.09 * lento,
          dx: tr[0],
          dy: tr[1] + Math.sin(t * 46) * 3,
        },
        { giro: -PI / 2 + zz * 0.006, nev: { cor: '#a848b0', z0: 30, z1: 120, max: 0.7 } },
      );
      pista(cn, { z0: zz - 24, z1: zz + 27, inc, larg: 9, cores: PISTA_COR });
      for (const zt of [18, 42]) martelo(cn, [-3.2, zt * inc + 6.4, zt], Math.sin(T * 5 + zt) * 1.1, { comp: 3.2 });
      for (let i = 0; i < 6; i++) {
        const zj = 5 + i * 8.5 + w * 5,
          pas = clamp((zz - zj) * 0.2, 0, 1);
        jj(
          cn,
          [-3.3 + (i % 2) * 0.8, zj * inc + Math.sin(pas * PI) * 0.8, zj],
          pas > 0 ? 0.5 + pas * 7 : 0,
          poseJ(corridaJ(t * 2.6 + i * 0.3), { olho: pas > 0 ? 'susto' : 'normal' }),
          i + 3,
          { chao: zj * inc },
        );
      }
      [
        [16.5, 1.45, COR3.ciano],
        [36, 1.8, COR3.verde],
        [71.5, 1.75, COR3.amar],
      ].forEach(([z0, rb, cor], i) => {
        const zb = z0 - 11 * w,
          est = i === 2 && zb < zz + 2.3;
        if (est) return;
        cn.add(cn.prof([0, zb * inc, zb]), () => {
          cn.sombra([0, zb * inc + 0.02, zb], rb * 0.8, 0.35);
          cn.bola([0, zb * inc + rb * 1.02, zb], rb, cor, {
            pinta: (q, R, n) => {
              q.save();
              q.rotate(-zb / rb);
              q.fillStyle = n('#ffffff');
              for (let j = 0; j < 3; j++) {
                q.rotate(TAU / 3);
                q.beginPath();
                q.moveTo(0, 0);
                q.arc(0, 0, R * 1.1, 0, TAU / 6);
                q.fill();
              }
              q.fillStyle = n(sombraDe(cor, 0.2));
              q.beginPath();
              q.arc(0, 0, R * 0.26, 0, TAU);
              q.fill();
              q.restore();
            },
          });
        });
      });
      const bate2 = u > 1.88,
        h = caoCorre(cn, [0, y + alt, zz], w * 3.5, {
          incl,
          rosto: bate2 && u < 2.15 ? ROSTO_C.grito : ROSTO_C.bravo,
          giro: gira < TAU - 0.01 && gira > 0.01 ? -gira : 0,
          chao: y,
          smear: 0.08 + 0.1 * (1 - lento),
          fant: 4,
        });
      cn.desenhar();
      if (h) {
        if (alt < 0.1)
          for (let k = 0; k < 4; k++) {
            const vv = (w * 5 + k / 4) % 1;
            poeira(g, h[0] - 90 * h[2] - vv * 300, h[1] + vv * 40, vv, {
              r: 34,
              esp: 110,
              n: 5,
              cor: '#f0d8ff',
              som: '#a880e0',
              tinta: '#2a1258',
              lw: 5,
              sem: k,
            });
          }
        if (bate2) {
          const k = (u - 1.88) / 0.52;
          estrelaImpacto(g, h[0] + 200, h[1] - 150, 560, k * 1.1, { sem: 5, n: 15 });
          for (let i = 0; i < 16; i++) {
            const a = hash(i) * TAU,
              d = k * (500 + hash(i + 3) * 700);
            g.save();
            g.translate(h[0] + 200 + Math.cos(a) * d - k * 260, h[1] - 150 + Math.sin(a) * d + 400 * k * k);
            g.rotate(a + k * 9);
            peca(
              g,
              suave([
                [-34, -14],
                [6, -30],
                [38, -6],
                [10, 26],
                [-28, 20],
              ]),
              { cor: i % 2 ? COR3.amar : '#ffffff', som: '#c98a2c', luz: [-5, -6], lw: 5 },
            );
            g.restore();
          }
        }
      }
      riscos(g, t, { ang: -incl, n: 54, vel: lerp(11000, 1800, lento), alfa: 0.8 - 0.4 * lento, comp: [400, 1500], larg: [2, 10] });
      if (lento > 0.02) {
        tingir(g, '#3a4cff', 0.2 * lento, 'multiply');
      }
      frase(g, u - 0.3, 'MAIS RÁPIDO.', { x: 960, y: 930, tam: 150, dur: 1.5, cor: '#ffffff', borda: '#1c6cff' });
      placarFinal(g, T, 9);
      if (u < 0.06) clarao(g, 0.8 - u * 13);
      if (u > 1.88 && u < 1.92) duasCores(g, [255, 255, 255], [90, 20, 190]);
      vinheta(g, 0.4, '#0a0030');
      return;
    }
    if (t < 7.2) {
      // galope de frente desviando dos cubos hackeados
      const u = t - 4.8,
        V = 20,
        zz = u * V,
        y = 0,
        via = K(u, [
          [0, 0],
          [0.3, 0],
          [0.5, -2.1, E.io],
          [0.72, -2.1],
          [0.94, 1.9, E.io],
          [1.2, 1.9],
          [1.42, -0.4, E.io],
          [2.0, 0, E.io],
        ]),
        dv =
          K(u + 0.02, [
            [0, 0],
            [0.3, 0],
            [0.5, -2.1, E.io],
            [0.72, -2.1],
            [0.94, 1.9, E.io],
            [1.2, 1.9],
            [1.42, -0.4, E.io],
            [2.0, 0, E.io],
          ]) - via,
        pulo = u > 1.86,
        kp = E.inQuad(clamp((u - 1.86) / 0.5)),
        cn = mundo(g, 'epico', {
          pos: [0, 0.9, zz + 5.4],
          alvo: [via * 0.25, 1.5, zz - 2],
          fov: 56,
          roll: via * -0.02 + dv * 0.4,
          dy: Math.sin(t * 44) * 5,
        });
      pista(cn, { z0: zz - 70, z1: zz + 7, larg: 9, cores: PISTA_COR });
      montanhaLonge(cn, T, { p: [0, -10, zz - 120], k: 1.2 });
      [
        [0.42, 0, 1.7],
        [0.8, -2.2, 2.0],
        [1.3, 2.0, 1.8],
        [1.62, -0.3, 1.5],
        [0.6, 3, 1.2],
        [1.05, -3.6, 1.3],
      ].forEach(([tq, x, l], i) => {
        const d = u - tq;
        if (d < -0.42) return;
        const zq = tq * V + 0.6;
        if (d < 0) {
          const q = 1 + d / 0.42;
          cuboGlitch(cn, [x * lerp(0.5, 1, q), lerp(9, 0, q * q), lerp(zz + 3.4, zq, q)], l, giroW(d * 9 + i, d * 7), t, i);
        } else
          for (let j = 0; j < 7; j++) {
            const a = hash(j + i * 7) * TAU,
              py = 0.3 + d * (6 + hash(j) * 5) - 18 * d * d;
            if (py < 0) continue;
            cuboGlitch(cn, [x + Math.cos(a) * d * 7, py, zq + Math.sin(a) * d * 5], l * 0.3, giroW(d * 8 + j, d * 9), t, i + j);
          }
        if (d > 0 && d < 0.3) {
          const p = cn.p([x, 0.2, zq]);
          if (p)
            cn.add(
              p[3],
              (q) => {
                onda(q, p[0], p[1], p[2] * 4 * (d / 0.3), 16 * (1 - d / 0.3), { achat: 0.3, cor: '#ff8ad0' });
                estrelaImpacto(q, p[0], p[1] - 20, p[2] * 1.6, d * 2.4, { cores: ['#fff', '#17e6ff', '#ff2a6d'], n: 11, sem: i });
              },
              0.3,
            );
        }
      });
      const p = cn.p([via, 0, zz]);
      if (p && !pulo) {
        const s = (p[2] / 100) * 1.25;
        cn.add(p[3], (q) => {
          cn.sombra([via, 0.02, zz], 0.8, 0.4);
          for (let i = 3; i > 0; i--) {
            const r = cn.p([via - dv * i * 9, 0, zz - i * 1.1]);
            if (r) {
              q.save();
              q.globalAlpha = 0.2;
              galopeFrente(q, u * 3.3 - i * 0.05, { x: r[0], y: r[1], s: (r[2] / 100) * 1.25, tom: (z) => mc(z, '#7fe6ff', 0.85), tinta: '#4fc4ff' });
              q.restore();
            }
          }
          q.save();
          q.translate(p[0], p[1]);
          q.rotate(dv * 2.2);
          galopeFrente(q, u * 3.3, {
            s,
            rosto: ROSTO_C.bravo,
            dir: via > 0.5 ? -1 : 1,
            cauda: { ang: -0.5 - dv * 6, onda: 0.4, fase: t * 20, comp: 2 },
          });
          q.restore();
        });
      }
      cn.desenhar();
      linhasFoco(g, 960, 470, { r0: 560, n: 90, cor: '#ffffff', alfa: 0.75, sem: Math.floor(t * 22) });
      if (pulo) {
        const s = lerp(2.2, 9.5, kp),
          px = lerp(p ? p[0] : 960, 960, kp);
        fundoVel(g, t, { ang: -PI / 2, cores: ['#1a0a5c', '#3a24c0', '#3f8cff', '#c8f6ff'], vel: 6200 });
        aura(g, px, lerp(900, 1500, kp), 900 * s * 0.3, 900 * s * 0.3, t, { alfa: 0.6 });
        galopeFrente(g, 0.02 + kp * 0.1, {
          x: px,
          y: lerp(880, 1640, kp),
          s,
          rosto: ROSTO_C.grito,
          cauda: { ang: -0.9, onda: 0.4, fase: t * 24, comp: 2.2 },
        });
        linhasFoco(g, 960, 480, { r0: 620, n: 90, cor: '#ffffff', alfa: 0.95, sem: Math.floor(t * 26), larg: 1.4 });
        clarao(g, map(u, 2.28, 2.4, 0, 1));
      }
      // quadro de mangá: AMONGO perdendo a calma
      const q = E.outExpo(clamp((u - 0.86) * 4)) * (1 - E.inExpo(clamp((u - 1.66) * 5)));
      if (q > 0.01 && !pulo) {
        const dx = (1 - q) * 1300,
          fala = bocaFala(t, 5.75, 6.7);
        g.save();
        const pn = poli([
          [1130 + dx, -40],
          [2000 + dx, -40],
          [2000 + dx, 640],
          [900 + dx, 760],
        ]);
        g.lineWidth = 34;
        g.strokeStyle = TINTA;
        g.stroke(pn);
        g.lineWidth = 20;
        g.strokeStyle = '#fff';
        g.stroke(pn);
        g.clip(pn);
        g.translate(dx, 0);
        fundoVel(g, t, { ang: 0.4, cores: ['#5a0018', '#c01030', '#ff5a1c', '#ffd23c'], vel: 3800 });
        const tr = tremor(t, 10);
        amongo(
          g,
          poseA({
            rosto: { olho: 'furia', boca: 'raiva', abre: 0.5 + fala * 0.5 },
            bE: [-20, 10, 60],
            bD: [30, 0, 60],
            maoE: 'punhoA',
            maoD: 'punhoA',
          }),
          { x: 1500 + tr[0], y: 1290 + tr[1], s: 4.5, yaw: -0.25, t },
        );
        linhasFoco(g, 1490, 380, { r0: 380, r1: 900, n: 60, cor: TINTA, alfa: 0.7, sem: Math.floor(t * 18) });
        g.restore();
      }
      placarFinal(g, T, 9);
      if (u < 0.06) clarao(g, 0.7 - u * 12);
      vinheta(g, 0.35, '#0a0030');
      return;
    }
    if (t < 9.6) {
      // o choque
      const u = t - 7.2,
        fundo = (k = 0) => {
          g.fillStyle = '#0a0a3c';
          g.fillRect(0, 0, W, H);
          g.save();
          g.beginPath();
          g.moveTo(-10, -10);
          g.lineTo(1100, -10);
          g.lineTo(820, H + 10);
          g.lineTo(-10, H + 10);
          g.clip();
          fundoVel(g, t, { ang: 0, cores: ['#0c1a7c', '#1c50e0', '#46b4ff', '#eaffff'], vel: 7200 });
          g.restore();
          g.save();
          g.beginPath();
          g.moveTo(1100, -10);
          g.lineTo(W + 10, -10);
          g.lineTo(W + 10, H + 10);
          g.lineTo(820, H + 10);
          g.clip();
          fundoVel(g, t, { ang: PI, cores: ['#4a0820', '#c0301c', '#ff8903', '#ffe27a'], vel: 7200, sem: 5 });
          g.restore();
          g.fillStyle = '#ffffff';
          g.fill(
            poli([
              [1090, -10],
              [1110, -10],
              [830 + 14 * Math.sin(t * 50), H + 10],
              [810, H + 10],
            ]),
          );
          void k;
        };
      if (u < 0.4) {
        const e = E.inQuad(u / 0.4),
          xD = lerp(-300, 560, e),
          xA = lerp(2300, 1400, e);
        fundo();
        for (let i = 2; i >= 0; i--) {
          g.globalAlpha = i ? 0.25 : 1;
          cachorro(
            g,
            poseC({
              rosto: ROSTO_C.grito,
              dir: 1,
              raiz: [0, -78, 0],
              peito: { incl: 0.4, lado: 0.42 },
              bE: [-50, 10, -20],
              bD: { corpo: [30, -120, -60] },
              maoE: 'punho',
              maoD: 'punho',
              pE: [-46, -20, -20],
              pD: [40, -40, 20],
              cab: { roll: 0.05, x: 10 },
              orelha: 0.6,
              cauda: { ang: PI, onda: 0.4, fase: t * 26, comp: 2.4 },
            }),
            { x: xD - i * 90, y: 930, s: 2.9, yaw: 0.7, relogio: 1 },
          );
          amongo(
            g,
            poseA({
              rosto: { olho: 'furia', boca: 'raiva', abre: 1 },
              incl: 0.3,
              lado: -0.2,
              bE: [-40, -10, -40],
              bD: [44, -20, -30],
              maoE: 'punhoA',
              maoD: 'punhoA',
              pE: [-40, -10, 20],
              pD: [40, -26, -20],
            }),
            { x: xA + i * 90, y: 960, s: 3.0, yaw: -0.7, t },
          );
        }
        g.globalAlpha = 1;
        linhasFoco(g, 960, 520, { r0: 480, n: 70, cor: '#fff', alfa: 0.8, sem: Math.floor(t * 24) });
        clarao(g, 0.7 - u * 9);
        return;
      }
      if (u < 0.66) {
        // punho contra pata, tempo parado
        const v = u - 0.4,
          tr = tremor(t, 26 * Math.exp(-v * 5)),
          z = 1.04 + v * 0.3;
        g.save();
        g.translate(960 + tr[0], 540 + tr[1]);
        g.scale(z, z);
        g.translate(-960, -540);
        fundo();
        estrelaImpacto(g, 960, 520, 760, 0.3 + v * 0.6, { cores: ['#fff', '#bff6ff', '#ffd23c'], n: 19, sem: 2, lw: 10 });
        peca(
          g,
          cadeia([
            [-120, 760, 120],
            [560, 560, 84],
          ]),
          { cor: '#ffffff', som: '#b9b6de', luz: [-20, -30], lw: 10 },
        );
        mao(g, 'punho', 610, 545, -0.12, 13, 1, { cor: '#ffffff', som: '#b9b6de', luz: [-26, -30], lw: 10 });
        peca(
          g,
          cadeia([
            [2060, 740, 170],
            [1370, 560, 130],
          ]),
          { cor: '#FF8903', som: '#b04a10', luz: [-26, -40], lw: 10 },
        );
        mao(g, 'punho', 1330, 548, PI + 0.1, 16, -1, { cor: '#FF8903', som: '#b04a10', luz: [-34, -36], lw: 10 });
        for (let i = 0; i < 6; i++) {
          const a = hash(i + Math.floor(t * 24) * 5) * TAU;
          raio(g, 960, 520, 960 + Math.cos(a) * 900, 520 + Math.sin(a) * 640, { sem: i + Math.floor(t * 24) * 3, amp: 90, lw: 8 });
        }
        g.restore();
        onda(g, 960, 520, v * 4600, 60 * (1 - v * 3), { cor: '#ffffff' });
        if (v < 0.045) duasCores(g, [255, 255, 255], [16, 10, 40]);
        else if (v < 0.09) duasCores(g, [255, 220, 70], [140, 0, 40]);
        else if (v < 0.13) duasCores(g, [190, 245, 255], [20, 50, 200], { inv: true });
        return;
      }
      if (u < 1.62) {
        // rajada de golpes
        const v = u - 0.66,
          fr = Math.floor(t * 30),
          tr = tremor(t, 20),
          z = 1 + v * 0.12,
          av = map(v, 0.35, 0.96, 0, 1);
        g.save();
        g.translate(960 + tr[0], 540 + tr[1]);
        g.scale(z, z);
        g.translate(-960, -540);
        fundo();
        const xD = lerp(420, 560, av),
          xA = lerp(1500, 1610, av);
        cachorro(
          g,
          poseC({
            rosto: ROSTO_C.grito,
            dir: 1,
            raiz: [0, -76, 0],
            peito: { incl: 0.3, lado: 0.3 },
            bE: [-30, 10, 20],
            bD: [40, -10, 30],
            maoE: 'punho',
            maoD: 'punho',
            pE: [-40, -16, -10],
            pD: [34, -16, 16],
            cab: { roll: 0.05 + 0.05 * Math.sin(t * 60) },
            orelha: 0.5,
            cauda: { ang: PI + 0.1, onda: 0.4, fase: t * 26, comp: 2.2 },
          }),
          { x: xD, y: 990, s: 2.75, yaw: 0.6, relogio: 1 },
        );
        amongo(
          g,
          poseA({
            rosto: { olho: av > 0.4 ? 'susto' : 'furia', boca: av > 0.4 ? 'susto' : 'raiva', abre: 0.8 },
            incl: lerp(0.15, -0.2, av),
            bE: [-40, 0, 40],
            bD: [40, 0, 40],
            maoE: 'punhoA',
            maoD: 'punhoA',
          }),
          { x: xA, y: 1010, s: 2.8, yaw: -0.5, t },
        );
        for (let i = 0; i < 15; i++) {
          const cao = i % 5 < lerp(2.6, 4, av),
            id = fr * 17 + i * 31,
            x = lerp(cao ? 760 : 1160, cao ? 1330 : 700, hash(id) * (cao ? 1 : 1 - av * 0.5)),
            yy = 220 + hash(id + 1) * 620,
            a = (cao ? 0 : PI) + (hash(id + 2) - 0.5) * 0.7,
            e = 7 + hash(id + 3) * 4.5;
          g.save();
          g.globalAlpha = 0.9;
          const l = 420,
            cx = Math.cos(a),
            sy = Math.sin(a),
            gr = g.createLinearGradient(x - cx * l, yy - sy * l, x, yy);
          gr.addColorStop(0, cao ? 'rgba(255,255,255,0)' : 'rgba(255,137,3,0)');
          gr.addColorStop(1, cao ? 'rgba(230,250,255,.95)' : 'rgba(255,160,40,.95)');
          g.fillStyle = gr;
          g.fill(
            poli([
              [x - cx * l, yy - sy * l],
              [x - sy * e * 8, yy + cx * e * 8],
              [x + sy * e * 8, yy - cx * e * 8],
            ]),
          );
          mao(
            g,
            'punho',
            x,
            yy,
            a,
            e,
            cao ? 1 : -1,
            cao ? { cor: '#ffffff', som: '#b9b6de', luz: [-14, -16], lw: 7 } : { cor: '#FF8903', som: '#b04a10', luz: [-14, -16], lw: 7 },
          );
          if (hash(id + 5) < 0.45)
            estrelaImpacto(g, x + cx * e * 26, yy + sy * e * 26, 130 + hash(id + 6) * 130, 0.28, { sem: id % 97, n: 10, lw: 6 });
          g.restore();
        }
        g.restore();
        linhasFoco(g, 960, 520, { r0: 560, n: 80, cor: '#fff', alfa: 0.7, sem: fr });
        if (fr % 9 === 0) duasCores(g, [255, 255, 255], [30, 10, 60]);
        return;
      }
      // gancho final
      const v = u - 1.62,
        hit = v < 0.12,
        sobe = E.outQuad(clamp((v - 0.12) / 0.66)),
        tr = tremor(t, 30 * Math.exp(-v * 5));
      fundoVel(g, t, { ang: -PI / 2 + 0.2, cores: ['#0c1a7c', '#2a5cf0', '#58c4ff', '#f0ffff'], vel: hit ? 600 : 8200, n: 70 });
      g.save();
      g.translate(tr[0], tr[1]);
      estrelaImpacto(g, 1110, 430, 760 * (1 + v * 0.25), Math.min(0.54, 0.3 + v * 0.8), {
        cores: ['#fff', '#fff3a0', '#ff8a1c'],
        n: 17,
        sem: 12,
        lw: 9,
      });
      amongo(
        g,
        poseA({
          rosto: { olho: 'x', boca: 'susto', abre: 1 },
          incl: -0.4,
          lado: 0.1,
          bE: [-60, -30, 0],
          bD: [60, -40, 0],
          maoE: 'aberta',
          maoD: 'aberta',
          pE: [-50, -20, 20],
          pD: [50, -10, -10],
          bloco: 10 + sobe * 60,
        }),
        {
          x: 1220 + sobe * 260,
          y: 1000 - sobe * 1150,
          s: lerp(2.9, 1.5, sobe),
          yaw: -0.4,
          roll: 0.35 + sobe * 3.2,
          t,
          smear: { ang: -1.2, k: hit ? 0.5 : 0.15 },
        },
      );
      cachorro(
        g,
        poseC({
          rosto: ROSTO_C.grito,
          dir: 1,
          raiz: [0, -96, 0],
          peito: { incl: -0.1, lado: 0.12, est: 1.12 },
          bE: [-44, 34, 10],
          bD: { tela: [92, -262], z: 40 },
          maoE: 'punho',
          maoD: 'punho',
          maoEsc: 1.5,
          pE: [-22, -16, 6],
          pD: [26, -40, 14],
          peD: [0.7, -0.4],
          cab: { roll: -0.24, x: -6 },
          orelha: 0.7,
          rabo: 0.4,
          cauda: { ang: PI / 2 + 0.6, onda: 0.4, fase: t * 24, comp: 2.2 },
        }),
        { x: 760, y: 1010 - 50 * sobe, s: 2.9, yaw: 0.45, relogio: 1 },
      );
      g.restore();
      riscos(g, t, { ang: -PI / 2 + 0.2, n: 40, vel: 8000, alfa: 0.7, larg: [2, 9] });
      frase(g, v - 0.06, 'MAIS FORTE.', { x: 960, y: 900, tam: 170, dur: 0.75, cor: '#ffffff', borda: '#ff3f1c' });
      if (v < 0.045) duasCores(g, [255, 255, 255], [20, 10, 60]);
      else if (v < 0.09) duasCores(g, [255, 236, 120], [30, 40, 190]);
      return;
    }
    if (t < 10.8) {
      // MODO GIGANTE
      const u = t - 9.6,
        passo2 = u < 0.2 ? 0 : u < 0.4 ? 0.35 : u < 0.6 ? 0.7 : 1,
        k = lerp(passo2, 1, 0) + (u < 0.6 ? 0.04 * Math.sin(t * 90) : 0),
        sg = lerp(1.6, 5.4, k),
        soca = E.inQuint ? 0 : E.inExpo(clamp((u - 0.7) / 0.12)),
        bateu = u > 0.82,
        tr = tremor(t, bateu ? 50 * Math.exp(-(u - 0.82) * 5) : 6 + 10 * k);
      g.drawImage(CEUS.epico(), -390, -260 - 40 * k, 2700, 1500);
      raiosLeves(g, 1240, 200, t * 0.2, 'rgba(255,60,60,.16)', 10);
      for (let i = 0; i < 4; i++)
        raio(g, 300 + i * 460, -20, 200 + i * 520 + (hash(Math.floor(t * 9) + i) - 0.5) * 300, 620, {
          sem: Math.floor(t * 12) * 3 + i,
          amp: 90,
          lw: 5,
          cor: '#ffd0ff',
          brilhoCor: '#ff3f9a',
          alfa: hash(Math.floor(t * 12) + i * 7) < 0.4 ? 1 : 0,
        });
      g.save();
      g.translate(tr[0], tr[1]);
      const mx = lerp(620, 520, soca),
        my = lerp(150, 900, soca),
        yp = 1280 + 250 * k;
      comLuz(
        g,
        'vil',
        (q) =>
          amongo(
            q,
            poseA({
              rosto: { olho: 'furia', boca: 'risada', abre: 0.6 + 0.4 * Math.abs(Math.sin(t * 19)), py: 0.8 },
              bE: k >= 1 || u > 0.55 ? { tela: [(mx - 1260) / sg, (my - yp) / sg], z: 120 } : [-40, -10, 50],
              maoE: 'punhoA',
              maoEsc: 1.15,
              bD: [50, 30, 30],
              maoD: 'punhoA',
              incl: 0.12 + 0.12 * soca,
            }),
            { x: 1260, y: yp, s: sg, yaw: -0.35, pitch: -0.22, persp: 620, t },
          ),
        { tom: { cor: '#ffb0c8', alfa: 0.4 }, rim: [{ cor: '#ff4f7a', dx: 12, dy: 6, alfa: 0.9 }] },
      );
      peca(
        g,
        arred(
          [
            [-200, 930],
            [2200, 930],
            [2200, 1300],
            [-200, 1300],
          ],
          30,
        ),
        { cor: '#7a48e8', som: '#3c1f90', luz: [0, -70], lw: 10 },
      );
      g.save();
      g.beginPath();
      g.rect(-200, 935, 2400, 66);
      g.clip();
      g.fillStyle = '#9468f6';
      for (let i = 0; i < 14; i++)
        g.fill(
          poli([
            [i * 190 - 200, 930],
            [i * 190 - 110, 930],
            [i * 190 - 150, 1010],
            [i * 190 - 240, 1010],
          ]),
        );
      g.restore();
      const pula = E.outQuad(clamp((u - 0.74) / 0.42)),
        dx = lerp(330, 560, pula),
        dy = 940 - Math.sin(pula * PI * 0.62) * 560;
      if (bateu) {
        const v = u - 0.82;
        estrelaImpacto(g, 520, 930, 520, v * 2.2, { cores: ['#fff', '#ffd0e8', '#ff3f7a'], n: 15, sem: 4 });
        poeira(g, 520, 950, clamp(v * 2 + 0.05), { r: 110, esp: 560, n: 13, cor: '#e6d4ff', som: '#9a78d8', tinta: '#2a1258', lw: 6 });
        for (let i = 0; i < 14; i++) {
          const a = -PI * (0.1 + 0.8 * hash(i)),
            d = v * (900 + hash(i + 3) * 900);
          g.save();
          g.translate(520 + Math.cos(a) * d, 930 + Math.sin(a) * d + 1900 * v * v);
          g.rotate(v * 9 + i);
          peca(
            g,
            poli([
              [-40, -26],
              [30, -40],
              [46, 20],
              [-20, 38],
            ]),
            { cor: i % 2 ? '#7a48e8' : '#9468f6', som: '#3c1f90', luz: [-6, -8], lw: 6 },
          );
          g.restore();
        }
      }
      cachorro(
        g,
        pula > 0.02
          ? poseC({
              rosto: ROSTO_C.bravo,
              dir: 1,
              raiz: [0, -90, 0],
              peito: { incl: 0.2, lado: 0.3 },
              bE: [-46, -20, 10],
              bD: [46, -40, 10],
              maoE: 'punho',
              maoD: 'punho',
              pE: [-36, -40, 10],
              pD: [34, -60, 0],
              peE: [-0.4, -0.6],
              peD: [0.4, -0.3],
              orelha: 0.6,
              cauda: { ang: PI / 2 + 0.7, onda: 0.4, fase: t * 22, comp: 2.2 },
            })
          : poseC({
              rosto: ROSTO_C.rosnar,
              dir: 1,
              raiz: [0, -66, 0],
              peito: { incl: 0.3 },
              bE: [-30, 30, 20],
              bD: [34, 26, 24],
              maoE: 'punho',
              maoD: 'punho',
              pE: [-38, -16, -8],
              pD: [36, -16, 14],
              cab: { roll: -0.2 },
              cauda: { ang: PI - 0.2, onda: 0.35, fase: t * 16, comp: 2 },
            }),
        { x: dx, y: dy, s: 1.35, yaw: 0.5, relogio: 1, roll: pula * 0.4 },
      );
      g.restore();
      if (u < 0.62 || hash(Math.floor(t * 20)) < 0.3) glitch(g, c, u < 0.62 ? 0.7 : 0.3, Math.floor(t * 20));
      if (u < 0.62) {
        letreiro(g, 'MODO GIGANTE.EXE', 960, 190, {
          fonte: 'VT323',
          tam: 150,
          cor: '#5bff8a',
          bordas: [[14, '#031408']],
          alfa: Math.floor(t * 16) % 3 ? 1 : 0.4,
        });
      }
      if (bateu && u < 0.87) duasCores(g, [255, 255, 255], [110, 0, 70]);
      clarao(g, 0.6 - u * 10);
      vinheta(g, 0.5, '#1a0020');
      return;
    }
    if (t < 12.0) {
      // correndo pelo braço do gigante
      const u = t - 10.8,
        k = u / 1.2,
        tr = tremor(t, 9),
        z = lerp(1, 1.12, k),
        ang = -0.5,
        P = (q) => [lerp(-260, 1420, q), lerp(1225, 462, q)];
      g.drawImage(CEUS.epico(), -300 - k * 420, -330 + k * 160, 2700, 1500);
      raiosLeves(g, 1500, 200, t * 0.3, 'rgba(255,220,140,.14)', 12);
      riscos(g, t, { ang, n: 40, vel: 9000, alfa: 0.7, larg: [2, 9] });
      g.save();
      g.translate(960 + tr[0], 540 + tr[1]);
      g.scale(z, z);
      g.translate(-960, -540);
      const olhoX = lerp(-1, 0.2, k),
        sus = u > 0.42;
      comLuz(
        g,
        'vil',
        (q) =>
          amongo(
            q,
            poseA({
              rosto: { olho: sus ? 'susto' : 'furia', boca: sus ? 'susto' : 'raiva', abre: 0.7 + 0.3 * Math.sin(t * 30), px: olhoX * 0.8, py: 0.15 },
              bE: [-30, 60, 0],
              maoE: 'punhoA',
              bD: [40, 40, 20],
              olhar: -0.15,
            }),
            { x: 1650, y: 1560 - k * 40, s: 6.2, yaw: -0.5, roll: 0.06, t },
          ),
        { rim: [{ cor: '#ffe6a0', dx: 14, dy: 9, alfa: 0.8 }] },
      );
      peca(
        g,
        cadeia([
          [-420, 1420, 250],
          [560, 960, 200],
          [1390, 640, 178],
        ]),
        { cor: '#FF8903', som: '#b04a10', luz: [-26, -74], lw: 12 },
      );
      for (let i = 0; i < 7; i++) {
        const q = (((i / 7 - u * 1.6) % 1) + 1) % 1,
          p = P(q);
        curva(
          g,
          [
            [p[0] - 30, p[1] + 40],
            [p[0] + 26, p[1] + 90],
            [p[0] + 40, p[1] + 170],
          ],
          8,
          'rgba(140,50,0,.55)',
        );
      }
      const q0 = lerp(0.12, 0.66, E.inQuad(k) * 0.6 + k * 0.4),
        p = P(q0),
        s = 1.7;
      rastro(
        g,
        Array.from({ length: 12 }, (_, i) => {
          const r = P(q0 - 0.42 * (1 - i / 11));
          return [r[0] - 60, r[1] - 120 + Math.sin(i * 1.3 + t * 30) * 5];
        }),
        46,
        { alfa: 0.75 },
      );
      for (let i = 3; i >= 0; i--) {
        const r = P(q0 - i * 0.045);
        g.save();
        if (i) g.globalAlpha = 0.28;
        galope(g, u * 4.2 - i * 0.05, {
          x: r[0],
          y: r[1] - 8,
          s,
          incl: 0.46,
          rosto: ROSTO_C.bravo,
          smear: 0.12,
          ...(i ? { tom: (c2) => mc(c2, '#7fe6ff', 0.82), tinta: '#4fc4ff' } : {}),
        });
        g.restore();
      }
      for (let j = 0; j < 4; j++) {
        const v = (u * 5 + j / 4) % 1;
        poeira(g, p[0] - 170 - v * 260, p[1] + v * 130, v, { r: 34, esp: 110, n: 5, cor: '#ffe0b0', som: '#d98a4a', lw: 5, sem: j });
      }
      if (sus)
        for (let i = 0; i < 4; i++) {
          const v = (u * 1.6 + i * 0.27) % 1,
            x = 1690 + i * 78,
            y = 60 + v * 210;
          peca(
            g,
            suave([
              [x, y - 26, 1],
              [x + 15, y + 6],
              [x, y + 20],
              [x - 15, y + 6],
            ]),
            { cor: '#bfefff', som: '#5ab4f0', luz: [-3, -4], lw: 5 },
          );
        }
      g.restore();
      linhasFoco(g, 1100, 480, { r0: 640, n: 60, cor: '#fff', alfa: 0.6, sem: Math.floor(t * 22) });
      clarao(g, 0.7 - u * 10);
      vinheta(g, 0.4, '#1a0030');
      return;
    }
    if (t < 12.72) {
      // lá no alto, na frente da luz da coroa
      const u = t - 12.0,
        k = clamp(u / 0.72),
        mer = E.inExpo(clamp((u - 0.5) / 0.22));
      g.fillStyle = gradR(g, 960, 430, 60, 1250, [
        [0, '#fffbe0'],
        [0.2, '#ffe27a'],
        [0.5, '#ff9a3c'],
        [0.78, '#c0308c'],
        [1, '#2a0a6c'],
      ]);
      g.fillRect(0, 0, W, H);
      raiosLeves(g, 960, 430, t * 0.4, 'rgba(255,255,255,.20)', 13);
      particulas(g, 960, 1080, 1900, 1100, t * 0.4, { n: 50, cor: '#fff6c8', r: 10, vel: 0.7 });
      const s = lerp(2.0, 2.3, k),
        y = 760 - 40 * Math.sin(k * PI) + mer * 900,
        roll = lerp(-0.5, 0.2, E.io(k)) + mer * 0.9;
      aura(g, 960, y + 130, 820, 860, t, { k: clamp(u * 3), alfa: 0.8, cores: ['#1a5cff', '#36bcff', '#a8ecff'] });
      comLuz(
        g,
        'vil',
        (h) =>
          cachorro(
            h,
            poseC({
              rosto: ROSTO_C.grito,
              dir: 1,
              raiz: [0, -92, 0],
              peito: { incl: 0.1, lado: 0.2 },
              bE: [-50, -20, 10],
              bD: { corpo: [66, -190, -20] },
              maoE: 'punho',
              maoD: 'punho',
              maoEsc: 1.3,
              pE: [-34, -44, -10],
              pD: [30, -70, 16],
              peE: [-0.4, -0.7],
              peD: [0.4, -0.2],
              orelha: 0.7,
              rabo: 0.5,
              cauda: { ang: -PI / 2 - 0.6, onda: 0.4, fase: t * 13, comp: 2.6 },
            }),
            { x: 960, y, s, yaw: 0.4, roll, relogio: 1, smear: { ang: PI / 2 + 0.3, k: mer * 0.8 } },
          ),
        {
          tom: { cor: '#e4dafc', alfa: 0.55 },
          rim: [
            { cor: '#fff3c0', dx: 9, dy: 9, alfa: 1 },
            { cor: '#fff3c0', dx: -9, dy: 9, alfa: 1 },
          ],
        },
      );
      brilho(g, 960 + 150 * Math.cos(roll) * (s / 2), y - 420 * (s / 2.2), 420, pulso(u, 0.1, 0.62), { rot: u * 3, cor2: '#9ff6ff' });
      linhasFoco(g, 960, 460, { r0: 640, n: 60, cor: '#fff8d8', alfa: 0.35 + 0.5 * mer, sem: Math.floor(t * (mer > 0 ? 24 : 9)) });
      clarao(g, 0.8 - u * 10);
      clarao(g, map(u, 0.66, 0.72, 0, 1));
      return;
    }
    const u = t - 12.72;
    if (u < 0.5) {
      // impacto total no visor
      const tr = tremor(t, 60 * Math.exp(-u * 6)),
        z = 1.1 + 0.12 * E.outExpo(clamp(u * 6));
      g.save();
      g.translate(960 + tr[0], 540 + tr[1]);
      g.scale(z, z);
      g.translate(-960, -540);
      raiosSol(g, 960, 500, 24, t * 0.4, '#ffb02a', '#fff3a0');
      amongo(
        g,
        poseA({ rosto: { olho: 'x', boca: 'susto', abre: 1 }, incl: -0.16, bE: [-70, -40, 30], bD: [70, -50, 30], maoE: 'aberta', maoD: 'aberta' }),
        { x: 1030, y: 1640, s: 6.4, yaw: -0.2, roll: 0.08, t, sx: 1.06, sy: 0.94 },
      );
      g.save();
      g.translate(930, 430);
      for (let i = 0; i < 12; i++) {
        const a = (i / 12) * TAU + hash(i) * 0.4,
          L = (260 + hash(i + 4) * 330) * E.outExpo(clamp(u * 9)),
          p = [[0, 0]];
        for (let j = 1; j <= 4; j++)
          p.push([(Math.cos(a + (hash(i * 5 + j) - 0.5) * 0.3) * L * j) / 4, (Math.sin(a + (hash(i * 5 + j) - 0.5) * 0.3) * L * j) / 4]);
        linha(g, p, 13, TINTA);
        linha(g, p, 6, '#ffffff');
      }
      g.restore();
      estrelaImpacto(g, 930, 430, 560, 0.26 + u * 0.75, { cores: ['#fff', '#bff6ff', '#46b4ff'], n: 17, sem: 8, lw: 9 });
      cachorro(
        g,
        poseC({
          rosto: ROSTO_C.grito,
          dir: 1,
          raiz: [0, -80, 0],
          peito: { incl: 0.4, lado: 0.5 },
          bE: [-50, 0, 0],
          bD: { corpo: [76, -96, 30] },
          maoE: 'punho',
          maoD: 'punho',
          maoEsc: 1.5,
          pE: [-60, -50, 0],
          pD: [-20, -70, 10],
          cauda: { ang: PI + 0.5, onda: 0.4, fase: t * 24, comp: 2.4 },
        }),
        { x: 640, y: 640, s: 2.0, yaw: 0.6, roll: 0.3, relogio: 1 },
      );
      g.restore();
      onda(g, 930, 430, u * 4200, 70 * (1 - u * 2), { cor: '#ffffff' });
      linhasFoco(g, 930, 430, { r0: 520, n: 90, cor: TINTA, alfa: 0.9, sem: Math.floor(t * 28), larg: 1.3 });
      const f = Math.floor(u * 60);
      if (f < 3) duasCores(g, [255, 255, 255], [10, 5, 30]);
      else if (f < 6) duasCores(g, [10, 5, 30], [255, 255, 255]);
      else if (f < 9) duasCores(g, [255, 226, 80], [170, 0, 60]);
      else if (f < 12) duasCores(g, [150, 240, 255], [30, 30, 170]);
      if (u > 0.4) clarao(g, (u - 0.4) * 9);
      return;
    }
    // AMONGO se desfaz em pixels e vira estrelinha (igual fez com o DANI)
    const v = u - 0.5,
      voa = clamp(v / 0.62),
      ex = lerp(960, 1470, E.outQuad(voa)),
      ey = lerp(560, 190, E.outQuad(voa)),
      es = lerp(3.4, 0.12, E.outCubic(voa));
    g.drawImage(CEUS.epico(), -390 - v * 30, -300 + v * 30, 2700, 1500);
    raiosLeves(g, 520, 260, t * 0.2, 'rgba(255,230,150,.16)', 12);
    if (voa < 1) {
      amongo(
        g,
        poseA({
          rosto: { olho: 'x', boca: 'susto', abre: 1 },
          bE: [-60, -40, 10],
          bD: [60, -50, 10],
          maoE: 'aberta',
          maoD: 'aberta',
          pE: [-56, -20, 10],
          pD: [56, -30, 0],
        }),
        { x: ex, y: ey + 135 * es, s: es, roll: v * 15, t },
      );
      for (let i = 0; i < 46; i++) {
        const a = hash(i) * TAU,
          d = v * (300 + hash(i + 3) * 900),
          w = (10 + hash(i + 5) * 34) * (1 - v * 0.8);
        if (w > 0) {
          g.fillStyle = ['#FF8903', '#02BDFF', '#ff2a6d', '#17e6ff', '#FFE103'][i % 5];
          g.fillRect(lerp(960, ex, 0.4) + Math.cos(a) * d - w / 2, lerp(560, ey, 0.4) + Math.sin(a) * d - w / 2, w, w);
        }
      }
    } else {
      brilho(g, 1470, 190, 420, pulso(v, 0.62, 1.16) * 1.1, { rot: v * 2, cor2: '#ffd23c' });
      letreiro(g, 'plim!', 1650, 130, {
        fonte: 'Bangers',
        tam: 96,
        cor: '#fff',
        ang: -0.12,
        bordas: [[11, '#7a1c8c']],
        esc: E.outBack(clamp((v - 0.64) * 6)),
      });
    }
    const cai = E.inQuad(clamp(v / 0.4)),
      lev = smooth((v - 0.55) / 0.3);
    peca(
      g,
      arred(
        [
          [-200, 880],
          [1080, 880],
          [1010, 1300],
          [-200, 1300],
        ],
        40,
      ),
      { cor: '#7a48e8', som: '#3c1f90', luz: [-12, -70], lw: 10 },
    );
    g.save();
    g.beginPath();
    g.rect(-200, 885, 1262, 66);
    g.clip();
    g.fillStyle = '#9468f6';
    for (let i = 0; i < 8; i++)
      g.fill(
        poli([
          [i * 190 - 200, 880],
          [i * 190 - 110, 880],
          [i * 190 - 150, 960],
          [i * 190 - 240, 960],
        ]),
      );
    g.restore();
    cachorro(
      g,
      poseC(AGACHA(cai < 1 ? 0 : lev), {
        bE: cai < 1 ? [-40, -40, 10] : { corpo: [-26, lerp(-13, -60, lev), lerp(64, 30, lev)] },
        cab: { roll: cai < 1 ? 0.2 : lerp(0.2, -0.34, lev) },
        rosto: lev > 0.4 ? ROSTO_C.feliz : ROSTO_C.bravo,
        rabo: lev > 0.4 ? 0.2 + 0.4 * Math.sin(t * 34) : -0.4,
        cauda: { ang: PI - 0.1, onda: 0.4, fase: t * 12, comp: 2.2 },
      }),
      { x: 520, y: lerp(-200, 890, cai), s: 2.3, yaw: 0.45, relogio: 0.6 },
    );
    if (cai >= 1) {
      const k = v - 0.4;
      poeira(g, 520, 895, clamp(k * 1.7 + 0.05), { r: 60, esp: 330, n: 9, cor: '#e6d4ff', som: '#9a78d8', tinta: '#2a1258', lw: 5 });
      onda(g, 520, 895, 700 * clamp(k * 2.4), 18 * (1 - clamp(k * 2.4)), { achat: 0.18 });
    }
    particulas(g, 960, 1080, 1900, 1100, t, { n: 40, cor: '#ffe9a8', r: 8, vel: 0.5 });
    g.save();
    g.globalCompositeOperation = 'lighter';
    g.fillStyle = gradR(g, 700, -200, 100, 1500, [
      [0, `rgba(255,226,130,${0.55 * lev})`],
      [1, 'rgba(255,180,60,0)'],
    ]);
    g.fillRect(0, 0, W, H);
    g.restore();
    clarao(g, 0.95 - v * 8);
    vinheta(g, 0.35, '#0a0030');
  },
};

export const ATO3 = [cTransforma, cMontanha];
