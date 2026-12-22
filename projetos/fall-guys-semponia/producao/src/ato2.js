// ATO 2 — preso no jogo: queda, lobby e as 4 chances que o AMONGO estragou (36 a 77 s). A música marca tudo: 1 batida = 0,4 s.
import { W, H, TAU, TINTA, clamp, lerp, smooth, hash, tremor, mc, grad, gradR, suave, poli, arred, circ, E, K, map, pulso, tela } from './nucleo.js';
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
  confete,
  nuvem,
  raiosSol,
  raiosLeves,
  letreiro,
  comLuz,
  particulas,
  raio,
} from './fx.js';
import { linha, curva, peca } from './boneco.js';
import { danicraft, pose, ROSTO, corrida, chapeuSolto } from './danicraft.js';
import { amongo, poseA, andarA } from './amongo.js';
import { jujuba, poseJ, visualJ, corridaJ } from './jujuba.js';
import { rino, rinoFrente } from './rino.js';
import { Cena, PAD, giroW, rumo } from './cena3.js';
import {
  mundo,
  CEUS,
  COR3,
  pista,
  arco,
  portas,
  martelo,
  ilha,
  barrasGira,
  palmeira,
  lama2D,
  respingo,
  chances,
  cartelaFase,
  carimbo,
  contagem,
  frase,
  telao,
} from './arenas.js';
import { bocaFala } from './sala.js';
import { relogioGrande } from './ato1.js';

const B = 0.4,
  PI = Math.PI;
export const dani = (cn, p, d, P, op = {}) => cn.boneco(p, d, (g, o) => danicraft(g, P, { ...o, ...op.des }), op);
export const jj = (cn, p, d, P, i, op = {}) =>
  cn.boneco(p, d, (g, o) => jujuba(g, P, visualJ(i), { ...o, ...op.des }), { sombra: 0.42, e: 0.98, ...op });
export const amo = (cn, p, d, P, op = {}) => cn.boneco(p, d, (g, o) => amongo(g, P, { ...o, ...op.des }), { sombra: 0.8, e: 1.06, ...op });
/** pulinho no compasso da música */
export const bate = (T, k = 1) => Math.abs(Math.sin((T / B) * PI)) * k;
/** jujuba dançando */
export function danca(i, T, animo = 1) {
  const f = T / B + (i % 2),
    l = Math.sin(f * PI) * animo,
    a = Math.abs(l),
    m = i % 4;
  return poseJ({
    raiz: [l * 5, -a * 13, 0],
    est: 1 + (a - 0.5) * 0.12,
    lado: l * 0.13,
    giro: l * 0.3,
    bE: m === 0 ? [-26, -58 + 26 * l, 8] : m === 1 ? [-44, 18 - 40 * a, 6] : [-28, 26 + 40 * l, 20],
    bD: m === 0 ? [26, -58 - 26 * l, 8] : m === 1 ? [44, 18 - 40 * a, 6] : [28, 26 - 40 * l, 20],
    olho: i % 3 ? 'normal' : 'feliz',
  });
}
const NOVO_CHAPEU = {};

// ------------------------------------------------------------------ 11. queda livre
const cQueda = {
  nome: 'queda',
  dur: 3.2,
  sons: [
    [0, 'vento_queda', 0.9],
    [0.0, 'impacto_forte', 0.7],
    [1.2, 'pop', 0.7],
    [1.55, 'whoosh', 0.7],
    [3.05, 'whoosh', 0.6],
  ],
  vozes: [[0.12, 'dani_grito']],
  f(g, c, t, T) {
    if (t < 1.6) {
      const im = CEUS.dia();
      g.drawImage(im, -390, -60 - t * 170, 2700, 1500);
      for (const [n, v, e, al] of [
        [7, 900, 0.7, 0.9],
        [6, 1900, 1.3, 1],
      ])
        for (let i = 0; i < n; i++) {
          const per = H + 900,
            y = per - 300 - ((hash(i * 7 + n) * per + t * v) % per),
            x = hash(i * 11 + n) * 2300 - 190;
          nuvem(g, x, y, e * (0.7 + hash(i + n) * 0.6), i + n * 10, { alfa: al });
        }
      for (let i = 0; i < 6; i++) {
        const x = [250, 480, 1500, 1720, 1330, 640][i],
          s = [0.8, 1.2, 1.35, 0.7, 0.55, 0.5][i],
          y = 420 + [0, 260, 180, -90, -190, -200][i] + Math.sin(t * 3 + i * 2) * 50;
        jujuba(
          g,
          poseJ({
            bE: [-46, -50 + 14 * Math.sin(t * 19 + i), 6],
            bD: [46, -50 - 14 * Math.sin(t * 19 + i), 6],
            pE: [-30, -8, 12],
            pD: [30, -4, -8],
            olho: i % 2 ? 'feliz' : 'normal',
          }),
          visualJ(i + 2),
          { x, y: y + 130 * s, s: s * 1.35, yaw: Math.sin(t * 2 + i) * 0.7, roll: Math.sin(t * 2.6 + i * 1.7) * 0.6 },
        );
      }
      riscos(g, t, { ang: PI / 2, n: 46, vel: 7200, alfa: 0.65, larg: [2, 9], comp: [260, 900] });
      const pega = E.outBack(clamp((t - 1.0) * 5)),
        f = Math.sin(t * 24),
        tr = tremor(t, 7);
      danicraft(
        g,
        pose({
          rosto: t < 1.24 ? { ...ROSTO.susto, abre: 0.75 + 0.25 * f } : { ...ROSTO.medo, boca: 'dentes' },
          chapeu: pega > 0.6 ? 1 : 0,
          hatY: 8 + 5 * f,
          vento: 1.2 * (pega > 0.6 ? 0.3 : 1),
          bE: [lerp(-52, -6, pega), lerp(-46 + 20 * f, -92, pega), 14],
          bD: [lerp(52, 6, pega), lerp(-46 - 20 * f, -92, pega), 14],
          maoE: 'aberta',
          maoD: 'aberta',
          pE: [-40, -22 + 15 * Math.sin(t * 17), 26],
          pD: [40, -30 - 15 * Math.sin(t * 17), -14],
          cauda: { ang: -PI / 2 + 0.25, onda: 0.5, fase: t * 26, comp: 1.7 },
          peito: { lado: 0.06 * f },
        }),
        {
          x: 960 + tr[0],
          y: 900 + tr[1] + Math.sin(t * 4) * 30,
          s: 2.25,
          yaw: Math.sin(t * 3.4) * 0.5,
          pitch: 0.3,
          roll: Math.sin(t * 3) * 0.32,
          piv: [0, -170, 0],
          t,
          esvoaca: { ang: -PI / 2, k: 0.7 },
        },
      );
      if (pega < 0.6)
        chapeuSolto(g, { x: 1010 + Math.sin(t * 6) * 70, y: lerp(150, 250, t), s: 2.25, roll: Math.sin(t * 7) * 0.7, pitch: 0.3 * Math.sin(t * 5) });
      clarao(g, 1 - smooth(t * 2.6));
      vinheta(g, 0.25);
      frase(g, t - 0.4, 'PRESO DENTRO', { x: 960, y: 770, tam: 118, dur: 1.2, cor: '#ffffff', borda: '#ff3f9a' });
      frase(g, t - 0.8, 'DO JOGO!', { x: 960, y: 900, tam: 140, dur: 0.8, cor: '#ffe27a', borda: '#ff3f9a' });
      if (t > 1.5) zoomBorrado(g, c, 960, 540, (t - 1.5) * 4, 6);
      return;
    }
    // visto de cima: o mundo inteiro do jogo lá embaixo
    const u = t - 1.6,
      e = E.inQuad(clamp(u / 1.6)),
      cn = mundo(
        g,
        'dia',
        {
          pos: [lerp(-8, 0, e), lerp(50, 34, e), lerp(-48, -34, e)],
          alvo: [0, lerp(6, 2, e), lerp(22, 12, e)],
          fov: 50,
          roll: lerp(-0.1, 0.04, u / 1.6),
        },
        { nev: { cor: '#bfe6ff', z0: 70, z1: 210, max: 0.6 } },
      );
    g.fillStyle = gradR(g, 960, 620, 100, 1300, [
      [0, '#d9f4ff'],
      [0.5, '#8fd0ff'],
      [1, '#3f94f0'],
    ]);
    g.fillRect(0, 0, W, H);
    for (let i = 0; i < 20; i++) {
      const a = hash(i) * TAU,
        r = 20 + hash(i + 5) * 80;
      cn.nuvem([Math.cos(a) * r, -16 - hash(i + 9) * 8, Math.sin(a) * r + 24], 8 + hash(i + 2) * 9, i + 3, { alfa: 0.85 });
    }
    ilhasDoMundo(cn, T);
    cn.desenhar();
    for (let i = 0; i < 9; i++) {
      const y = 36 - i * 2.2 - u * 14,
        p = cn.p([Math.sin(i * 2.4) * (5 + i), y, Math.cos(i * 1.9) * 6]);
      if (p) jujuba(g, puloDe(i, t), visualJ(i + 3), { x: p[0], y: p[1], s: p[2] / 100, yaw: PI, roll: i + u * 2 });
    }
    const qd = E.inQuad(clamp(u / 1.5)),
      p = cn.p([lerp(-3, 0, qd), lerp(42, 0.6, qd), lerp(-35, 0, qd)]);
    if (p) {
      const s = (p[2] / 100) * 1.2;
      danicraft(
        g,
        pose({
          chapeu: 1,
          hatY: 6,
          bE: [-60, -20 + 10 * Math.sin(t * 25), 10],
          bD: [60, -20 - 10 * Math.sin(t * 25), 10],
          maoE: 'aberta',
          maoD: 'aberta',
          pE: [-46, -14, 10],
          pD: [46, -14, -10],
          cauda: { ang: u * 4, onda: 0.5, fase: t * 22, comp: 1.5 },
        }),
        { x: p[0], y: p[1] + 160 * s, s, yaw: PI + 0.2, roll: u * 2.4, piv: [0, -160, 0], t },
      );
    }
    linhasFoco(g, 960, 560, { r0: 420, n: 60, cor: '#ffffff', alfa: 0.7, sem: Math.floor(t * 16) });
    vinheta(g, 0.35, '#0a2a7c');
    if (u < 0.1) clarao(g, 0.8 - u * 8);
    zoomBorrado(g, c, 960, 560, map(u, 1.2, 1.6, 0, 0.35, E.inQuad), 6);
    clarao(g, map(u, 1.45, 1.6, 0, 1), '#ffb4dc');
  },
};
const puloDe = (i, t) =>
  poseJ({ bE: [-46, -40 + 12 * Math.sin(t * 19 + i), 6], bD: [46, -40 - 12 * Math.sin(t * 19 + i), 6], pE: [-32, -8, 6], pD: [32, -8, -6] });
/** todas as fases vistas de longe */
function ilhasDoMundo(cn, T) {
  ilha(cn, [0, 0, 0], 8, { cor: '#ff9ed4', cor2: COR3.amar, pedra: false }); // lobby
  for (let i = 0; i < 8; i++)
    cn.add(cn.prof([-15 - i * 3.6, 0, 6 + i * 5.4]), () =>
      cn.caixa({
        c: [-15 - i * 3.6, -1, 6 + i * 5.4],
        t: [8, 1.6, 6.6],
        M: giroW(-0.58),
        cor: i % 2 ? COR3.rosa : COR3.amar,
        pad: PAD.xadrez(4, 3, i % 2 ? COR3.rosaC : COR3.amarC, ['topo']),
      }),
    ); // corrida
  ilha(cn, [23, -1, 9], 8, { cor: COR3.laranja, cor2: '#ffe27a', pedra: false });
  barrasGira(cn, [23, -1, 9], T * 2, -T * 1.6, { comp: 7.4, r: 0.45 }); // ilha das barras
  ilha(cn, [38, -2, 38], 10, { cor: '#ffcf8a', cor2: '#e8955a', pedra: false, lado: '#b8582c' });
  cn.add(cn.prof([38, 0, 40]), () => cn.caixa({ c: [38, -2, 45], t: [9, 6, 2], cor: '#ff5cc8', topo: '#ff9be0' })); // arena do Rino
  cn.add(cn.prof([-46, 0, 14]), () => {
    cn.cil({ c: [-44, -4, 14], r: 8, h: 3, cor: '#ff4fb0', topo: '#ff8fd0' });
    for (let k = 0; k < 5; k++) cn.caixa({ c: [-47 + k * 2.2, -1 + k * 2.4, 12 + k * 1.4], t: [4.4, 1.2, 4], cor: [COR3.ciano, COR3.amar][k % 2] });
  }); // lama rosa
  cn.add(
    cn.prof([2, 0, 58]),
    () => {
      for (let k = 0; k < 6; k++)
        cn.cil({
          c: [2, k * 4.6 - 4, 60],
          r: 19 - k * 3.1,
          h: 4.6,
          cor: k % 2 ? COR3.roxo : '#7a3fd8',
          topo: k % 2 ? '#ff9ed4' : COR3.amar,
          padLado: (i, m, f) => {
            if (i % 6 < 3) f(0.2, 0.8, k % 2 ? '#c79bff' : '#9b5cff');
          },
        });
      const p = cn.p([2, 26, 60]);
      if (p) {
        brilho(cn.g, p[0], p[1] - 10, 230, 0.7 + 0.3 * Math.sin(T * 5), { cor2: '#ffe27a' });
        coroa(cn.g, p[0], p[1], p[2] / 20, T);
      }
    },
    -8,
  ); // coroa montanha
}
/** coroa dourada (s=1: ~220 px de largura) */
export function coroa(g, x, y, s, t = 0, { giro = 0 } = {}) {
  g.save();
  g.translate(x, y);
  g.scale(s, s);
  g.rotate(giro);
  const q = Math.cos(t * 2.2),
    w = 104,
    L = { cor: '#ffd23c', som: '#d98a12', luz: [-9, -10], lw: 6 },
    pt = [];
  for (let i = 0; i <= 5; i++) {
    const u = i / 5,
      xx = lerp(-w, w, u);
    pt.push([xx * (i % 1 ? 1 : 1.12), -96 - (i % 5 ? 20 * Math.sin(u * PI) : 0), 1]);
    if (i < 5) pt.push([lerp(-w, w, u + 0.1), -34, 1]);
  }
  peca(g, suave([[-w * 0.92, 40, 1], ...pt, [w * 0.92, 40, 1], [0, 62]]), L);
  peca(
    g,
    suave([
      [-w * 0.94, 14, 1],
      [0, 32],
      [w * 0.94, 14, 1],
      [w * 0.92, 44, 1],
      [0, 66],
      [-w * 0.92, 44, 1],
    ]),
    { ...L, cor: '#ffb52a' },
  );
  for (let i = 0; i <= 5; i++) {
    const u = i / 5;
    peca(g, circ(lerp(-w, w, u) * 1.12, -106 - (i % 5 ? 20 * Math.sin(u * PI) : 0), 14), {
      cor: ['#ff3f9a', '#34d0f5', '#5bd94c', '#ff7a2f', '#9b5cff', '#ff3f9a'][i],
      som: '#7a1a6c',
      luz: [-3, -4],
      lw: 5,
    });
  }
  for (const [u, cc] of [
    [-0.6, '#34d0f5'],
    [0, '#ff3f9a'],
    [0.6, '#5bd94c'],
  ]) {
    const xx = u * w + q * 6;
    peca(
      g,
      poli([
        [xx - 15, 40],
        [xx, 22],
        [xx + 15, 40],
        [xx, 58],
      ]),
      { cor: cc, som: '#4a1a7c', luz: [-3, -4], lw: 5 },
    );
  }
  g.fillStyle = 'rgba(255,255,255,.75)';
  g.beginPath();
  g.ellipse(-62, -18, 8, 26, 0.16, 0, TAU);
  g.fill();
  g.restore();
}

// ------------------------------------------------------------------ 12. lobby
const telaoLobby = () =>
  telao('lobby', 1200, 620, (g) => {
    g.fillStyle = grad(g, 0, 0, 1200, 620, [
      [0, '#4a1fb8'],
      [0.5, '#a82ad0'],
      [1, '#ff4fa8'],
    ]);
    g.fillRect(0, 0, 1200, 620);
    g.save();
    g.globalAlpha = 0.16;
    g.fillStyle = '#fff';
    for (let i = -4; i < 14; i++)
      g.fill(
        poli([
          [i * 130, 0],
          [i * 130 + 64, 0],
          [i * 130 - 200, 620],
          [i * 130 - 264, 620],
        ]),
      );
    g.restore();
    letreiro(g, 'LOBBY', 600, 210, {
      fonte: 'Titan',
      tam: 210,
      cor: '#fff',
      bordas: [
        [20, '#2a0a6c'],
        [9, '#34d0f5'],
      ],
    });
    letreiro(g, 'JOGADORES 60/60', 600, 400, { fonte: 'Titan', tam: 88, cor: '#ffe27a', bordas: [[12, '#2a0a6c']] });
    g.fillStyle = '#2a0a6c';
    g.fill(
      arred(
        [
          [160, 490],
          [1040, 490],
          [1040, 546],
          [160, 546],
        ],
        28,
      ),
    );
    g.fillStyle = '#5bd94c';
    g.fill(
      arred(
        [
          [170, 500],
          [1030, 500],
          [1030, 536],
          [170, 536],
        ],
        18,
      ),
    );
  });
/** telão anunciando as 5 chances (uma cabeça por batida) */
function telaoChances(u, T) {
  const [c, g] = tela('telao5', 1300, 640);
  g.fillStyle = grad(g, 0, 0, 1300, 640, [
    [0, '#2a1a9c'],
    [0.5, '#7a22c8'],
    [1, '#ff3f9a'],
  ]);
  g.fillRect(0, 0, 1300, 640);
  g.save();
  g.globalAlpha = 0.13;
  g.fillStyle = '#fff';
  const d = (T * 90) % 130;
  for (let i = -5; i < 14; i++)
    g.fill(
      poli([
        [i * 130 + d, 0],
        [i * 130 + 64 + d, 0],
        [i * 130 - 200 + d, 640],
        [i * 130 - 264 + d, 640],
      ]),
    );
  g.restore();
  letreiro(g, '5 CHANCES', 650, 130, {
    fonte: 'Titan',
    tam: 176,
    grad: [
      [0, '#fff7c0'],
      [1, '#ffc21c'],
    ],
    bordas: [
      [20, '#1a0648'],
      [9, '#ff3f9a'],
    ],
    esc: E.outBack(clamp((u - 0.12) * 5)),
  });
  chances(g, 5, T, { central: 650, y: 350, esc: 1.95, entra: (i) => E.outBack2(clamp((u - 0.4 - i * B * 0.75) * 6)) });
  letreiro(g, 'PARA VOLTAR PRA CASA', 650, 556, {
    fonte: 'Titan',
    tam: 82,
    cor: '#fff',
    bordas: [[13, '#1a0648']],
    esc: E.outBack(clamp((u - 0.3) * 4)),
  });
  return c;
}
function lobby(g, T, cam, { luzes = false, tl = null } = {}) {
  const cn = mundo(g, 'roxo', cam);
  for (let i = 0; i < 7; i++) cn.nuvem([-26 + i * 9, -3 + (i % 2) * 2, 26 + (i % 3) * 6], 5, i + 90, { cor: '#ffd6f4', som: '#c88ae0' });
  ilha(cn, [0, 0, 0], 9.5, { cor: '#ff8fcf', cor2: '#ffd23c', giro: 0.2 });
  cn.add(
    cn.prof([0, 0, 8]),
    () => {
      for (const s of [-1, 1]) cn.tubo([s * 7, 0, 8.2], [s * 7, 8.2, 8.2], 0.55, COR3.ciano, { cor2: '#fff6ff', n: 10 });
      cn.caixa({ c: [0, 1.5, 8.3], t: [13.6, 6.7, 0.6], cor: '#5a2bd0', r: 0.3 });
      cn.placa(
        [
          [-6.45, 7.85, 7.9],
          [6.45, 7.85, 7.9],
          [6.45, 1.85, 7.9],
          [-6.45, 1.85, 7.9],
        ],
        tl ?? telaoLobby(),
      );
    },
    -1,
  );
  for (const [x, z, k] of [
    [-8.6, 3, 0],
    [8.6, 3, 1],
    [-8.8, -1, 2],
    [8.8, -1, 3],
  ])
    cn.add(cn.prof([x, 0, z]), () => {
      const y = 5.2 + Math.sin(T * 2 + k) * 0.25;
      cn.linha3(
        [
          [x, 0, z],
          [x, y, z],
        ],
        3,
      );
      cn.bola([x, y + 0.7, z], 0.8, [COR3.amar, COR3.rosa, COR3.ciano, COR3.verde][k]);
    });
  if (luzes) {
    g.save();
    g.globalCompositeOperation = 'lighter';
    for (let i = 0; i < 4; i++) {
      const a = Math.sin(T * 1.9 + i * 1.6) * 0.35,
        x = [200, 640, 1280, 1720][i];
      g.fillStyle = grad(g, 0, -60, 0, 900, [
        [0, ['rgba(80,230,255,.34)', 'rgba(255,230,90,.34)', 'rgba(255,90,190,.34)', 'rgba(130,255,120,.3)'][i]],
        [1, 'rgba(255,255,255,0)'],
      ]);
      g.fill(
        poli([
          [x - 20, -60],
          [x + 20, -60],
          [x + a * 900 + 190, 980],
          [x + a * 900 - 190, 980],
        ]),
      );
    }
    g.restore();
  }
  return cn;
}
const cLobby = {
  nome: 'lobby',
  dur: 4.8,
  sons: [
    [0.18, 'splat', 1],
    [0.2, 'impacto', 0.7],
    [0.3, 'passarinhos', 0.5],
    [0.8, 'plim', 0.5],
    [1.2, 'blup', 0.6, -0.4],
    [1.6, 'blup', 0.6, 0.4],
    [2.0, 'blup', 0.6, 0],
    [2.4, 'multidao', 0.7],
    [2.8, 'pop', 0.8, -0.5],
    [3.2, 'pop', 0.8, -0.25],
    [3.6, 'pop', 0.8, 0],
    [4.0, 'pop', 0.8, 0.25],
    [4.4, 'pop', 0.9, 0.5],
  ],
  vozes: [[2.55, 'narrador_chances']],
  f(g, c, t, T) {
    if (t < 0.8) {
      // de cara no chão
      const u = t - 0.2,
        tr = u > 0 ? tremor(t, 34 * Math.exp(-u * 7)) : [0, 0],
        cn = lobby(g, T, { pos: [0.4, 1.0, -7], alvo: [0, 1.5, 2], fov: 44, dx: tr[0], dy: tr[1] });
      for (let i = 0; i < 7; i++)
        jj(
          cn,
          [-6 + i * 2, u > 0 ? 0.5 * Math.exp(-u * 4) * Math.abs(Math.sin(u * 14)) : 0, 2.6 + (i % 2) * 1.3],
          PI + (3 - i) * 0.14,
          poseJ({ olho: u > 0 ? 'susto' : 'normal', olhar: (3 - i) * 0.12 }),
          i,
          { chao: 0 },
        );
      cn.desenhar();
      const p = cn.p([0, 0, -1.6]),
        s = (p[2] / 100) * 1.15;
      if (u < 0) {
        const y = lerp(-900, 0, E.inQuad(clamp(t / 0.2)));
        danicraft(g, pose({ rosto: ROSTO.susto, chapeu: 0, bE: [-40, -60, 0], bD: [40, -60, 0], pE: [-20, -10, 0], pD: [20, -10, 0] }), {
          x: p[0],
          y: p[1] + y,
          s,
          roll: PI,
          piv: [0, -150, 0],
          t,
          smear: { ang: PI / 2, k: 0.7 },
        });
      } else {
        const sq = 1 - 0.5 * Math.exp(-u * 11) * Math.cos(u * 34);
        poeira(g, p[0], p[1] + 10, u * 1.7, { r: 90, esp: 420, n: 12, cor: '#ffe6f6', som: '#e0a0d8', lw: 6 });
        onda(g, p[0], p[1] + 10, 900 * E.outQuad(clamp(u * 2.4)), 26 * (1 - clamp(u * 2.4)), { achat: 0.25, alfa: 0.9 });
        danicraft(
          g,
          pose({
            rosto: ROSTO.tonto,
            chapeu: 0,
            bE: [-10, -66, 26],
            bD: [54, -20 + 7 * Math.sin(u * 40) * Math.exp(-u * 2), 8],
            maoE: 'aberta',
            maoD: 'aberta',
            pE: [-20, -14, 8 + Math.sin(u * 20) * 10 * Math.exp(-u * 3)],
            pD: [24, -34 + 14 * Math.exp(-u * 5), 10],
            cauda: { ang: 0.2, onda: 0.2, fase: t * 5, comp: 1 },
          }),
          { x: p[0] + 175 * s, y: p[1] - 34 * s, s, roll: -PI / 2 + 0.1, yaw: 0.4, piv: [0, 0, 0], t, sx: 2 - sq, sy: sq },
        );
        const hx = p[0] + 330 + 260 * E.outQuad(clamp(u * 1.7)),
          hy = p[1] + 26 - Math.abs(Math.sin(u * 8)) * 330 * Math.exp(-u * 3.2);
        chapeuSolto(g, { x: hx, y: hy, s: s * 0.9, roll: u * 9 * Math.exp(-u * 1.4) });
        for (let i = 0; i < 5; i++) {
          const a = u * 7 + (i / 5) * TAU,
            x = p[0] - 190 + Math.cos(a) * 190,
            y = p[1] - 330 + Math.sin(a) * 40;
          g.fillStyle = '#ffe95a';
          g.strokeStyle = TINTA;
          g.lineWidth = 5;
          const e = 26;
          const c2 = estrela5(x, y, e);
          g.stroke(c2);
          g.fill(c2);
        }
      }
      if (u > 0 && u < 0.06) clarao(g, 0.8);
      vinheta(g, 0.3);
      return;
    }
    if (t < 2.4) {
      // ponto de vista dele: a roda de jujubas
      const u = t - 0.8,
        ab = E.io(clamp(u * 4)),
        pis = pulso(u, 0.42, 0.58);
      g.drawImage(CEUS.roxo(), -390, -330, 2700, 1500);
      raiosLeves(g, 960, 520, u * 0.2, 'rgba(255,255,255,.16)');
      for (let i = 0; i < 4; i++) nuvem(g, 500 + i * 300 + u * 20, 420 + (i % 2) * 200, 0.7, i + 50, { cor: '#ffe6fb', som: '#d8a4ec' });
      [
        [-170, 0],
        [-10, 3],
        [-125, 5],
        [-55, 9],
        [145, 2],
        [35, 7],
        [90, 12],
      ].forEach(([gr, vis], i) => {
        const a = (gr * PI) / 180,
          e = E.outBack(clamp((u - 0.04 - i * 0.04) * 4)),
          dx = Math.cos(a),
          dy = Math.sin(a),
          s = 3.0 * (gr === 90 ? 1.12 : 1),
          f = lerp(620, 0, e) + 400 + Math.sin(T * 5 + i) * 8,
          x = 960 + dx * (560 + f),
          y = 540 + dy * (270 + f),
          pisca = (u + i * 0.37) % 1.5 < 0.09;
        jujuba(
          g,
          poseJ({
            bE: [-24, i === 6 ? -44 + Math.sin(u * 16) * 14 : 50, 20],
            bD: [24, 50, 20],
            olho: pisca ? 'pisca' : i === 4 ? 'feliz' : 'normal',
            olharY: 0.4,
            lado: Math.sin((T / B) * PI + i) * 0.06,
          }),
          visualJ(vis),
          { x, y, s, roll: a - PI / 2 + Math.sin((T / B) * PI + i) * 0.04, pitch: -0.3, piv: [0, 0, 0], persp: 900, luz: [-0.6, -0.78] },
        );
      });
      // pálpebras de quem está acordando
      const f = Math.min(ab, 1 - pis);
      if (f < 0.995) {
        g.fillStyle = '#1a0a2c';
        for (const s of [-1, 1]) {
          g.beginPath();
          g.moveTo(-50, H / 2 - s * 800);
          g.lineTo(-50, H / 2 - s * 560 * f + 0);
          g.quadraticCurveTo(W / 2, H / 2 - s * 1000 * f, W + 50, H / 2 - s * 560 * f);
          g.lineTo(W + 50, H / 2 - s * 800);
          g.fill();
        }
      }
      vinheta(g, 0.5, '#2a0050');
      frase(g, u - 0.75, '???', { x: 960, y: 470, tam: 170, dur: 0.85, cor: '#fff', borda: '#ff3f9a' });
      return;
    }
    // plano aberto dançando + as 5 chances
    const u = t - 2.4,
      k = E.io(clamp(u / 2.4)),
      cn = lobby(
        g,
        T,
        {
          pos: [lerp(3.4, 0.7, k), lerp(4.6, 2.5, k), lerp(-13.5, -8.6, k)],
          alvo: [lerp(0, -0.1, k), lerp(2.2, 3.1, k), 3],
          fov: 46,
          roll: lerp(0.05, 0, k),
        },
        { luzes: true, tl: telaoChances(u, T) },
      );
    for (let i = 0; i < 19; i++) {
      const l = i < 10 ? 0 : 1,
        m = l ? i - 10 : i,
        n = l ? 9 : 10,
        x = (m - (n - 1) / 2) * 1.8,
        z = l ? 1.0 : 4.6;
      if (l && Math.abs(x + 1.6) < 1.5) continue;
      jj(cn, [x, 0, z - Math.abs(x) * 0.14], PI - x * 0.06, danca(i, T), i, {});
    }
    const vira = smooth((u - 1.55) / 0.3);
    dani(
      cn,
      [-2.3, 0, -1.4],
      lerp(0.5, PI - 0.35, vira),
      pose({
        rosto: {
          boca: vira > 0.5 ? 'ondulada' : 'oh',
          pup: 0.7,
          px: vira > 0.5 ? Math.sin(u * 9) * 0.5 : 0.4,
          sob: [-0.4, -0.66, -0.4],
          suor: vira > 0.5 ? 1 : 0,
        },
        bE: [-14, lerp(70, 30, vira), lerp(8, 40, vira)],
        bD: vira > 0.3 ? [16, 30, 42] : { corpo: [30, -196, 30] },
        maoE: 'aberta',
        maoD: 'aberta',
        cab: { yaw: lerp(0.5, 0, vira), pitch: lerp(-0.14, 0.02, vira), roll: Math.sin(u * 5) * 0.03 },
        quad: { lado: Math.sin((T / B) * PI) * 0.02 },
      }),
      { des: { t } },
    );
    cn.desenhar();
    confete(g, T, { n: 60, vel: 200 });
    if (u < 0.07) clarao(g, 0.7 - u * 10);
    vinheta(g, 0.3, '#2a0050');
    if (u > 2.25) zoomBorrado(g, c, 960, 540, (u - 2.25) * 2.4, 6);
  },
};
export const estrela5 = (x, y, r, rot = 0) => {
  const p = [];
  for (let i = 0; i < 10; i++) {
    const a = -PI / 2 + rot + (i * PI) / 5,
      q = i % 2 ? r * 0.48 : r;
    p.push([x + Math.cos(a) * q, y + Math.sin(a) * q]);
  }
  return poli(p);
};

// ------------------------------------------------------------------ 13. chance 1: corrida com obstáculos
const VOO = (t, extra = {}) =>
  pose(
    {
      rosto: ROSTO.tonto,
      chapeu: 0,
      vento: 1,
      bE: [-58, -30, 16],
      bD: [58, -14, -10],
      maoE: 'aberta',
      maoD: 'aberta',
      pE: [-40, -20, 30],
      pD: [44, -34, -20],
      cauda: { ang: t * 7, onda: 0.4, fase: t * 20, comp: 1.5 },
    },
    extra,
  );
/** AMONGO teleportando com fantasmas coloridos */
export function amoGlitch(cn, p, d, P, t, op = {}) {
  const f = Math.floor(t * 20);
  for (const [i, cor, dx] of [
    [1, '#ff2a6d', -0.35],
    [2, '#05f0ff', 0.35],
  ])
    cn.boneco(
      [p[0] + dx * (1 + hash(f + i)), p[1] + (hash(f * 3 + i) - 0.5) * 0.3, p[2] + i * 0.5],
      d,
      (g, o) => {
        g.save();
        g.globalAlpha = 0.5;
        amongo(g, P, { ...o, tom: () => cor, tinta: cor });
        g.restore();
      },
      { e: 1.06, sombra: 0, bias: -0.2 },
    );
  amo(cn, p, d, P, op);
  const q = cn.p([p[0], p[1] + 1.4, p[2]]);
  if (q)
    cn.add(
      q[3],
      (g) => {
        for (let i = 0; i < 9; i++) {
          g.fillStyle = ['#ff2a6d', '#05f0ff', '#ff8903', '#fff'][i % 4];
          g.globalAlpha = 0.85;
          const w = q[2] * (0.2 + hash(f * 9 + i) * 1.1);
          g.fillRect(
            q[0] + (hash(f * 7 + i) - 0.5) * q[2] * 3.4 - w / 2,
            q[1] + (hash(f * 5 + i) - 0.5) * q[2] * 3,
            w,
            q[2] * (0.04 + hash(f + i * 3) * 0.12),
          );
        }
        g.globalAlpha = 1;
      },
      0.6,
    );
}
const cCorrida = {
  nome: 'corrida',
  dur: 6.4,
  sons: [
    [0, 'multidao', 0.5],
    [0, 'bip', 0.9],
    [B, 'bip', 0.9],
    [2 * B, 'bip', 0.9],
    [3 * B, 'buzina', 1],
    [3 * B, 'impacto', 0.6],
    [3 * B + 0.1, 'passos', 0.7],
    [7 * B, 'whoosh', 0.7],
    [2.98, 'porta_quebra', 0.95],
    [3.62, 'whoosh', 0.8],
    [10 * B, 'glitch', 0.8],
    [4.3, 'glitch', 0.7],
    [4.75, 'martelo_gira', 0.8],
    [12 * B + 0.12, 'pancada', 1],
    [13 * B + 0.0, 'voando', 0.7],
    [14 * B, 'carimbo', 1],
    [14 * B + 0.1, 'erro', 0.7],
  ],
  vozes: [
    [1.22, 'dani_bora'],
    [4.05, 'amongo_ha'],
  ],
  f(g, c, t, T) {
    const V = 15; // velocidade em unidades/s
    if (t < 3 * B) {
      // largada
      const n = Math.floor(t / B),
        u = t - n * B,
        cn = mundo(g, 'dia', { pos: [lerp(2.6, 1.7, t / 1.2), 0.8, 5.4 - t * 0.5], alvo: [lerp(1.7, 1.35, t / 1.2), 1.5, 0], fov: 46, roll: 0.03 });
      pista(cn, { z0: -36, z1: 6 });
      arco(cn, -5, 'LARGADA', { virado: true });
      const resp = Math.sin(t * 9) * 1.5;
      dani(
        cn,
        [0, 0, 0],
        0,
        pose({
          raiz: [0, -58 + resp, -6],
          peito: { incl: 0.86 },
          cab: { pitch: -0.5 },
          bE: { corpo: [-30, -8, 58] },
          bD: { corpo: [30, -8, 58] },
          maoE: 'punho',
          maoD: 'punho',
          cotE: [-1, -0.4, 0],
          cotD: [1, -0.4, 0],
          pE: [-16, -17, 14],
          pD: [16, -24, -58],
          peD: [0.1, 0.9],
          peE: [-0.1, 0.2],
          joE: [-0.4, -0.2, 1],
          joD: [0.4, 0, 1],
          rosto: { ...ROSTO.decidido, boca: 'serio' },
          cauda: { ang: 1.2, onda: 0.12, fase: t * 6, comp: 1 },
        }),
        { des: { t, reflexo: 0.4 } },
      );
      for (let i = 0; i < 12; i++) {
        const l = Math.floor(i / 4),
          x = [-3.9, -2, 2, 3.9][i % 4] + (l % 2) * 0.5;
        jj(
          cn,
          [x, bate(T + i * 0.13, 0.12), -0.4 - l * 1.9],
          0.0,
          poseJ({ incl: 0.25, bE: [-22, 40, 26], bD: [22, 40, -10], olho: i % 5 === 2 ? 'bravo' : 'normal' }),
          i,
          { chao: 0 },
        );
      }
      cn.desenhar();
      contagem(g, u, String(3 - n), { x: 560, y: 470 });
      vinheta(g, 0.35, '#0a2a7c');
      chances(g, 5, T);
      cartelaFase(g, t + 0.1, 'CHANCE 1', 'CORRIDA COM OBSTÁCULOS', { dur: 1.35 });
      if (t < 0.1) clarao(g, 0.8 - t * 8);
      return;
    }
    const z = (t - 3 * B) * V; // onde ele está na pista
    if (t < 7 * B) {
      // de frente: arrancada anime
      const u = t - 3 * B,
        cn = mundo(g, 'dia', {
          pos: [lerp(-2.4, 1.6, E.io(u / 1.6)), lerp(0.5, 1.1, u / 1.6), z + lerp(3.6, 4.7, E.outCubic(clamp(u))) + Math.sin(u * 30) * 0.03],
          alvo: [lerp(-0.7, 0.1, u / 1.6) + 1.12 * (1 - smooth(u / 1.2)), 1.62, z - 2],
          fov: 54,
          roll: lerp(-0.09, 0.05, u / 1.6),
          dy: Math.sin(u * 47) * 5,
        });
      pista(cn, { z0: z - 80, z1: z + 8 });
      arco(cn, -5, 'LARGADA', { virado: true });
      for (const zz of [8, 20]) martelo(cn, [0, 6.8, zz], Math.sin(t * 5 + zz) * 1.0);
      const lead = E.outCubic(clamp(u * 1.1)) * 2.4;
      for (let i = 0; i < 13; i++) {
        const x = [-4, -2.4, 2.4, 4, -3.2, 3.2][i % 6],
          zz = z - 1 - (i % 5) * 1.7 - lead * 0.8 - hash(i) * u * 3,
          tomb = i === 4 && u > 0.7 ? clamp((u - 0.7) * 2.4) : 0;
        jj(
          cn,
          [x + Math.sin(u * 4 + i) * 0.2, tomb ? 0.4 * Math.sin(tomb * PI) : 0, zz - tomb * 3],
          0,
          tomb
            ? poseJ({ bE: [-50, -20, 0], bD: [50, -20, 0], olho: 'susto' })
            : poseJ(corridaJ(t * 3.1 + i * 0.23), { olho: i % 4 === 1 ? 'feliz' : 'normal' }),
          i,
          tomb ? { des: { roll: tomb * 4 } } : {},
        );
      }
      dani(
        cn,
        [Math.sin(u * 3) * 0.4, 0, z],
        0,
        pose(corrida(t * 3.3, { estilo: 'anime', passada: 64, altura: 56, incl: 0.62, pulo: 14 }), {
          rosto: u < 1.02 ? { boca: 'grito', abre: 0.22 + 0.68 * bocaFala(t, 1.22, 2.22), sob: [-0.46, -0.4, -0.18] } : ROSTO.animado,
          cauda: { ang: -PI / 2 - 0.9, onda: 0.5, fase: t * 24, comp: 1.8 },
          hatR: 0,
          hatY: 3,
        }),
        { des: { t } },
      );
      for (let k = 0; k < 4; k++) {
        const v = (u * 2.6 + k / 4) % 1,
          p = cn.p([k % 2 ? 0.4 : -0.4, 0.1, z - v * 3 - 0.4]);
        if (p)
          cn.add(p[3], (q) => poeira(q, p[0], p[1], v, { r: p[2] * 0.4, esp: p[2] * 1.2, n: 6, cor: '#fff', som: '#e8c8e8', lw: 4, sem: k }), 0.1);
      }
      cn.desenhar();
      linhasFoco(g, 960, 520, { r0: 620, n: 80, cor: '#ffffff', alfa: 0.85, sem: Math.floor(t * 20) });
      contagem(g, u, 'JÁ!', { x: 1360, y: 330, k: 0.8 });
      if (u < 0.08) clarao(g, 1 - u * 12);
      chances(g, 5, T);
      return;
    }
    if (t < 8 * B + 0.1) {
      // atravessa a porta na direção da câmera
      const u = t - 7 * B,
        qb = u - 0.13,
        zp = 40,
        dz = u < 0.13 ? lerp(-2.6, 0, u / 0.13) : u < 0.2 ? lerp(0, 0.5, (u - 0.13) / 0.07) : 0.5 + (u - 0.2) * 14,
        tr = qb > 0 ? tremor(t, 34 * Math.exp(-qb * 6)) : [0, 0],
        cn = mundo(g, 'dia', { pos: [1.5 - u * 0.8, 1.0, zp + 7.4], alvo: [-0.1, 1.75, zp], fov: 50, roll: -0.05 + u * 0.08, dx: tr[0], dy: tr[1] });
      pista(cn, { z0: zp - 40, z1: zp + 10 });
      portas(cn, zp, { quebra: { 2: qb > 0 ? qb * 1.5 : 0 } });
      if (qb > 0) {
        const q = cn.p([0, 1.7, zp + 0.2]);
        cn.add(
          cn.prof([0, 1, zp]) - 0.2,
          (h) => {
            estrelaImpacto(h, q[0], q[1], 640, 0.2 + qb * 1.3, { sem: 7, n: 15, lw: 8 });
          },
          0,
        );
        const solta = smooth((qb - 0.16) / 0.14),
          X = pose({
            raiz: [0, -92, 0],
            peito: { incl: 0.4 },
            bE: { corpo: [14, -196, 58] },
            bD: { corpo: [-16, -182, 62] },
            maoE: 'punho',
            maoD: 'punho',
            cotE: [-1, -0.6, 0.4],
            cotD: [1, -0.6, 0.4],
            pE: [-16, -58, 40],
            pD: [18, -16, -40],
            rosto: { ...ROSTO.forca },
            cauda: { ang: -PI / 2 - 0.7, onda: 0.5, fase: t * 24, comp: 1.8 },
          }),
          C = pose(corrida(t * 3.3, { estilo: 'anime', passada: 64, altura: 56, incl: 0.55, pulo: 14 }), {
            rosto: ROSTO.animado,
            cauda: { ang: -PI / 2 - 0.7, onda: 0.5, fase: t * 24, comp: 1.8 },
          });
        dani(cn, [0, 0.35 * (1 - solta), zp + dz], 0, misturaPose(X, C, solta), { des: { t } });
      }
      cn.desenhar();
      if (qb > 0)
        for (let i = 0; i < 9; i++) {
          const v = clamp(qb * 2.1 + hash(i) * 0.1),
            a = hash(i + 3) * TAU,
            q = [960 + Math.cos(a) * v * 1300, 520 + Math.sin(a) * v * 800];
          g.save();
          g.translate(q[0], q[1]);
          g.rotate(v * 9 + i);
          peca(
            g,
            arred(
              [
                [-34, -20],
                [34, -26],
                [28, 24],
                [-30, 20],
              ],
              8,
            ),
            { cor: [COR3.rosa, '#ffb4de', COR3.branco][i % 3], som: '#a82a8c', luz: [-5, -6], lw: 6 },
          );
          g.restore();
        }
      linhasFoco(g, 960, 500, { r0: 520, n: 80, cor: '#fff', alfa: 0.9, sem: Math.floor(t * 22) });
      if (qb > 0 && qb < 0.035) duasCores(g, [255, 255, 255], [200, 20, 120]);
      else if (qb > 0 && qb < 0.09) clarao(g, 0.6 - qb * 6);
      chances(g, 5, T);
      return;
    }
    if (t < 10 * B) {
      // escorrega por baixo do martelo, em câmera lenta
      const u = t - 8 * B - 0.1,
        tt = K(u, [
          [0, 0],
          [0.17, 0.2],
          [0.5, 0.36],
          [0.7, 0.62],
        ]),
        zm = 60,
        zz = zm - 4.1 + tt * V,
        des = smooth((tt - 0.07) / 0.1) * smooth((0.5 - tt) / 0.1),
        len = pulso(u, 0.14, 0.54),
        cn = mundo(
          g,
          'dia',
          {
            pos: [7.4 - des * 1.4, 1.25, zz + 1.5],
            alvo: [0, 1.5 + des * 0.1, zz + 0.9],
            fov: 48,
            roll: -0.03 + des * 0.07,
            dy: Math.sin(t * 50) * 3,
          },
          { giro: -PI / 2 },
        );
      pista(cn, { z0: zz - 24, z1: zz + 24 });
      martelo(cn, [0.1, 6.5, zm], map(tt, 0, 0.6, -1.15, 1.25), { comp: 3.35, bias: 0.6 });
      for (let i = 0; i < 8; i++) {
        const x = [-3.4, -2.3, -4, -2.9][i % 4];
        jj(
          cn,
          [x, 0, zz - 4.4 - i * 1.6 + Math.sin(u * 5 + i) * 0.3],
          0,
          poseJ(corridaJ(tt * 3.6 + i * 0.27), { olho: i % 3 ? 'normal' : 'susto' }),
          i + 2,
        );
      }
      const vento = { ang: PI + 0.1, onda: 0.42, fase: tt * 60, comp: 2.0 },
        P = pose(corrida(tt * 3.6, { estilo: 'anime', passada: 66, altura: 56, incl: 0.66, pulo: 14 }), { rosto: ROSTO.animado, cauda: vento }),
        S = pose({
          raiz: [0, -34, 0],
          peito: { incl: -1.0 },
          quad: { incl: -0.5 },
          pE: [-14, -17, 88],
          pD: [16, -30, 74],
          peE: [-0.1, 0.7],
          peD: [0.1, 0.9],
          joE: [0, -1, 0.3],
          joD: [0, -1, 0.3],
          bE: [-10, 40, -62],
          bD: { corpo: [36, -178, -78] },
          maoE: 'aberta',
          maoD: 'punho',
          rosto: { ...ROSTO.oh, py: -0.5, px: 0.2 },
          cab: { pitch: 0.55, yaw: 0.35 },
          hatY: 6 + 8 * len,
          cauda: vento,
        });
      dani(cn, [0, 0, zz], 0, misturaPose(P, S, des), { des: { t, luz: [-0.6, -0.8] } });
      cn.desenhar();
      if (des > 0.3) {
        const p = cn.p([0.1, 0.05, zz - 0.2]);
        if (p)
          for (let k = 0; k < 5; k++) {
            const v = (tt * 5 + k / 5) % 1;
            poeira(g, p[0] - 60 - v * 330, p[1] + 8, v, { r: 34, esp: 96, n: 5, som: '#e8c8e8', lw: 5, sem: k });
          }
      }
      riscos(g, t, { n: 40, vel: lerp(9000, 1500, len), alfa: 0.75 - 0.35 * len, comp: [300, 1100], larg: [2, 8] });
      if (len > 0.02) {
        tingir(g, '#2a3cff', 0.12 * len, 'multiply');
        vinheta(g, 0.45 * len, '#0a1a6c');
      }
      if (u < 0.05) clarao(g, 0.6 - u * 12);
      chances(g, 5, T);
      return;
    }
    if (t < 12 * B + 0.12) {
      // AMONGO passa trapaceando e aciona o martelo
      const u = t - 10 * B,
        az = z + map(u, 0, 0.8, -1.6, 7.6, (q) => Math.floor(q * 5) / 5 + 0.03),
        ax = [2.6, -2.2, 2.4, -1.6, 2.2, 2.0][Math.min(5, Math.floor(u / 0.16))],
        cn = mundo(g, 'dia', {
          pos: [lerp(-1.6, 1.4, u), 2.5, z - 6.4],
          alvo: [0.2, 1.5, z + 6],
          fov: 48,
          roll: Math.sin(u * 7) * 0.02,
          dy: Math.sin(t * 45) * 4,
        });
      pista(cn, { z0: z - 8, z1: z + 95 });
      portas(cn, 12 * B * V + 34);
      const mz = (12 * B + 0.12 - 3 * B) * V + 0.9,
        giro = u < 0.52 ? -1.2 : -1.2 + E.inCubic(clamp((u - 0.52) / 0.4)) * 2.5;
      martelo(cn, [-3.4, 0, mz], giro - 0.3, { deitado: true, comp: 3.7, y: 1.0 });
      for (let i = 0; i < 5; i++) jj(cn, [[-3.8, 3.6, 3.2, -3, 4][i], 0, z + 6 + i * 3.1], 0, poseJ(corridaJ(t * 3.1 + i * 0.3)), i + 5);
      const olha = u > 0.34;
      amoGlitch(
        cn,
        [ax, 0, az],
        olha ? PI * 0.96 : 0,
        poseA(andarA(t * 3.4), {
          rosto: { olho: 'riso', boca: 'risada', abre: 0.5 + 0.5 * Math.abs(Math.sin(t * 18)) },
          bD: olha ? [44, -40, 20] : null,
          maoD: 'joinha',
        }),
        t,
      );
      dani(
        cn,
        [0, 0, z],
        0,
        pose(corrida(t * 3.3, { estilo: 'anime', passada: 64, altura: 56, incl: 0.6, pulo: 14 }), {
          rosto: ROSTO.susto,
          cauda: { ang: PI / 2 + 0.6 * Math.sin(t * 9), onda: 0.5, fase: t * 24, comp: 1.6 },
        }),
        { des: { t } },
      );
      cn.desenhar();
      linhasFoco(g, 960, 470, { r0: 560, n: 70, cor: '#fff', alfa: 0.7, sem: Math.floor(t * 20) });
      if (hash(Math.floor(t * 18)) < 0.4) glitch(g, c, 0.28, Math.floor(t * 18));
      frase(g, u - 0.12, 'TRAPAÇA!', { x: 1430, y: 330, tam: 110, dur: 0.75, cor: '#ff8903', borda: '#fff', ang: 0.08 });
      chances(g, 5, T);
      return;
    }
    const u = t - (12 * B + 0.12);
    if (u < 0.16) {
      // pancada: quadros de impacto
      raiosSol(g, 1050, 540, 22, 0.2, '#ffffff', '#ffd23c');
      const s = 4.2,
        k = u / 0.16;
      danicraft(
        g,
        pose({
          rosto: { olho: 'x', boca: 'grito', abre: 1, queixo: 18 },
          chapeu: 1,
          hatY: 60,
          hatR: 0.5,
          bE: [-60, -30, 0],
          bD: [50, -40, 0],
          maoE: 'aberta',
          maoD: 'aberta',
          pE: [-46, -30, 0],
          pD: [30, -44, 0],
          peito: { lado: -0.3 },
        }),
        { x: 1190 + k * 40, y: 1130, s, yaw: -0.5, roll: 0.35, t },
      );
      g.save();
      g.translate(470 + k * 60, 560);
      g.rotate(0.16);
      g.scale(1.9, 1.9);
      for (let i = 0; i < 3; i++) {}
      peca(
        g,
        arred(
          [
            [-420, -34],
            [-120, -34],
            [-120, 34],
            [-420, 34],
          ],
          12,
        ),
        { cor: '#fff6ff', som: '#b8a4e0', luz: [-4, -14], lw: 6 },
      );
      peca(
        g,
        arred(
          [
            [-150, -190],
            [120, -190],
            [120, 190],
            [-150, 190],
          ],
          50,
        ),
        { cor: COR3.rosa, som: '#a82a8c', luz: [-20, -24], lw: 7 },
      );
      g.restore();
      estrelaImpacto(g, 860, 540, 640, 0.32 + k * 0.2, { sem: 3, n: 15, lw: 10 });
      linhasFoco(g, 860, 540, { r0: 420, n: 90, cor: '#150b1c', alfa: 1, sem: Math.floor(t * 30), larg: 1.4 });
      if (u < 0.05) duasCores(g, [255, 255, 255], [20, 8, 40]);
      else if (u < 0.1) duasCores(g, [255, 210, 60], [150, 0, 60]);
      return;
    }
    // voando para fora + carimbo
    const v = u - 0.16,
      tC = 14 * B,
      cn = mundo(g, 'dia', { pos: [0, 3 + v * 3, -9], alvo: [0, 4 + v * 7, 6], fov: 50, roll: v * 0.12 });
    pista(cn, { z0: -12, z1: 90 });
    martelo(cn, [-3.4, 0, 2], 1.4 + v * 4, { deitado: true, comp: 3.7, y: 1 });
    cn.desenhar();
    const e = clamp(v / 1.3),
      x = lerp(700, 1500, E.outQuad(e)),
      y = lerp(620, 200, E.outQuad(e)) + e * e * 60,
      s = lerp(3.0, 0.5, E.outCubic(e));
    for (let i = 3; i > 0; i--) {
      g.globalAlpha = 0.16;
      danicraft(g, VOO(v), { x: x - i * 46 * (1 - e), y: y + 160 * s + i * 40 * (1 - e), s, roll: (v - i * 0.03) * 13, piv: [0, -160, 0], t });
      g.globalAlpha = 1;
    }
    danicraft(g, VOO(v), { x, y: y + 160 * s, s, roll: v * 13, piv: [0, -160, 0], t });
    chapeuSolto(g, { x: x + 120 * s, y: y - 150 * s - v * 60, s: s * 0.95, roll: -v * 9 });
    riscos(g, t, { ang: 0.5, n: 26, vel: 5200, alfa: 0.6 });
    if (t > tC) tingir(g, '#5a1a6c', 0.45 * clamp((t - tC) * 8), 'multiply');
    carimbo(g, t - tC, 'ELIMINADO!');
    chances(g, 4, T, { perdeu: clamp((t - tC - 0.05) * 2.2) });
  },
};
/** mistura duas poses do DANI (rosto fica com o de maior peso) */
export function misturaPose(a, b, k) {
  if (k <= 0.001) return a;
  if (k >= 0.999) return b;
  const o = { ...a };
  for (const q in a) {
    if (q === 'rosto' || typeof a[q] === 'string') {
      o[q] = k < 0.5 ? a[q] : b[q];
      continue;
    }
    o[q] = mis(a[q], b[q], k);
  }
  return o;
}
const mis = (a, b, k) =>
  typeof a === 'number' && typeof b === 'number'
    ? a + (b - a) * k
    : Array.isArray(a) && Array.isArray(b)
      ? a.map((v, i) => mis(v, b[i], k))
      : a && b && typeof a === 'object' && typeof b === 'object' && !Array.isArray(a) && !Array.isArray(b)
        ? Object.fromEntries(Object.keys(a).map((q) => [q, mis(a[q], b[q] ?? a[q], k)]))
        : k < 0.5
          ? a
          : b;

// ------------------------------------------------------------------ 14. chance 2: ilha de sobrevivência
const pulaBarra = (a, b) => {
  let d = (((a - b) % PI) + PI) % PI;
  if (d > PI / 2) d -= PI;
  return d;
}; // distância angular até a barra (serve para as duas pontas)
function cenaIlha(g, T, cam, a1, a2, { rastro = 0, semDani = false, forca = 0, semJ = [] } = {}) {
  const cn = mundo(g, 'tarde', cam);
  for (const [x, y, z, r] of [
    [-19, -3, 16, 3],
    [21, -1, 22, 3.6],
    [-9, -5, 30, 2.6],
  ]) {
    ilha(cn, [x, y, z], r, { cor: '#7be07a', cor2: '#a6f08c', lado: '#c98a5a' });
    palmeira(cn, [x, y, z], 1.15, T, x);
  }
  ilha(cn, [0, 0, 0], 7.2, { giro: 0.1 });
  barrasGira(cn, [0, 0, 0], a1, a2, { rastro });
  const gente = [0.5, 1.35, 2.2, 3.9, 4.8, 5.7];
  gente.forEach((a, i) => {
    if (semJ.includes(i)) return;
    const d = pulaBarra(a, a1),
      h = Math.max(0, Math.cos((clamp(d / 0.62, -1, 1) * PI) / 2)) * 1.25,
      r = 4.8 + (i % 2) * 0.9;
    jj(
      cn,
      [Math.sin(a) * r, h, Math.cos(a) * r],
      a + PI + (i % 2 ? PI / 2 : 0),
      poseJ(
        h > 0.1
          ? { bE: [-34, -30 * h, 6], bD: [34, -30 * h, 6], pE: [-20, -14 * h, 14], pD: [20, -14 * h, -8], est: 1.06, olho: 'normal' }
          : { olho: 'normal' },
      ),
      i + 1,
      { chao: 0 },
    );
  });
  if (!semDani) {
    const a = 3.3,
      d = pulaBarra(a, a1),
      h = Math.max(0, Math.cos((clamp(d / 0.6, -1, 1) * PI) / 2)) * 1.35;
    dani(
      cn,
      [Math.sin(a) * 4.4, h, Math.cos(a) * 4.4],
      PI + 0.3,
      pose(
        h > 0.08
          ? {
              raiz: [0, -88, 0],
              pE: [-20, -46, 26],
              pD: [22, -40, 14],
              bE: [-48, -34, 14],
              bD: [48, -34, 14],
              maoE: 'aberta',
              maoD: 'aberta',
              rosto: ROSTO.animado,
              hatY: 10 * h,
              cauda: { ang: -0.8, onda: 0.4, fase: T * 16, comp: 1.4 },
            }
          : {
              raiz: [0, -78, 0],
              bE: [-24, 40, 30],
              bD: [24, 40, 30],
              maoE: 'aberta',
              maoD: 'aberta',
              pE: [-24, -17, 0],
              pD: [24, -17, 0],
              rosto: { boca: 'sorriso', px: Math.sin(T * 6) },
              peito: { incl: 0.15 },
              cauda: { ang: 1.3, onda: 0.2, fase: T * 8, comp: 1.1 },
            },
      ),
      { chao: 0, des: { t: T } },
    );
  }
  void forca;
  return cn;
}
const cIlha = {
  nome: 'ilha',
  dur: 4.8,
  sons: [
    [0, 'whoosh', 0.6],
    [0.1, 'barra_gira', 0.7],
    [0.5, 'boing', 0.6, -0.2],
    [1.25, 'boing', 0.6, 0.1],
    [5 * B, 'tecla', 0.9],
    [5.4 * B, 'alarme', 0.6],
    [6 * B, 'sobe_motor', 0.9],
    [8 * B, 'barra_louca', 1],
    [8.35 * B, 'pancada', 1],
    [8.5 * B, 'pancada', 0.7],
    [9 * B, 'voando', 0.7],
    [9.5 * B, 'estrelinha', 1],
    [10.5 * B, 'carimbo', 0.95],
    [10.7 * B, 'erro', 0.6],
  ],
  vozes: [[2.05, 'amongo_facil']],
  f(g, c, t, T) {
    if (t < 5 * B) {
      const k = t / (5 * B),
        a = lerp(-0.7, 0.35, E.io(k)),
        R = lerp(17, 13.2, E.outCubic(k));
      const cn = cenaIlha(
        g,
        T,
        { pos: [Math.sin(a) * R, lerp(7.5, 4.6, k), -Math.cos(a) * R], alvo: [0, 1, 0], fov: 46 },
        t * 2.6 + 0.4,
        -t * 2.1 + 1.4,
      );
      cn.desenhar();
      chances(g, 4, T);
      cartelaFase(g, t - 0.05, 'CHANCE 2', 'ILHA DE SOBREVIVÊNCIA', { dur: 1.75, cor: '#ff8a2f' });
      if (t < 0.08) clarao(g, 0.8 - t * 10);
      return;
    }
    if (t < 8 * B) {
      // o painel do hacker
      const u = t - 5 * B;
      fundoVel(g, t, { ang: -0.2, cores: ['#1a0a2c', '#3a1450', '#6a1c5c', '#ff8903'], vel: 1500, n: 40 });
      g.fillStyle = 'rgba(10,0,20,.45)';
      g.fillRect(0, 0, W, H);
      const e = E.outBack(clamp(u * 4)),
        val = u < 0.42 ? 1 : Math.floor(lerp(1, 999, E.inCubic(clamp((u - 0.42) / 0.5)))),
        tr = tremor(t, map(u, 0.42, 1.1, 0, 14));
      comLuz(
        g,
        'vil',
        (q) =>
          amongo(
            q,
            poseA({
              rosto: { olho: u > 0.5 ? 'riso' : 'mau', boca: u > 0.42 ? 'risada' : 'serrada', abre: 0.5 + 0.5 * Math.abs(Math.sin(t * 17)) },
              bE: { tela: [lerp(-60, -168, e), lerp(-60, -96 - 46 * E.outExpo(clamp((u - 0.4) * 5)), e)], z: 90 },
              maoE: 'apontar',
              bD: [36, 60, 30],
            }),
            { x: 1440 + tr[0], y: 1240 + tr[1], s: 3.7, yaw: -0.5, t },
          ),
        { rim: [{ cor: '#5bff8a', dx: 11, dy: 3, alfa: 0.9 }] },
      );
      g.save();
      g.translate(560 + tr[1], 520);
      g.scale(e, e);
      g.transform(1, -0.07, 0, 1, 0, 0);
      g.fillStyle = 'rgba(4,26,18,.92)';
      const q = arred(
        [
          [-430, -290],
          [430, -290],
          [430, 290],
          [-430, 290],
        ],
        26,
      );
      g.fill(q);
      g.lineWidth = 8;
      g.strokeStyle = '#5bff8a';
      g.stroke(q);
      g.save();
      g.clip(q);
      g.font = '26px VT323';
      g.fillStyle = 'rgba(91,255,138,.28)';
      g.textAlign = 'left';
      for (let j = 0; j < 22; j++) {
        let s = '';
        for (let i = 0; i < 70; i++) s += '01 {}</>;='[Math.floor(hash(i * 7 + j * 31 + Math.floor(t * 9)) * 10)];
        g.fillText(s, -420, -270 + j * 27);
      }
      g.restore();
      letreiro(g, 'HACK.EXE', -400, -232, { fonte: 'VT323', tam: 74, cor: '#5bff8a', alinh: 'left' });
      letreiro(g, 'VELOCIDADE', 0, -110, { fonte: 'Anton', tam: 78, cor: '#fff', esp: 6 });
      letreiro(g, 'x' + val, 0, 60, {
        fonte: 'Titan',
        tam: 210 + 40 * map(val, 1, 999, 0, 1),
        cor: mc('#5bff8a', '#ff2a4a', val / 999),
        bordas: [[14, '#031408']],
      });
      const f = map(val, 1, 999, 0.04, 1);
      g.fillStyle = '#0e3a26';
      g.fill(
        arred(
          [
            [-370, 190],
            [370, 190],
            [370, 236],
            [-370, 236],
          ],
          22,
        ),
      );
      g.fillStyle = mc('#5bff8a', '#ff2a4a', val / 999);
      g.fill(
        arred(
          [
            [-370, 190],
            [-370 + 740 * f, 190],
            [-370 + 740 * f, 236],
            [-370, 236],
          ],
          22,
        ),
      );
      g.fillStyle = '#fff';
      g.beginPath();
      g.arc(-370 + 740 * f, 213, 38, 0, TAU);
      g.fill();
      g.lineWidth = 7;
      g.strokeStyle = TINTA;
      g.stroke();
      g.restore();
      if (hash(Math.floor(t * 22)) < 0.35) glitch(g, c, 0.2 + 0.4 * map(u, 0.4, 1.1, 0, 1), Math.floor(t * 22));
      chances(g, 4, T);
      return;
    }
    if (t < 9.5 * B) {
      // velocidade máxima
      const u = t - 8 * B,
        a = 1.2 + u * 34,
        hit = 0.14,
        foi = [0, 2, 4, 5].filter((_, i) => u > 0.04 + i * 0.05),
        tr = tremor(t, 16),
        cn = cenaIlha(g, T, { pos: [3.2, 3.4, -11.5], alvo: [0, 1.6 + u * 1.5, 0], fov: 48, dx: tr[0], dy: tr[1], roll: u * 0.12 }, a, -a * 0.8, {
          rastro: 5,
          semDani: u > hit,
          semJ: foi,
        });
      cn.add(6, () => {});
      cn.desenhar(); // discos borrados
      foi.forEach((i, k) => {
        const w = u - (0.04 + k * 0.05),
          an = [0.5, 0, 2.2, 0, 4.8, 5.7][i] ?? 1,
          p = cn.p([Math.sin(an) * (5 + w * 26), 1 + w * 14 - w * w * 6, Math.cos(an) * (5 + w * 16)]);
        if (p)
          jujuba(g, poseJ({ bE: [-52, -30, 0], bD: [52, -30, 0], pE: [-34, -8, 0], pD: [34, -8, 0], olho: 'susto' }), visualJ(i + 1), {
            x: p[0],
            y: p[1],
            s: p[2] / 100,
            roll: w * 16,
            piv: [0, -100, 0],
          });
      });
      if (u > hit) {
        const w = u - hit,
          q = clamp(w / 0.44),
          x = lerp(780, 1220, q),
          y = lerp(620, -140, E.outQuad(q)),
          s = lerp(2.4, 0.7, q);
        for (let i = 3; i >= 0; i--) {
          g.globalAlpha = i ? 0.18 : 1;
          danicraft(g, VOO(w, { rosto: { ...ROSTO.susto, olho: 'x' } }), {
            x: x - i * 24,
            y: y + 160 * s + i * 60,
            s,
            roll: (w - i * 0.02) * 17,
            piv: [0, -160, 0],
            t,
            smear: { ang: -1.2, k: 0.25 },
          });
        }
        g.globalAlpha = 1;
        if (w < 0.3) estrelaImpacto(g, 800, 620, 520, w * 3.2, { sem: 9, n: 15 });
        if (w < 0.05) duasCores(g, [255, 255, 255], [90, 20, 120]);
      }
      linhasFoco(g, 960, 560, { r0: 520, n: 70, cor: '#fff', alfa: 0.7, sem: Math.floor(t * 24) });
      chances(g, 4, T);
      return;
    }
    const u = t - 9.5 * B,
      w = u - B;
    g.drawImage(CEUS.tarde(), -390 - u * 20, -140 + u * 30, 2700, 1500);
    const k = pulso(u, 0, 0.7);
    if (u < 0.12)
      linha(
        g,
        [
          [lerp(1060, 1300, u / 0.12), lerp(860, 520, u / 0.12)],
          [lerp(1100, 1420, u / 0.12), lerp(760, 330, u / 0.12)],
        ],
        16 * (1 - u * 7),
        '#fff',
      );
    brilho(g, 1420, 330, 460, k * 1.15, { rot: u * 1.4, cor2: '#ffe27a' });
    onda(g, 1420, 330, 300 * clamp(u * 3), 12 * (1 - clamp(u * 3)), { cor: '#fff' });
    letreiro(g, 'plim!', 1600, 240, {
      fonte: 'Bangers',
      tam: 104,
      cor: '#fff',
      ang: -0.12,
      bordas: [[11, '#a0308c']],
      esc: E.outBack(clamp((u - 0.05) * 6)),
    });
    carimbo(g, w, 'ELIMINADO!', { y: 660, tam: 230, raio: 860 });
    chances(g, 3, T, { perdeu: clamp(w * 2.6) });
  },
};

// ------------------------------------------------------------------ 15. chance 3: Robô Rino
function arena(g, T, cam, { nome = 'areia' } = {}) {
  const cn = mundo(g, nome, cam);
  for (const [x, y, z, r] of [
    [-26, -4, 20, 4],
    [25, -2, 26, 4.4],
  ]) {
    ilha(cn, [x, y, z], r, { cor: '#ffcf8a', cor2: '#ffe2a8', lado: '#b8582c' });
    palmeira(cn, [x, y, z], 1.3, T, x);
  }
  ilha(cn, [0, 0, 0], 11, {
    cor: '#f0a85a',
    cor2: '#ffd08a',
    lado: '#c4562c',
    aneis: [
      [1, '#d8803c'],
      [0.9, '#ffca7c'],
      [0.66, '#f7b463'],
      [0.34, '#ffd894'],
    ],
    n: 20,
  });
  for (let i = 0; i < 22; i++) {
    const a = (i / 22) * TAU,
      p = [Math.sin(a) * 10.6, 0, Math.cos(a) * 10.6];
    if (Math.abs(a - 0) < 0.3 || Math.abs(a - TAU) < 0.3) continue;
    const cz = cn.prof(p);
    if (cz < 2.4) continue;
    cn.add(cz, () => cn.tubo(p, [p[0], 1.1, p[2]], 0.34, i % 2 ? '#fff6ff' : COR3.rosa));
  }
  cn.add(
    cn.prof([0, 0, 12]),
    () => {
      for (const s of [-1, 1]) {
        cn.caixa({ c: [s * 3.6, 0, 12], t: [2.2, 6.4, 2], cor: '#b04ad8', topo: '#d88aff', pad: PAD.faixas(8, '#7a2ab0', ['frente']) });
      }
      cn.caixa({ c: [0, 5.2, 12], t: [9.6, 2.2, 2.2], cor: '#ff5cc8', topo: '#ff9be0', r: 0.4 });
      const img = telao('rino', 900, 200, (q) => {
        q.fillStyle = '#ff5cc8';
        q.fillRect(0, 0, 900, 200);
        letreiro(q, 'ROBÔ RINO', 450, 108, { fonte: 'Titan', tam: 140, cor: '#ffe95a', bordas: [[15, '#6a0a5c']] });
      });
      cn.placa(
        [
          [-4.4, 7.2, 10.8],
          [4.4, 7.2, 10.8],
          [4.4, 5.4, 10.8],
          [-4.4, 5.4, 10.8],
        ],
        img,
      );
      cn.face(
        [
          [-2.5, 0, 11.4],
          [-2.5, 5.2, 11.4],
          [2.5, 5.2, 11.4],
          [2.5, 0, 11.4],
        ],
        '#1a0a2c',
        { lw: 4 },
      );
    },
    -1,
  );
  return cn;
}
const cRino = {
  nome: 'rino',
  dur: 6.4,
  sons: [
    [0, 'ronco_motor', 0.9],
    [0.1, 'passo_pesado', 0.8],
    [0.55, 'passo_pesado', 0.9],
    [2 * B, 'hack_up', 0.8],
    [3 * B, 'rino_ruge', 1],
    [4 * B, 'galope_rino', 0.9],
    [2.35, 'whoosh', 0.9],
    [2.42, 'ole', 0.8],
    [8 * B, 'freada', 0.8],
    [9 * B, 'galope_rino', 1],
    [11 * B - 0.02, 'pancada', 1],
    [11 * B + 0.1, 'voando', 0.6],
    [12 * B, 'vidro_cara', 1],
    [12.4 * B, 'escorrega', 0.8],
    [14 * B, 'carimbo', 0.95],
    [14.1 * B, 'erro', 0.6],
  ],
  vozes: [
    [2.05, 'dani_ole'],
    [3.75, 'dani_ih'],
  ],
  f(g, c, t, T) {
    if (t < 4 * B) {
      // portão, fumaça e olhos vermelhos
      const hk = t > 2 * B,
        u = t - 2 * B;
      if (!hk || u > 0.36) {
        const tr = tremor(t, 6 + (u > 0.4 ? 26 * Math.exp(-(u - 0.4) * 3) : pulso((t * 2.2) % 1, 0, 0.3) * 10)),
          zz = lerp(11.5, 6.4, E.outQuad(clamp(t / 1.1))),
          cn = arena(g, T, { pos: [lerp(-2.4, -1.4, t / 1.6), 0.9, -3.5 + t * 0.8], alvo: [0, 2.6, 9], fov: 44, roll: 0.04, dx: tr[0], dy: tr[1] });
        const p = cn.p([0, 0, zz]);
        cn.add(p[3], (q) => {
          cn.sombra([0, 0.02, zz], 2.4, 0.4);
          rinoFrente(q, {
            x: p[0],
            y: p[1],
            s: (p[2] / 100) * 3.6,
            olho: hk ? 'hack' : 'normal',
            roda: t * 1.4,
            sacode: hk ? 1 : 0.4,
            t,
            abaixa: hk ? Math.sin(u * 20) * 2 : 0,
            cab: Math.sin(t * 7) * 0.03,
          });
          for (const s of [-1, 1])
            for (let k = 0; k < 2; k++) {
              const v = (t * 1.6 + k * 0.5) % 1;
              poeira(q, p[0] + s * p[2] * 0.6, p[1] - p[2] * 1.0, v, {
                r: p[2] * 0.3,
                esp: p[2] * 1.4,
                sobe: 40,
                n: 4,
                ang0: s > 0 ? -0.5 : PI - 0.3,
                ang1: s > 0 ? 0.3 : PI + 0.5,
                cor: '#fff',
                som: '#e0b8c8',
                sem: k + s,
              });
            }
        });
        cn.desenhar();
        for (let i = 0; i < 5; i++) {
          const v = (t * 0.7 + i / 5) % 1;
          poeira(g, 960 + (i - 2) * 240, p[1] + 10, v, { r: 90, esp: 240, n: 7, cor: '#ffe6c0', som: '#e0a070', lw: 5, sem: i + 3 });
        }
        if (hk) {
          linhasFoco(g, 960, 480, { r0: 540, n: 90, cor: '#ff1f3c', alfa: 0.85, sem: Math.floor(t * 20) });
          tingir(g, '#ff2038', 0.2, 'screen');
        }
      } else {
        // AMONGO aperta o botão: close dos olhos
        g.fillStyle = '#c11f8f';
        g.fillRect(0, 0, W, H);
        const k = smooth((u - 0.1) / 0.12),
          z = 1 + u * 0.3;
        g.save();
        g.translate(960, 540);
        g.scale(z, z);
        rinoFrente(g, { x: 0, y: 980, s: 17, olho: k > 0.5 ? 'hack' : 'normal', t, sacode: 0.5 });
        g.restore();
        if (k > 0 && k < 1) clarao(g, 0.6, '#ff2038');
        glitch(g, c, 0.55, Math.floor(t * 24));
        letreiro(g, 'AMONGO.EXE', 960, 860, {
          fonte: 'VT323',
          tam: 120,
          cor: '#5bff8a',
          bordas: [[10, '#031408']],
          alfa: Math.floor(t * 14) % 2 ? 1 : 0.4,
        });
      }
      vinheta(g, 0.45, '#3a0a00');
      chances(g, 3, T);
      cartelaFase(g, t - 0.02, 'CHANCE 3', 'ILHA DO ROBÔ RINO', { dur: 1.55, cor: '#ff5cc8' });
      if (t < 0.08) clarao(g, 0.8 - t * 10);
      return;
    }
    if (t < 8 * B) {
      // olé!
      const u = t - 4 * B,
        lent = K(u, [
          [0, 0],
          [0.62, 0.62, E.lin],
          [1.16, 0.8, E.lin],
          [1.6, 1.24, E.inQuad],
        ]),
        rx = lerp(-15, 13.5, lent / 1.24),
        des = smooth((lent - 0.5) / 0.14) * smooth((1.1 - lent) / 0.2),
        cn = arena(g, T, { pos: [0.6, 1.7, -8.4 + des * 0.8], alvo: [0.3, 1.9, 4], fov: 46, roll: -0.03 + des * 0.06 });
      const p = cn.p([rx, 0, 0.8]);
      if (p)
        cn.add(p[3], (q) => {
          cn.sombra([rx, 0.02, 0.8], 2.8, 0.35);
          rino(q, {
            x: p[0],
            y: p[1],
            s: (p[2] / 100) * 3.2,
            dir: 1,
            olho: 'hack',
            roda: lent * 5,
            incl: -0.03 + 0.02 * Math.sin(t * 30),
            cab: 0.16,
            sacode: 0.6,
            t,
            boca: 0.4,
          });
        });
      const giro = PI - 0.25 + des * 1.0 + TAU * smooth((lent - 1.0) / 0.2);
      dani(
        cn,
        [0.4 + des * 0.4, 0, -1.6 - des * 1.1],
        giro,
        pose({
          raiz: [0, -84 - 4 * des, 0],
          peito: { incl: -0.3 * des, lado: 0.16 * des },
          bE: [-22, 40 - 60 * des, 20],
          bD: { corpo: [64, -150 - 16 * des, 30] },
          maoD: 'punho',
          maoE: des > 0.2 ? 'aberta' : 'punho',
          pE: [-16, -17, 6],
          pD: [22, -17, -12 * des],
          rosto: des > 0.3 ? { ...ROSTO.animado, olho: 'feliz' } : ROSTO.decidido,
          cauda: null,
          cab: { yaw: -0.75 * des, roll: 0.06 * des },
        }),
        { des: { t } },
      );
      cn.desenhar();
      // cachecol na mão, como capa de toureiro
      const l = cn.p([0.4 + des * 0.4 + lerp(-0.75, 0.75, des), 1.5 + des * 0.2, -1.9 - des * 1.1]);
      if (l) capa(g, l[0], l[1], l[2] / 100, t, des);
      for (let k = 0; k < 7; k++) {
        const v = (lent * 2.4 + k / 7) % 1,
          q = cn.p([rx - 2.4 - v * 4, 0.1, 0.8]);
        if (q) poeira(g, q[0], q[1], v, { r: q[2] * 0.55, esp: q[2] * 1.6, n: 6, cor: '#ffe6c0', som: '#e0a070', sem: k });
      }
      riscos(g, lent, { n: 34, vel: 9000, alfa: 0.7 * (1 - des * 0.6), cor: '#fff3d0' });
      if (des > 0.05) {
        tingir(g, '#2a0a5c', 0.25 * des, 'multiply');
      }
      frase(g, u - 0.72, 'OLÉ!', { x: 480, y: 340, tam: 220, dur: 0.72, cor: '#ffe95a', borda: '#ff2a6d', ang: -0.1 });
      chances(g, 3, T);
      return;
    }
    if (t < 11 * B) {
      // freada, meia-volta e carga de frente
      const u = t - 8 * B;
      if (u < 0.4) {
        const cn = arena(g, T, { pos: [2, 1.4, -7.5], alvo: [4.4, 1.8, 4], fov: 44, roll: 0.05 }),
          rx = 5 + E.outCubic(clamp(u * 2.4)) * 2.4,
          vira = u > 0.24,
          p = cn.p([rx, 0, 1]);
        cn.add(p[3], (q) =>
          rino(q, {
            x: p[0],
            y: p[1],
            s: (p[2] / 100) * 3.2,
            dir: vira ? -1 : 1,
            olho: 'hack',
            roda: -u * 4,
            incl: vira ? 0.02 : -0.12,
            sacode: 1,
            t,
            est: vira ? 0.94 : 1.05,
          }),
        );
        cn.desenhar();
        for (let k = 0; k < 6; k++)
          poeira(g, p[0] - 260 + k * 110, p[1], clamp(u * 2 + k * 0.06), { r: 90, esp: 260, n: 8, cor: '#ffe6c0', som: '#e0a070', sem: k });
        riscos(g, t, { n: 24, vel: 6000, alfa: 0.6 });
        chances(g, 3, T);
        return;
      }
      const v = (u - 0.4) / 0.8,
        e = E.inQuad(clamp(v)),
        tr = tremor(t, 8 + e * 24),
        cn = arena(g, T, { pos: [0, 1.2, -6.2], alvo: [0, 1.9, 6], fov: 48, dx: tr[0], dy: tr[1], roll: Math.sin(t * 16) * 0.015 }),
        zz = lerp(9, -1.1, e),
        p = cn.p([0, 0, zz]);
      cn.add(p[3], (q) => {
        cn.sombra([0, 0.02, zz], 2.6, 0.4);
        rinoFrente(q, { x: p[0], y: p[1], s: (p[2] / 100) * 3.5, olho: 'hack', roda: t * 5, sacode: 1, t, abaixa: 5 });
      });
      dani(
        cn,
        [lerp(0.5, 0.2, v), 0, -2.4],
        PI,
        pose({
          rosto: v < 0.42 ? { olho: 'feliz', boca: 'sorrisao', abre: 0.6 } : { ...ROSTO.susto, suor: 1, px: 0.9, queixo: 20 },
          cab: { yaw: v < 0.42 ? 0 : 0.9 * smooth((v - 0.42) * 6) },
          bE: v < 0.42 ? [-50, 10, 20] : [-40, -20, 24],
          bD: v < 0.42 ? [28, -56, 10] : [40, -20, 24],
          maoD: v < 0.42 ? 'vitoria' : 'aberta',
          maoE: 'aberta',
          cauda: { ang: 1.4, onda: 0.2, fase: t * 9, comp: 1.1 },
        }),
        { des: { t } },
      );
      cn.desenhar();
      linhasFoco(g, 960, 480, { r0: 500 - e * 160, n: 90, cor: v < 0.42 ? '#ffffff' : '#ff1f3c', alfa: 0.9, sem: Math.floor(t * 22), larg: 1.2 });
      chances(g, 3, T);
      if (v > 0.93) clarao(g, (v - 0.93) * 14);
      return;
    }
    const u = t - 11 * B;
    if (u < 0.16) {
      raiosSol(g, 960, 540, 20, 0.1, '#ffffff', '#ff5cc8');
      rinoFrente(g, { x: 960, y: 1220, s: 8.6, olho: 'hack', t, cab: 0.05 });
      danicraft(
        g,
        pose({
          rosto: { olho: 'x', boca: 'grito', abre: 1 },
          chapeu: 1,
          hatY: 70,
          bE: [-70, -30, 0],
          bD: [70, -30, 0],
          maoE: 'aberta',
          maoD: 'aberta',
          pE: [-60, -20, 0],
          pD: [60, -20, 0],
          peito: { incl: -0.3 },
        }),
        { x: 960, y: 700 - u * 300, s: 2.3, roll: 0.1, t },
      );
      estrelaImpacto(g, 960, 600, 700, 0.3 + u, { sem: 5, n: 17, lw: 10 });
      linhasFoco(g, 960, 560, { r0: 460, n: 90, cor: TINTA, sem: Math.floor(t * 30), larg: 1.4 });
      if (u < 0.05) duasCores(g, [255, 255, 255], [60, 0, 50]);
      else if (u < 0.1) duasCores(g, [255, 92, 200], [40, 0, 60]);
      return;
    }
    // cara no vidro da câmera
    const v = u - 0.16,
      cn = arena(g, T, { pos: [0, 1.6, -9], alvo: [0, 2.2, 6], fov: 48 }),
      p = cn.p([1.6, 0, 3]);
    cn.add(p[3], (q) =>
      rino(q, { x: p[0], y: p[1], s: (p[2] / 100) * 3.2, dir: -1, olho: 'hack', roda: 0, sacode: 0.4, t, cab: Math.sin(t * 9) * 0.08 }),
    );
    cn.desenhar();
    const ch = clamp(v / 0.24);
    if (ch < 1) {
      const s = lerp(0.5, 6.4, E.inQuad(ch));
      danicraft(g, VOO(v, { rosto: ROSTO.susto }), { x: 960, y: lerp(560, 560, ch) + 160 * s, s, roll: v * 26, piv: [0, -160, 0], t });
      linhasFoco(g, 960, 540, { r0: 420, n: 60, cor: '#fff', alfa: 0.8, sem: Math.floor(t * 22) });
    } else {
      const w = v - 0.24,
        desce = E.inQuad(clamp((w - 0.36) / 1.1)) * 640,
        sq = 1 + 0.16 * Math.exp(-w * 9) * Math.cos(w * 40);
      vidroRachado(g, 960, 470, w);
      caraNoVidro(g, 960 + Math.sin(w * 3) * 6, 520 + desce, 6.2 * sq, 6.2 * (2 - sq), w);
      if (w > 0.36) {
        g.save();
        g.globalAlpha = 0.35;
        g.fillStyle = '#dff4ff';
        for (const x of [700, 860, 1080, 1210]) g.fillRect(x, 330, 26, desce + 120);
        g.restore();
      }
      if (w < 0.06) clarao(g, 0.9 - w * 14);
      const s2 = tremor(t, 30 * Math.exp(-w * 8));
      void s2;
    }
    if (t > 14 * B) tingir(g, '#5a1a6c', 0.4 * clamp((t - 14 * B) * 8), 'multiply');
    carimbo(g, t - 14 * B, 'ELIMINADO!', { y: 420, tam: 220 });
    chances(g, t > 14 * B ? 2 : 3, T, { perdeu: t > 14 * B ? clamp((t - 14 * B - 0.05) * 2.2) : 1 });
  },
};
/** capa de toureiro com as cores do cachecol */
function capa(g, x, y, s, t, k) {
  const cs = ['#FF1420', '#FF7D05', '#FFE00A', '#3BFF01', '#01FFBE', '#0A84FF'];
  g.save();
  g.translate(x, y);
  g.scale(s, s);
  g.rotate(-0.2 * k);
  const w = 18,
    P = (i, v) => [i * w - 54 + Math.sin(t * 13 + v * 3 + i * 0.5) * 9 * v, v * 118 + Math.cos(t * 11 + i) * 6 * v - k * v * 40 * Math.sin(i * 0.5)];
  for (let i = 0; i < 6; i++) {
    const c = suave([[...P(i, 0), 1], [...P(i + 1, 0), 1], P(i + 1, 0.5), [...P(i + 1, 1), 1], [...P(i, 1), 1], P(i, 0.5)]);
    peca(g, c, { cor: cs[i], som: mc(cs[i], '#3a0a5c', 0.45), luz: [-4, -5], lw: 2.6 });
  }
  g.restore();
}
function vidroRachado(g, x, y, k) {
  g.save();
  g.translate(x, y);
  g.globalAlpha = 0.9;
  for (let i = 0; i < 13; i++) {
    const a = (i / 13) * TAU + hash(i) * 0.4,
      L = (320 + hash(i + 4) * 420) * E.outExpo(clamp(k * 9));
    const p = [[0, 0]];
    for (let j = 1; j <= 4; j++)
      p.push([(Math.cos(a + (hash(i * 5 + j) - 0.5) * 0.25) * L * j) / 4, (Math.sin(a + (hash(i * 5 + j) - 0.5) * 0.25) * L * j) / 4]);
    linha(g, p, 5, 'rgba(255,255,255,.95)');
    linha(
      g,
      p.map((q) => [q[0] + 3, q[1] + 4]),
      2.5,
      'rgba(40,60,120,.6)',
    );
  }
  for (const r of [130, 270, 420]) {
    const p = [];
    for (let i = 0; i <= 13; i++) {
      const a = (i / 13) * TAU + hash(i % 13) * 0.4,
        q = r * (0.85 + hash((i % 13) + r) * 0.3) * E.outExpo(clamp(k * 9));
      p.push([Math.cos(a) * q, Math.sin(a) * q]);
    }
    linha(g, p, 3, 'rgba(255,255,255,.75)');
  }
  g.restore();
}
/** rosto amassado no vidro */
function caraNoVidro(g, x, y, sx, sy, w) {
  g.save();
  g.translate(x, y);
  g.scale(sx, sy);
  const lw = 2.4;
  for (const k of [-1, 1]) {
    g.save();
    g.translate(k * 96, -14 + w * 6);
    g.rotate(k * 0.25);
    peca(
      g,
      suave([
        [-22, 20],
        [-26, -4],
        [-18, -30],
        [-9, -8],
        [-4, -36],
        [4, -10],
        [12, -34],
        [15, -6],
        [26, -22],
        [24, 8],
        [16, 26],
        [-8, 30],
      ]),
      { cor: '#FFDDB4', som: '#d9a070', luz: [-3, -3], lw },
    );
    g.restore();
  }
  peca(
    g,
    arred(
      [
        [-58, -52],
        [58, -52],
        [62, 50],
        [-62, 50],
      ],
      14,
    ),
    { cor: '#5E3201', som: '#38190a', luz: [-6, -6], lw },
  );
  g.fillStyle = '#FFDDB4';
  g.fill(
    arred(
      [
        [-44, -42],
        [44, -42],
        [46, 42],
        [-46, 42],
      ],
      13,
    ),
  );
  g.fillStyle = '#fff';
  for (const k of [-1, 1]) {
    const c = arred(
      [
        [k > 0 ? 2 : -50, -20],
        [k > 0 ? 50 : -2, -20],
        [k > 0 ? 50 : -2, 14],
        [k > 0 ? 2 : -50, 14],
      ],
      4,
    );
    g.fill(c);
    g.lineWidth = lw;
    g.strokeStyle = TINTA;
    g.stroke(c);
    for (const d of [-1, 1])
      linha(
        g,
        [
          [k * 26 - 9, -3 - 9 * d],
          [k * 26 + 9, -3 + 9 * d],
        ],
        lw * 1.4,
      );
  }
  const m = suave([
    [-26, 26],
    [-10, 20],
    [12, 21],
    [28, 28],
    [20, 40],
    [0, 43],
    [-20, 39],
  ]);
  g.fillStyle = '#fff';
  g.fill(m);
  g.lineWidth = lw;
  g.stroke(m);
  linha(
    g,
    [
      [-25, 31],
      [0, 29],
      [26, 33],
    ],
    lw * 0.8,
  );
  for (const u of [-14, -3, 8, 18])
    linha(
      g,
      [
        [u, 22],
        [u + 1, 41],
      ],
      lw * 0.5,
      'rgba(30,10,30,.5)',
    );
  g.fillStyle = 'rgba(255,120,110,.45)';
  for (const k of [-1, 1]) {
    g.beginPath();
    g.ellipse(k * 34, 24, 9, 6, 0, 0, TAU);
    g.fill();
  }
  g.restore();
}

// ------------------------------------------------------------------ 16. chance 4: lama rosa subindo
function torreLama(g, T, cam, zD, nivel) {
  const cn = mundo(g, 'roxo', cam);
  const deg = (i) => ({
    c: [[0, 1.6, -1.5, 0.8, -1.2][i % 5] * 1.5, i * 1.75 - 0.9, i * 3.1],
    t: [4.8, 0.9, 3],
    cor: [COR3.ciano, COR3.amar, COR3.verde, COR3.laranja, COR3.roxo][i % 5],
  });
  for (const s of [-1, 1])
    for (let i = 7; i >= 0; i--)
      cn.add(
        cn.prof([s * 6, i * 2, i * 3.4 + 2]),
        () =>
          cn.caixa({
            c: [s * 6.4, -6, i * 3.6 + 1],
            t: [2.6, 10 + i * 2.6, 3.4],
            cor: i % 2 ? '#8a5ae8' : '#6a3fd0',
            pad: PAD.bolas(3, 8, '#a884ff', ['esq', 'dir', 'frente'], 0.26),
          }),
        -0.5,
      );
  for (let i = 0; i < 12; i++) {
    const d = deg(i);
    cn.add(cn.prof([d.c[0], d.c[1], d.c[2]]), () => cn.caixa({ ...d, r: 0.24, pad: PAD.xadrez(4, 3, mc(d.cor, '#ffffff', 0.35), ['topo']) }), -0.6);
  }
  cn.deg = deg;
  void nivel;
  void zD;
  return cn;
}
/** plano da lama no mundo: tudo que estiver abaixo some */
function planoLama(cn, y, t) {
  const pts = [];
  const g = cn.g;
  for (let i = 0; i <= 24; i++) pts.push([lerp(-26, 26, i / 24), y + Math.sin(i * 1.3 + t * 3) * 0.1, 40]);
  const q = cn.pol([...pts, [26, y, -30], [-26, y, -30]]);
  if (q.length < 3) return;
  const c = poli(q);
  g.fillStyle = grad(g, 0, H * 0.35, 0, H, [
    [0, '#ff86cc'],
    [0.4, '#ff4fb0'],
    [1, '#c21f8c'],
  ]);
  g.fill(c);
  g.save();
  g.clip(c);
  for (let i = 0; i < 26; i++) {
    const z = 26 - ((i * 2.1 + t * 0.7) % 34),
      x = Math.sin(i * 7.7) * 11,
      p = cn.p([x, y + 0.02, z]);
    if (!p) continue;
    g.fillStyle = 'rgba(255,190,230,.55)';
    g.beginPath();
    g.ellipse(p[0], p[1], p[2] * (0.6 + hash(i)), p[2] * 0.07, 0, 0, TAU);
    g.fill();
  }
  g.restore();
}
const cLama = {
  nome: 'lama',
  dur: 6.4,
  sons: [
    [0, 'lama_sobe', 0.9],
    [0.05, 'alarme', 0.4],
    [0.3, 'boing', 0.6],
    [0.95, 'boing', 0.6],
    [4 * B, 'boing', 0.7],
    [1.98, 'agarra', 0.9],
    [2.0, 'suspense_corda', 0.5],
    [8 * B, 'passo_pesado', 0.8],
    [9.7 * B, 'pisao', 1],
    [11.4 * B, 'dedo', 0.8],
    [12 * B, 'queda_lenta', 0.9],
    [14 * B, 'splash', 1],
    [14.6 * B, 'carimbo', 0.95],
    [14.7 * B, 'erro', 0.6],
  ],
  vozes: [
    [3.35, 'amongo_tchau'],
    [4.85, 'dani_nao2'],
  ],
  f(g, c, t, T) {
    if (t < 4 * B) {
      const n = t / 0.62 + 0.3,
        i = Math.floor(n),
        f = n - i,
        cam = { pos: [-1.8 + Math.sin(t) * 0.5, 3.0 + n * 1.6, -7.8 + n * 2.6], alvo: [0.2, 2.6 + n * 1.75, 4 + n * 3.0], fov: 50, roll: -0.05 },
        cn = torreLama(g, T, cam),
        a = cn.deg(i + 1),
        b = cn.deg(i + 2),
        q = clamp((f - 0.22) / 0.62),
        hop = Math.sin(PI * q),
        pos = [lerp(a.c[0], b.c[0], q), lerp(a.c[1] + 0.9, b.c[1] + 0.9, q) + hop * 1.35, lerp(a.c[2], b.c[2], q)];
      for (let k = 0; k < 6; k++) {
        const d = cn.deg(k + 2),
          o = [k % 2 ? 1.4 : -1.4, 0];
        if (k + 2 === i + 2) continue;
        jj(cn, [d.c[0] + o[0], d.c[1] + 0.9 + bate(T + k * 0.2, 0.5), d.c[2] + 0.3], 0, puloJ2(k, T), k + 1, { chao: d.c[1] + 0.9 });
      }
      planoLama(cn, -1.6 + t * 1.75, t);
      dani(
        cn,
        pos,
        0.1,
        q > 0 && q < 1
          ? pose({
              raiz: [0, -90, 0],
              peito: { incl: 0.25 },
              pE: [-16, -60, 34],
              pD: [16, -20, -26],
              bE: [-22, -72, 24],
              bD: [22, -72, 24],
              maoE: 'aberta',
              maoD: 'aberta',
              cauda: { ang: 1.9, onda: 0.5, fase: t * 18, comp: 1.5 },
            })
          : pose({ raiz: [0, -62, 0], peito: { incl: 0.5 }, bE: [-20, 34, -36], bD: [20, 34, -36] }),
        { des: { t }, chao: q < 0.5 ? a.c[1] + 0.9 : b.c[1] + 0.9 },
      );
      cn.desenhar(); // lama lambendo a câmera
      lama2D(g, lerp(1010, 905, t / 1.6), t, { amp: 18 });
      vinheta(g, 0.35, '#3a0050');
      chances(g, 2, T);
      cartelaFase(g, t - 0.04, 'CHANCE 4', 'LAMA ROSA SUBINDO', { dur: 1.5, cor: '#ff4fb0', y: 800 });
      if (t < 0.08) clarao(g, 0.8 - t * 10);
      return;
    }
    if (t < 8 * B) {
      // o último salto: a mão na beirada
      const u = t - 4 * B;
      g.drawImage(CEUS.roxo(), -390, -500 + u * 40, 2700, 1500);
      const cam = E.outCubic(clamp((u - 0.38) * 2)),
        z = lerp(1.0, 1.3, cam) + (u > 0.4 ? (u - 0.4) * 0.05 : 0),
        tr = u > 0.38 ? tremor(t, 20 * Math.exp(-(u - 0.38) * 6) + 3) : [0, 0];
      g.save();
      g.translate(W / 2 + tr[0], H / 2 + tr[1]);
      g.scale(z, z);
      g.rotate(-0.03);
      g.translate(-W / 2, -H / 2 + cam * 60);
      for (let i = 0; i < 5; i++) {
        peca(
          g,
          arred(
            [
              [80 + i * 90 - 300, 200 + i * 40],
              [160 + i * 90 - 300, 200 + i * 40],
              [160 + i * 90 - 300, 1500],
              [80 + i * 90 - 300, 1500],
            ],
            16,
          ),
          { cor: i % 2 ? '#8a5ae8' : '#6a3fd0', som: '#3f1f90', luz: [-20, -10], lw: 6 },
        );
      } // plataforma de cima
      const fd = clamp(u / 0.38),
        hx = 1090,
        hy = 372;
      peca(
        g,
        arred(
          [
            [hx - 40, 330],
            [2300, 300],
            [2300, 640],
            [hx - 40, 560],
          ],
          44,
        ),
        { cor: COR3.amar, som: '#d98a12', luz: [-20, -34], lw: 9 },
      );
      g.save();
      g.clip(
        arred(
          [
            [hx - 40, 330],
            [2300, 300],
            [2300, 640],
            [hx - 40, 560],
          ],
          44,
        ),
      );
      g.fillStyle = COR3.rosa;
      for (let i = 0; i < 8; i++)
        g.fill(
          poli([
            [hx - 40 + i * 180, 430],
            [hx + 50 + i * 180, 428],
            [hx + 10 + i * 180, 660],
            [hx - 80 + i * 180, 660],
          ]),
        );
      g.fillStyle = 'rgba(60,0,90,.25)';
      g.fillRect(hx - 60, 500, 1400, 200);
      g.restore();
      const s = 2.0,
        sobe = fd >= 1,
        bal = sobe ? Math.exp(-(u - 0.38) * 1.1) : 0,
        sw = Math.sin((u - 0.38) * 6.5) * 0.16 * bal,
        fx = hx - 112 * s,
        fy = hy + 236 * s,
        px = sobe ? fx + sw * 230 : lerp(330, fx, E.outQuad(fd)),
        py = sobe ? fy + 26 * E.outBack(clamp((u - 0.38) * 5)) : lerp(1230, fy, Math.sin((fd * PI) / 2)) - Math.sin(fd * PI) * 90,
        pux = sobe ? Math.max(0, Math.sin((u - 0.75) * 7)) * 16 * smooth((u - 0.75) * 4) : 0;
      danicraft(
        g,
        pose({
          raiz: [0, -84, 0],
          peito: { incl: sobe ? 0 : 0.2 },
          bE: sobe ? [-30, 34 - 50 * smooth((u - 0.8) * 3), 24] : [-14, -80, 22],
          bD: sobe ? { tela: [(hx + 20 - px) / s, (hy - 4 - py + pux) / s], z: 34 } : [40, -70, 22],
          maoD: sobe ? 'agarra' : 'aberta',
          angD: sobe ? 1.5 : 0,
          maoE: 'aberta',
          pE: [-16, -14 + Math.sin(u * 11) * 9, sobe ? 10 : -30],
          pD: [18, -4 - Math.sin(u * 11) * 9, sobe ? 0 : 34],
          peE: [-0.3, -0.5],
          peD: [0.3, -0.5],
          rosto: sobe ? { ...ROSTO.forca, suor: 1 } : { boca: 'grito', abre: 0.8, sob: [-0.46, -0.4, -0.2] },
          cauda: { ang: 1.7 + sw * 2, onda: 0.25, fase: t * 9, comp: 1.2 },
          hatR: -0.1,
        }),
        {
          x: px,
          y: py - pux,
          s,
          yaw: sobe ? 0.32 : 0.8,
          roll: sw + (sobe ? 0.05 : 0.24),
          piv: sobe ? [100, -230, 0] : [0, -150, 0],
          t,
          bracoFrente: [0, 100],
        },
      );
      if (!sobe) riscos(g, t, { ang: -0.75, n: 24, vel: 5000, alfa: 0.6 });
      g.restore();
      lama2D(g, lerp(980, 880, u / 1.6), t, { amp: 22 });
      if (sobe && u < 0.6) {
        poeira(g, 1120, 380, (u - 0.38) * 3.5, { n: 7, r: 40, esp: 150 });
      }
      vinheta(g, 0.4, '#3a0050');
      chances(g, 2, T);
      return;
    }
    if (t < 12 * B) {
      // Tchauzinho!
      const u = t - 8 * B,
        pisa = u > 0.68,
        sl = [0.9, 1.1, 1.28, 1.42].filter((a) => u > a).length,
        cai = clamp((u - 1.42) / 0.18),
        tr = pisa ? tremor(t, 24 * Math.exp(-(u - 0.68) * 6) + 2) : [0, 0];
      g.drawImage(CEUS.roxo(), -390, -190 - u * 20, 2700, 1500);
      raiosLeves(g, 1180, 420, u * 0.15, 'rgba(255,220,250,.16)');
      g.save();
      g.translate(tr[0], tr[1]);
      const ent = E.outCubic(clamp(u * 2.6)),
        rs = u > 0.3 ? 'risada' : 'serrada',
        inc = map(u, 0.2, 0.6, 0, 0.12);
      comLuz(
        g,
        'vil',
        (q) =>
          amongo(
            q,
            poseA({
              rosto: {
                olho: u > 1.0 ? 'riso' : 'mau',
                boca: bocaFala(t, 3.38, 4.4) > 0.08 || u > 1.0 ? rs : 'serrada',
                abre: Math.max(bocaFala(t, 3.38, 4.4), u > 1.0 ? 0.5 : 0),
                py: 0.6,
              },
              bD: [46, -36 + 6 * Math.sin(u * 15), 30],
              angD: Math.sin(u * 15) * 0.5,
              maoD: 'aberta',
              bE: [-30, 56, 30],
              pE: [-44 - 20 * ent, pisa ? -4 : -46 * pulso(u, 0.3, 0.68), 40],
              incl: inc,
            }),
            { x: lerp(1500, 1200, ent) + tr[1], y: 792, s: 2.42, yaw: -0.3, pitch: -0.3, persp: 700, t },
          ),
        { rim: [{ cor: '#fff0c0', dx: 11, dy: 9, alfa: 0.9 }] },
      );
      peca(
        g,
        arred(
          [
            [420, 770],
            [2200, 740],
            [2200, 1300],
            [420, 1100],
          ],
          50,
        ),
        { cor: COR3.amar, som: '#d98a12', luz: [-22, -46], lw: 10 },
      );
      g.save();
      g.clip(
        arred(
          [
            [420, 770],
            [2200, 740],
            [2200, 1300],
            [420, 1100],
          ],
          50,
        ),
      );
      g.fillStyle = COR3.rosa;
      for (let i = 0; i < 8; i++)
        g.fill(
          poli([
            [400 + i * 270, 870],
            [540 + i * 270, 868],
            [470 + i * 270, 1300],
            [330 + i * 270, 1300],
          ]),
        );
      g.restore();
      // os dedos na beirada, com o pé do AMONGO em cima
      g.save();
      g.translate(690 - cai * 90, 800 + cai * cai * 900);
      for (let i = 0; i < 4; i++) {
        const solto = i < sl,
          e = solto ? E.outBack(clamp((u - [0.9, 1.1, 1.28, 1.42][i]) * 8)) : 0,
          x = -110 + i * 74,
          ama = pisa ? 0.72 : 1;
        peca(
          g,
          suave([
            [x - 32, 140],
            [x - 34, 20 - e * 70],
            [x - 26, -24 * ama - e * 120],
            [x, -40 * ama - e * 132],
            [x + 28, -24 * ama - e * 120],
            [x + 33, 20 - e * 70],
            [x + 31, 140],
          ]),
          { cor: '#FFCE97', som: '#d98f72', luz: [-9, -12], lw: 9 },
        );
      }
      g.restore();
      if (!cai)
        for (let i = 0; i < 4; i++)
          curva(
            g,
            [
              [590 + i * 74, 790],
              [604 + i * 74, 780],
              [618 + i * 74, 790],
            ],
            5,
          );
      if (pisa && u < 1.05) {
        estrelaImpacto(g, 760, 760, 260, (u - 0.68) * 2.7, { sem: 8, n: 11 });
      }
      g.restore();
      letreiro(g, 'TCHAUZINHO!', 560, 330, {
        fonte: 'Bangers',
        tam: 150,
        cor: '#fff',
        ang: -0.08,
        bordas: [
          [14, TINTA],
          [7, '#ff8903'],
        ],
        esc: E.outBack(clamp((u - 0.24) * 5)),
        alfa: clamp((1.5 - u) * 8),
      });
      vinheta(g, 0.35, '#3a0050');
      chances(g, 2, T);
      return;
    }
    const u = t - 12 * B;
    if (u < 0.8) {
      // queda em câmera lenta
      g.drawImage(CEUS.roxo(), -500, -160 - u * 260, 2900, 1620);
      tingir(g, '#2a1070', 0.35, 'multiply');
      for (let i = 0; i < 5; i++) nuvem(g, 200 + i * 420, 900 - u * 900 - i * 90, 1.1, i + 33, { cor: '#e8b8ff', som: '#9a68d8', alfa: 0.7 });
      g.save();
      const p = E.outQuad(clamp(u / 0.8));
      amongo(g, poseA({ rosto: { olho: 'riso', boca: 'risada', abre: 0.6 }, bD: [46, -40 + 8 * Math.sin(u * 14), 20], maoD: 'aberta' }), {
        x: 1250,
        y: 250 - p * 60,
        s: lerp(1.0, 0.72, p),
        yaw: -0.3,
        t,
      });
      peca(
        g,
        arred(
          [
            [1080, 246 - p * 60],
            [2000, 236 - p * 60],
            [2000, 330 - p * 60],
            [1080, 320 - p * 60],
          ],
          20,
        ),
        { cor: COR3.amar, som: '#d98a12', luz: [-6, -14], lw: 5 },
      );
      g.restore();
      const s = 2.6;
      danicraft(
        g,
        pose({
          rosto: { ...ROSTO.triste, boca: 'oh', palp: 0, pup: 0.6 },
          chapeu: 0,
          vento: 1,
          bE: [-46, -62, 40],
          bD: [50, -84, 50],
          maoE: 'aberta',
          maoD: 'aberta',
          pE: [-30, -30, 40],
          pD: [30, -20, 24],
          cauda: { ang: -PI / 2 + 0.2, onda: 0.4, fase: t * 7, comp: 1.8 },
          cab: { roll: -0.1 },
        }),
        {
          x: 900 - u * 30,
          y: 880 + u * 90,
          s,
          yaw: 0.25,
          roll: -0.42 - u * 0.25,
          pitch: -0.35,
          piv: [0, -160, 0],
          t: t * 0.4,
          esvoaca: { ang: -PI / 2, k: 0.7 },
        },
      );
      chapeuSolto(g, { x: 1120 + u * 50, y: 330 - u * 90, s: s * 0.9, roll: 0.4 + u * 0.8 });
      riscos(g, t, { ang: PI / 2, n: 24, vel: 1800, alfa: 0.4 });
      lama2D(g, lerp(1130, 860, E.inQuad(u / 0.8)), t, { amp: 26 });
      vinheta(g, 0.55, '#1a0040');
      chances(g, 2, T);
      return;
    }
    const v = u - 0.8;
    g.fillStyle = '#ff4fb0';
    g.fillRect(0, 0, W, H);
    const sobe = E.outExpo(clamp(v * 3));
    g.drawImage(CEUS.roxo(), -500, -300, 2900, 1620);
    lama2D(g, lerp(560, 640, v), t, { amp: 40 * (1 - v * 0.7) + 14 });
    respingo(g, 960, 600, v * 1.1, { r: 420, n: 26, sem: 2 });
    respingo(g, 960, 600, v * 1.3, { r: 260, n: 16, sem: 9 });
    onda(g, 960, 640, 900 * sobe, 40 * (1 - sobe), { achat: 0.2, cor: '#ffc4e6', alfa: 1 - sobe }); // a mão some por último
    const m = map(v, 0.1, 0.75, 0, 1, E.inQuad);
    g.save();
    g.beginPath();
    g.rect(0, 0, W, 660);
    g.clip();
    g.translate(1000, 480 + m * 330);
    g.scale(3.2, 3.2);
    g.rotate(0.1);
    peca(
      g,
      suave([
        [-13, 90, 1],
        [-13, 20],
        [13, 20],
        [13, 90, 1],
      ]),
      { cor: '#8C01FE', som: '#4a0a9c', luz: [-5, -3], lw: 2.6 },
    );
    peca(
      g,
      suave([
        [-14, 22],
        [-22, 4],
        [-26, -10],
        [-16, -8],
        [-14, -34],
        [-5, -14],
        [-1, -40],
        [6, -14],
        [13, -34],
        [14, -8],
        [24, -18],
        [17, 8],
        [13, 22],
      ]),
      { cor: '#FFCE97', som: '#d98f72', luz: [-3, -4], lw: 2.6 },
    );
    g.restore();
    if (v < 0.07) clarao(g, 0.9 - v * 12, '#ffd6f0');
    tingir(g, '#5a1a6c', 0.35 * clamp((v - 0.24) * 6), 'multiply');
    carimbo(g, v - 0.24, 'ELIMINADO!', { y: 380, tam: 220 });
    chances(g, 1, T, { perdeu: clamp((v - 0.28) * 2.4) });
    clarao(g, map(v, 0.68, 0.8, 0, 1), '#05030c');
  },
};
const puloJ2 = (i, T) => {
  const k = bate(T + i * 0.2);
  return poseJ({ bE: [-26, lerp(20, -70, k), 10], bD: [26, lerp(20, -70, k), 10], est: 1 + (k - 0.5) * 0.12 });
};

// ------------------------------------------------------------------ 17. classificados x eliminados
const cPlacar = {
  nome: 'placar',
  dur: 9.0,
  sons: [
    [0, 'multidao_festa', 0.9],
    [0.05, 'fanfarra', 0.8],
    [6 * B, 'porta_ferro', 0.8],
    [2.5, 'gota', 0.6],
    [3.3, 'gota', 0.5],
    [4.1, 'gota', 0.5],
    [5.1, 'passinho', 0.6],
    [5.35, 'passinho', 0.6],
    [5.6, 'passinho', 0.6],
    [7.0, 'relogio_acorda', 0.9],
    [8.05, 'brilho_oculos', 0.9],
    [8.35, 'punho_fecha', 0.9],
  ],
  vozes: [
    [3.0, 'dani_casa'],
    [7.55, 'dani_vez'],
  ],
  f(g, c, t, T) {
    if (t < 2.4) {
      // classificados: festa do AMONGO
      const k = E.outCubic(clamp(t / 2.4)),
        cn = new Cena(g, { pos: [lerp(-3, 0.4, k), lerp(5.4, 3.6, k), lerp(-15, -12, k)], alvo: [0, 2.9, 2], fov: 44 });
      raiosSol(g, 960, 470, 20, t * 0.3, '#ffc93c', '#ffde6a');
      g.fillStyle = gradR(g, 960, 480, 100, 1200, [
        [0, 'rgba(255,255,255,.6)'],
        [0.5, 'rgba(255,255,255,0)'],
        [1, 'rgba(230,60,160,.45)'],
      ]);
      g.fillRect(0, 0, W, H);
      cn.face(
        [
          [-40, 0, -14],
          [40, 0, -14],
          [40, 0, 9],
          [-40, 0, 9],
        ],
        '#ff8fcf',
      );
      for (let i = 0; i < 9; i++) cn.setor([0, 0.01, 2], 5 + i * 3, 6.5 + i * 3, 0, TAU, '#ffa8dc');
      for (const [x, h, n, cor] of [
        [-3.4, 1.5, '2', COR3.ciano],
        [3.4, 1.1, '3', COR3.laranja],
        [0, 2.4, '1', COR3.roxo],
      ]) {
        cn.add(
          cn.prof([x, 0, 2.8]),
          () =>
            cn.caixa({
              c: [x, 0, 2.8],
              t: [3.2, h, 2.8],
              cor,
              r: 0.2,
              pad: (f, q, cc, inf) => {
                if (f !== 'frente') return;
                const p = cc.p(q(0.5, 0.52));
                if (p) letreiro(cc.g, n, p[0], p[1], { fonte: 'Titan', tam: p[2] * 1.05, cor: '#fff', bordas: [[8, mc(cor, '#2a0a5c', 0.6)]] });
                void inf;
              },
            }),
          -0.5,
        );
      }
      amo(
        cn,
        [0, 2.4 + bate(T, 0.35), 2.8],
        PI,
        poseA({
          rosto: { olho: 'riso', boca: 'risada', abre: 0.4 + 0.6 * Math.abs(Math.sin(t * 15)) },
          bE: [-46, -60 + 10 * Math.sin((T / B) * PI), 16],
          bD: [46, -60 - 10 * Math.sin((T / B) * PI), 16],
          maoE: 'punhoA',
          maoD: 'punhoA',
          est: 1 + 0.05 * Math.sin((T / B) * TAU),
          lado: 0.06 * Math.sin((T / B) * PI),
        }),
        { sombra: 0, e: 1.15 },
      );
      jj(cn, [-3.4, 1.5 + bate(T + 0.2, 0.3), 2.8], PI, danca(0 + 4, T), 3, { sombra: 0 });
      jj(cn, [3.4, 1.1 + bate(T, 0.3), 2.8], PI, danca(1, T), 7, { sombra: 0 });
      for (let i = 0; i < 8; i++)
        jj(cn, [(i - 3.5) * 2.1, bate(T + (i % 2) * 0.2, 0.3), -1.6 - (i % 2) * 0.9], (3.5 - i) * -0.05 + (i % 3 ? 0 : 0), danca(i, T), i + 11, {
          chao: 0,
        });
      cn.desenhar(); // coroa roubada na cabeça dele
      const p = cn.p([-0.05, 2.4 + bate(T, 0.35) + 3.05, 2.8]);
      if (p) coroa(g, p[0], p[1], p[2] / 155, T, { giro: 0.08 * Math.sin((T / B) * PI) });
      confete(g, T, { n: 150, vel: 330, tam: 16 });
      letreiro(g, 'CLASSIFICADOS', 960, 196, {
        fonte: 'Titan',
        tam: 128,
        grad: [
          [0, '#eaffd0'],
          [1, '#5bd94c'],
        ],
        bordas: [
          [20, TINTA],
          [11, '#fff'],
          [5, '#1a7a3c'],
        ],
        fundo: { dx: 0, dy: 12, cor: TINTA, n: 3 },
        esc: E.outBack(clamp(t * 3)) * (1 + 0.02 * bate(T)),
      });
      clarao(g, map(t, 0, 0.15, 1, 0), '#05030c');
      if (t > 2.3) clarao(g, (t - 2.3) * 9, '#05030c');
      vinheta(g, 0.25);
      return;
    }
    // eliminados: embaixo, no escuro
    const u = t - 2.4,
      neon = hash(Math.floor(u * 13)) < 0.12 || (u < 0.3 && Math.floor(u * 30) % 2) ? 0.25 : 1,
      luzR = map(u, 4.4, 5.0, 0, 1);
    if (t < 7.0) {
      const z = K(u, [
          [0, 1],
          [4.6, 1.34, E.io],
        ]),
        dx = K(u, [
          [0, 0],
          [4.6, -30, E.io],
        ]);
      g.fillStyle = grad(g, 0, 0, 0, H, [
        [0, '#0c0a24'],
        [0.7, '#1a1640'],
        [1, '#0e0c28'],
      ]);
      g.fillRect(0, 0, W, H);
      g.save();
      g.translate(W / 2 + dx, H / 2 + 60);
      g.scale(z, z);
      g.translate(-W / 2, -H / 2 - 60);
      g.fillStyle = '#221c52';
      for (let i = -2; i < 14; i++) for (let j = 0; j < 7; j++) if ((i + j) % 2) g.fillRect(i * 160, j * 120, 160, 120);
      g.fillStyle = 'rgba(8,6,26,.55)';
      g.fillRect(-300, -100, 2600, 1000);
      g.fillStyle = '#141036';
      g.fillRect(-300, 830, 2600, 500);
      g.fillStyle = '#2a2360';
      g.fillRect(-300, 826, 2600, 9); // piso
      for (const x of [120, 1660]) {
        g.fillStyle = '#17133c';
        g.fillRect(x, -100, 130, 932);
        g.fillStyle = '#262058';
        g.fillRect(x, -100, 34, 932);
      } // festa vazando lá de cima
      for (let i = 0; i < 6; i++) {
        g.save();
        g.globalCompositeOperation = 'lighter';
        g.fillStyle = ['rgba(255,220,90,.10)', 'rgba(255,90,190,.10)', 'rgba(90,230,255,.10)'][i % 3];
        const a = 300 + i * 270;
        g.fill(
          poli([
            [a, -40],
            [a + 40, -40],
            [a + 150 + 40 * Math.sin(T * 3 + i), 420],
            [a - 60 + 40 * Math.sin(T * 3 + i), 420],
          ]),
        );
        g.restore();
      }
      letreiro(g, 'ELIMINADOS', 960, 268, { fonte: 'Titan', tam: 128, cor: mc('#4a1230', '#ff4a6a', neon), bordas: [[12, '#1a0618']], alfa: 1 });
      if (neon > 0.5) {
        g.save();
        g.globalCompositeOperation = 'lighter';
        g.fillStyle = gradR(g, 960, 250, 40, 760, [
          [0, 'rgba(255,40,90,.30)'],
          [1, 'rgba(255,0,60,0)'],
        ]);
        g.fillRect(0, -200, W, 1000);
        g.restore();
      }
      g.save();
      g.globalCompositeOperation = 'lighter';
      g.fillStyle = grad(g, 0, 60, 0, 900, [
        [0, 'rgba(170,190,255,.34)'],
        [1, 'rgba(120,140,255,.05)'],
      ]);
      g.fill(
        poli([
          [920, 60],
          [1000, 60],
          [1290, 880],
          [630, 880],
        ]),
      );
      g.fillStyle = 'rgba(150,170,255,.20)';
      g.beginPath();
      g.ellipse(960, 882, 330, 46, 0, 0, TAU);
      g.fill();
      g.restore();
      // ele abraçado nos joelhos, pingando lama
      const ch = map(u, 2.55, 3.4, 0, 1, E.io),
        poe = K(u, [
          [3.55, 0],
          [3.95, 1, E.outBack],
        ]),
        olha = map(u, 3.3, 3.7, 0, 1),
        fala = bocaFala(t, 3.05, 5.0),
        resp = Math.sin(u * 2.4) * 1.4;
      const cab = { pitch: lerp(0.34, 0.02, olha) - fala * 0.03, yaw: lerp(-0.35, 0.05, olha), roll: 0.03 };
      const chX = lerp(1610, 1150, ch),
        py = ch < 1 ? Math.abs(Math.sin(ch * 14)) * 22 : 0,
        dar = smooth((u - 3.4) / 0.3);
      jujuba(
        g,
        poseJ(ch < 1 && ch > 0 ? corridaJ(ch * 3.4, { passada: 22, altura: 14, incl: 0.1 }) : {}, {
          olho: poe > 0.9 ? 'feliz' : 'triste',
          bE: dar > 0 ? { tela: [lerp(-46, -62, dar), lerp(-84, -150 - 34 * poe, dar)], z: 46 } : [-6, 34, 46],
          bD: [24, 40, 16],
          incl: 0.06 + 0.1 * dar,
        }),
        visualJ(0),
        { x: chX, y: 884 - py, s: 1.75, yaw: -0.7, t: u, tom: (q) => mc(q, '#2a2a78', 0.18) },
      );
      if (poe < 0.98) {
        const hx = lerp(chX - 80 - 28 * dar, 968, poe),
          hy = lerp(716 - py - 150 * dar, 556, poe);
        chapeuSolto(g, { x: hx, y: hy - Math.sin(poe * PI) * 60, s: 1.62, roll: 0.08 * (1 - poe) });
      }
      danicraft(
        g,
        pose({
          raiz: [0, -23, -24],
          peito: { incl: 0.3 + resp * 0.006 - 0.06 * olha },
          pE: [-17, -17, 38],
          pD: [17, -17, 42],
          joE: [-0.22, -1, 0.3],
          joD: [0.22, -1, 0.3],
          peE: [-0.1, 0],
          peD: [0.1, 0],
          bE: { corpo: [-4, -51, 56] },
          bD: { corpo: [8, -45, 60] },
          maoE: 'bloco',
          maoD: 'bloco',
          cotE: [-1, 0.4, 0.1],
          cotD: [1, 0.4, 0.1],
          cab,
          chapeu: poe >= 0.98 ? 1 : 0,
          rosto: {
            ...ROSTO.triste,
            boca: fala > 0.12 ? 'grito' : 'triste',
            abre: fala * 0.34,
            palp: lerp(0.4, 0.16, olha),
            px: -0.2 + olha * 0.9,
            py: 0.4 - olha * 0.5,
          },
          cauda: { ang: 1.75, onda: 0.05, fase: u, comp: 1 },
        }),
        { x: 925, y: 886, s: 1.75, yaw: 0.85, t: u, relogio: luzR * 0.8, tom: (q) => mc(q, '#2a2a78', 0.22) },
      );
      for (let i = 0; i < 6; i++) {
        const v = (u * 0.8 + hash(i)) % 1,
          x = 860 + hash(i + 4) * 180,
          y0 = 560 + hash(i + 7) * 200;
        g.fillStyle = '#ff4fb0';
        g.beginPath();
        g.ellipse(x, lerp(y0, 880, v * v), 7, 11, 0, 0, TAU);
        g.fill();
      }
      g.fillStyle = 'rgba(255,79,176,.75)';
      g.beginPath();
      g.ellipse(945, 890, 150, 15, 0, 0, TAU);
      g.fill();
      g.restore();
      particulas(g, 960, 900, 700, 700, u * 0.3, { n: 18, cor: 'rgba(200,210,255,.5)', r: 4, vel: 0.35 });
      vinheta(g, 0.7, '#04021a');
      if (u < 2.4) {
        g.save();
        g.globalAlpha = clamp((2.4 - u) * 3);
        chances(g, 1, T, { y: 890 });
        g.restore();
      }
      clarao(g, map(u, 0, 0.35, 1, 0), '#05030c');
      return;
    }
    if (t < 7.75) {
      // o relógio acorda
      const v = t - 7.0,
        z = 1 + v * 0.14,
        br = E.outCubic(clamp(v * 2));
      g.fillStyle = gradR(g, 960, 540, 60, 1200, [
        [0, '#2a4aa8'],
        [1, '#0a0828'],
      ]);
      g.fillRect(0, 0, W, H);
      g.save();
      g.translate(W / 2, H / 2);
      g.scale(z, z);
      g.translate(-W / 2, -H / 2);
      relogioGrande(g, 960, 540, 1.12, T * 1.6, br);
      g.restore();
      for (let i = 0; i < 3; i++) {
        const a = hash(i + Math.floor(t * 20) * 3) * TAU;
        raio(g, 960 + Math.cos(a) * 150, 540 + Math.sin(a) * 150, 960 + Math.cos(a) * 640, 540 + Math.sin(a) * 460, {
          sem: i + Math.floor(t * 20) * 5,
          amp: 46,
          lw: 5 * br,
        });
      }
      onda(g, 960, 540, 200 + v * 1500, 30 * (1 - v), { cor: '#9ff6ff', alfa: 1 - v * 1.2 });
      particulas(g, 960, 1000, 1500, 1000, v, { n: 40, cor: '#9ff6ff', r: 9, vel: 1.1 });
      if (v < 0.07) clarao(g, 0.7 - v * 10, '#bff6ff');
      vinheta(g, 0.5, '#04021a');
      return;
    }
    // "Agora é a minha vez!"
    const v = t - 7.75,
      sobe = E.outCubic(clamp((v - 0.1) * 2.4)),
      br = pulso(v, 0.28, 0.62),
      fala = bocaFala(t, 7.56, 8.9),
      z = 1 + v * 0.07;
    fundoVel(g, t, { ang: -PI / 2, cores: ['#0a0c3c', '#122a8c', '#1c5cd8', '#46c8ff'], vel: 2600, n: 46 });
    g.fillStyle = gradR(g, 960, 1100, 100, 1300, [
      [0, 'rgba(90,230,255,.55)'],
      [1, 'rgba(10,0,60,.45)'],
    ]);
    g.fillRect(0, 0, W, H);
    g.save();
    g.translate(W / 2, H / 2);
    g.scale(z, z);
    g.translate(-W / 2, -H / 2);
    comLuz(
      g,
      'vil',
      (q) =>
        danicraft(
          q,
          pose({
            rosto: {
              ...ROSTO.brilho,
              boca: fala > 0.1 ? 'fala' : 'serio',
              abre: fala * 0.8,
              varre: map(v, 0.28, 0.6, 0, 1),
              sob: [-0.46, -0.34, -0.1],
            },
            cab: { pitch: lerp(0.42, -0.04, sobe), yaw: 0.14 },
            bE: [-20, 60, 20],
            bD: [lerp(20, -10, sobe), lerp(70, 2, sobe), lerp(20, 78, sobe)],
            maoD: 'punho',
            maoE: 'punho',
            cauda: { ang: PI + 0.5, onda: 0.4, fase: t * 14, comp: 1.7 },
            hatR: -0.03,
          }),
          { x: 930, y: 1630, s: 4.5, yaw: 0.16, pitch: -0.08, persp: 900, t, relogio: 1, brilhoCor: '#9ff4ff' },
        ),
      {
        tom: { cor: '#a8c8ff', alfa: 0.6 },
        rim: [
          { cor: '#9ff6ff', dx: 0, dy: -12, alfa: 0.9 },
          { cor: '#ffffff', dx: -8, dy: 6, alfa: 0.5 },
        ],
      },
    );
    g.restore();
    brilho(g, 830 + 300 * map(v, 0.28, 0.6, 0, 1), 470, 460, br, { rot: 0.2 });
    particulas(g, 960, 1080, 1900, 1100, t, { n: 44, cor: '#9ff6ff', r: 9, vel: 0.8 });
    linhasFoco(g, 960, 520, { r0: 660, n: 70, cor: '#dffbff', alfa: 0.5, sem: Math.floor(t * 14) });
    if (v < 0.06) clarao(g, 0.8 - v * 12, '#bff6ff');
    vinheta(g, 0.45, '#04021a');
    clarao(g, map(v, 1.12, 1.25, 0, 1));
  },
};
export const ATO2 = [cQueda, cLobby, cCorrida, cIlha, cRino, cLama, cPlacar];
export { rumo, Cena, giroW };
