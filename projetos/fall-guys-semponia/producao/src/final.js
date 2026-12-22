// FINAL — o salto para a coroa, o título e "Em Breve!" (97,8 a 114,5 s).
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
  map,
  pulso,
  fixo,
  tela,
} from './nucleo.js';
import {
  linhasFoco,
  riscos,
  onda,
  poeira,
  brilho,
  vinheta,
  glitch,
  clarao,
  tingir,
  estrelaImpacto,
  duasCores,
  confete,
  nuvem,
  raiosLeves,
  letreiro,
  letras,
  comLuz,
  particulas,
  bokeh,
} from './fx.js';
import { peca, cadeia, mao } from './boneco.js';
import { danicraft, pose, ROSTO, chapeuSolto } from './danicraft.js';
import { cachorro, poseC, ROSTO_C, cabecaCao, galope } from './cachorro.js';
import { amongo, poseA, rostoNoEscuro } from './amongo.js';
import { jujuba, poseJ, visualJ } from './jujuba.js';
import { rinoFrente } from './rino.js';
import './arenas.js';
import { bocaFala, sala } from './sala.js';
import { coroa, danca } from './ato2.js';
import { logo, faixa, selo, LETRAS } from './logo.js';

const B = 0.4,
  PI = Math.PI;

/** pegada de cachorro como caminho (centro 0,0; uns 200 de largura) */
function pegada(x, y, s, giro = 0) {
  const p = new Path2D(),
    c = Math.cos(giro) * s,
    e = Math.sin(giro) * s,
    m = { a: c, b: e, c: -e, d: c, e: x, f: y },
    q = new Path2D();
  q.addPath(
    suave([
      [-66, 62],
      [-58, 14],
      [-26, -18],
      [0, -26],
      [26, -18],
      [58, 14],
      [66, 62],
      [36, 84],
      [0, 72],
      [-36, 84],
    ]),
  );
  for (const [a, b, r, g2] of [
    [-92, -34, 27, -0.45],
    [-36, -86, 30, -0.12],
    [36, -86, 30, 0.12],
    [92, -34, 27, 0.45],
  ]) {
    const t = new Path2D();
    t.ellipse(a, b, r, r * 1.35, g2, 0, TAU);
    q.addPath(t);
  }
  p.addPath(q, m);
  return p;
}

/** a sala de casa vista dentro da luz da coroa */
function visaoCasa(g, x, y, r, t, k) {
  if (k <= 0) return;
  const [c, q] = tela('visaoCasa', 960, 540);
  q.save();
  q.scale(0.5, 0.5);
  sala(q, 2.6 + t, { x: -90, y: 70, z: 1.12 }, { luz: 1, modo: 'noite', tvK: 0.6, tvCor: '#ffd88a' });
  q.restore();
  q.globalCompositeOperation = 'soft-light';
  q.fillStyle = 'rgba(255,220,140,.55)';
  q.fillRect(0, 0, 960, 540);
  q.globalCompositeOperation = 'destination-in';
  q.fillStyle = gradR(q, 480, 270, 90, 268, [
    [0, 'rgba(0,0,0,1)'],
    [0.62, 'rgba(0,0,0,.92)'],
    [1, 'rgba(0,0,0,0)'],
  ]);
  q.fillRect(0, 0, 960, 540);
  q.globalCompositeOperation = 'source-over';
  g.save();
  g.globalAlpha *= k;
  g.drawImage(c, x - r * 1.78, y - r, r * 3.56, r * 2);
  g.restore();
}

// ------------------------------------------------------------------ 20. o salto
const cSalto = {
  nome: 'salto',
  dur: 3.2,
  sons: [
    [0, 'galope_cao', 0.8],
    [0.3, 'salto_heroi', 1],
    [0.36, 'tempo_para', 0.9],
    [1.45, 'coracao', 0.9],
    [2.05, 'coracao', 1],
    [2.6, 'agudo_sobe', 0.9],
    [2.95, 'corte_preto', 1],
  ],
  vozes: [[0.8, 'dani_volta']],
  bloom: 0.34,
  f(g, c, t, T) {
    if (t < 1.5) {
      // plano aberto: ele pula e o tempo para
      const k = clamp((t - 0.3) / 1.2),
        e = E.outQuart ? E.outQuart(k) : 1 - (1 - k) ** 4,
        z = lerp(1, 1.2, E.outCubic(clamp(t / 1.5))),
        px = t < 0.3 ? lerp(60, 560, t / 0.3) : lerp(560, 1010, e),
        py = t < 0.3 ? 884 : lerp(884, 500, e) - 30 * Math.sin(k * PI);
      g.fillStyle = grad(g, 0, 0, 0, H, [
        [0, '#2a0f7c'],
        [0.35, '#a4349c'],
        [0.65, '#ff7a4c'],
        [1, '#ffd98a'],
      ]);
      g.fillRect(0, 0, W, H);
      g.save();
      g.translate(960, 540);
      g.scale(z, z);
      g.translate(-960 - (px - 700) * 0.12, -540 + (884 - py) * 0.14);
      const cx = 1390,
        cy = 330;
      g.fillStyle = gradR(g, cx, cy, 60, 1500, [
        [0, 'rgba(255,255,236,1)'],
        [0.16, 'rgba(255,240,170,.95)'],
        [0.4, 'rgba(255,190,90,.5)'],
        [1, 'rgba(255,120,60,0)'],
      ]);
      g.fillRect(-300, -300, W + 600, H + 600);
      g.save();
      g.globalCompositeOperation = 'lighter';
      raiosLeves(g, cx, cy, t * 0.16, 'rgba(255,240,180,.16)', 15);
      raiosLeves(g, cx, cy, -t * 0.1, 'rgba(255,220,150,.10)', 9);
      g.restore();
      for (let i = 0; i < 7; i++)
        nuvem(g, -140 + i * 360 - t * (12 + (i % 3) * 14), 940 + (i % 3) * 70, 1.2 + (i % 2) * 0.3, i + 31, {
          cor: '#ff9a7c',
          som: '#c24a8c',
          topo: '#ffe0a0',
        });
      coroa(g, cx, cy, 0.98, T, { giro: Math.sin(t * 1.6) * 0.09 });
      brilho(g, cx, cy - 20, 520, 0.7 + 0.15 * Math.sin(t * 9), { cor2: '#ffe27a', rot: t * 0.3 });
      peca(
        g,
        arred(
          [
            [-500, 884],
            [600, 884],
            [520, 1400],
            [-500, 1400],
          ],
          40,
        ),
        { cor: '#6a3ad0', som: '#2c1470', luz: [12, -60], lw: 10 },
      );
      g.save();
      g.beginPath();
      g.rect(-500, 890, 1086, 58);
      g.clip();
      g.fillStyle = '#8a5cf0';
      for (let i = 0; i < 8; i++)
        g.fill(
          poli([
            [i * 170 - 500, 884],
            [i * 170 - 420, 884],
            [i * 170 - 456, 954],
            [i * 170 - 536, 954],
          ]),
        );
      g.restore();
      if (t < 0.3) {
        for (let i = 3; i >= 0; i--) {
          g.save();
          if (i) g.globalAlpha = 0.3;
          galope(g, t * 4.6 - i * 0.05, {
            x: px - i * 80,
            y: py,
            s: 1.75,
            rosto: ROSTO_C.bravo,
            smear: 0.14,
            ...(i ? { tom: (q) => mc(q, '#fff2b0', 0.8), tinta: '#ffd23c' } : {}),
          });
          g.restore();
        }
      } else {
        const fant = 1 - clamp((t - 0.3) * 2.4);
        poeira(g, 560, 890, clamp((t - 0.3) * 1.1 + 0.05), { r: 74, esp: 420, n: 11, cor: '#ffe6c8', som: '#d98a8c', tinta: '#4a1a4c', lw: 6 });
        onda(g, 560, 892, 620 * E.outQuad(clamp((t - 0.3) * 2)), 22 * (1 - clamp((t - 0.3) * 2)), { achat: 0.2, cor: '#fff6d8' });
        const P = poseC({
            rosto: { ...ROSTO_C.grito, abre: 0.35 + 0.6 * bocaFala(t, 0.85, 2.4) },
            dir: 1,
            raiz: [0, -94, 0],
            peito: { incl: 0.1, lado: 0.2, est: 1.06 },
            bE: [-54, 6, -16],
            bD: { corpo: [62, -218 - 6 * k, 10] },
            maoE: 'aberta',
            maoD: 'aberta',
            pE: [-40, -34, -14],
            pD: [14, -58, 12],
            peE: [-0.6, -0.7],
            peD: [0.5, -0.5],
            cab: { roll: -0.2, x: 4 },
            orelha: 0.5 + 0.1 * Math.sin(t * 9),
            rabo: 0.35,
            cauda: { ang: PI - 0.35, onda: 0.34, fase: t * 7, comp: 3.0 },
          }),
          roll = lerp(0.7, 0.5, k);
        for (let i = 3; i > 0 && fant > 0; i--) {
          g.save();
          g.globalAlpha = 0.25 * fant;
          cachorro(g, P, { x: px - i * 60, y: py + 160 + i * 46, s: 1.62, yaw: 0.5, roll, tom: (q) => mc(q, '#fff2b0', 0.8), tinta: '#ffd23c' });
          g.restore();
        }
        comLuz(g, 'vil', (q) => cachorro(q, P, { x: px, y: py + 160, s: 1.62, yaw: 0.5, roll, relogio: 1 }), {
          tom: { cor: '#ddd0f8', alfa: 0.6 },
          rim: [{ cor: '#fff0a8', dx: -10, dy: 8, alfa: 1 }],
        });
      }
      g.restore();
      particulas(g, 960, 1080, 1900, 1100, t * 0.5, { n: 46, cor: '#fff4c0', r: 9, vel: 0.5 });
      if (t < 0.5) riscos(g, t, { ang: 0, n: 40, vel: 9000, alfa: 0.75 * (1 - clamp((t - 0.3) * 6)), larg: [2, 10] });
      clarao(g, 0.7 - t * 9);
      vinheta(g, 0.4, '#2a0030');
      return;
    }
    const u = t - 1.5;
    g.fillStyle = gradR(g, 1330, 470, 60, 1500, [
      [0, '#fffdf0'],
      [0.18, '#fff0b0'],
      [0.45, '#ffb84c'],
      [0.8, '#e0508c'],
      [1, '#6a1f9c'],
    ]);
    g.fillRect(0, 0, W, H);
    g.save();
    g.globalCompositeOperation = 'lighter';
    raiosLeves(g, 1330, 470, t * 0.16, 'rgba(255,246,200,.17)', 15);
    g.restore();
    if (u < 1.1) {
      // a pata chegando e a casa dentro da luz
      const k = u / 1.1,
        z = lerp(1, 1.09, k),
        av = lerp(0, 1, E.outQuad(k)),
        boca = bocaFala(t, 0.85, 2.4);
      g.save();
      g.translate(960, 540);
      g.scale(z, z);
      g.translate(-960, -540);
      visaoCasa(g, 1010, 372, lerp(400, 480, k), t, smooth(u * 3.6));
      for (let i = 0; i < 18; i++) {
        const v = (u * 0.3 + hash(i)) % 1;
        g.globalAlpha = Math.sin(v * PI) * 0.9;
        g.fillStyle = '#fffbe0';
        const a = hash(i + 9) * TAU,
          d = 480 + hash(i + 4) * 160;
        g.beginPath();
        g.arc(1010 + Math.cos(a) * d * 1.5, 372 + Math.sin(a) * d * 0.82 - v * 60, 4 + hash(i + 2) * 7, 0, TAU);
        g.fill();
      }
      g.globalAlpha = 1;
      coroa(g, 1560, 500, 2.5, T, { giro: 0.1 + Math.sin(t * 1.5) * 0.04 });
      brilho(g, 1500, 420, 560, 0.55 + 0.2 * Math.sin(t * 8), { cor2: '#ffe27a', rot: t * 0.4 });
      comLuz(
        g,
        'vil',
        (q) => {
          cabecaCao(
            q,
            { bravo: 0.35, boca: 'aberta', abre: 0.25 + 0.75 * boca, pup: 1.08, px: 0.5, py: -0.1 },
            { x: 300 + av * 40, y: 720 - av * 20, s: 4.7, roll: -0.1, lw: 2, orelha: 0.35 + 0.07 * Math.sin(t * 8), gx: 0.6 },
          );
          peca(
            q,
            cadeia([
              [330, 1390, 120],
              [720, 1090, 104],
              [lerp(890, 1050, av), lerp(900, 836, av), 80],
            ]),
            { cor: '#ffffff', som: '#b9b6de', luz: [30, -26], lw: 9 },
          );
          mao(q, 'aberta', lerp(930, 1092, av), lerp(872, 808, av), -0.42, 12, 1, { cor: '#ffffff', som: '#b9b6de', luz: [26, -26], lw: 9 });
        },
        { tom: { cor: '#f2dcf0', alfa: 0.6 }, rim: [{ cor: '#fff6c8', dx: -13, dy: 9, alfa: 1 }] },
      );
      const l = clamp((u - 0.35) * 2.2);
      if (l > 0) {
        g.fillStyle = 'rgba(190,240,255,.95)';
        const yy = 780 + l * l * 190,
          xx = 300 - l * 60;
        peca(
          g,
          suave([
            [xx, yy - 30, 1],
            [xx + 17, yy + 6],
            [xx, yy + 22],
            [xx - 17, yy + 6],
          ]),
          { cor: '#d8f6ff', som: '#7ac4f4', luz: [-4, -4], lw: 5 },
        );
      }
      g.restore();
      particulas(g, 960, 1080, 1900, 1100, t * 0.5, { n: 40, cor: '#fffbe0', r: 9, vel: 0.5 });
      clarao(g, 0.55 - u * 7);
      vinheta(g, 0.35, '#5a0a3c');
      return;
    }
    if (u < 1.45) {
      // centímetros
      const v = u - 1.1,
        k = v / 0.35,
        tr = tremor(t, 5 + 12 * k),
        d = lerp(150, 26, E.outQuad(k));
      g.save();
      g.translate(960 + tr[0], 540 + tr[1]);
      g.scale(1 + k * 0.08, 1 + k * 0.08);
      g.translate(-960, -540);
      coroa(g, 1600, 590, 5.2, T, { giro: 0.06 });
      const x = 1085 - d;
      peca(
        g,
        cadeia([
          [-240, 900, 260],
          [x - 420, 690, 205],
        ]),
        { cor: '#ffffff', som: '#c9b0d8', luz: [40, -46], lw: 12 },
      );
      mao(g, 'aberta', x - 250, 610, -0.16, 27, 1, { cor: '#ffffff', som: '#c9b0d8', luz: [40, -46], lw: 12 });
      const m = 1085 - d / 2 + 60;
      brilho(g, m, 520, 380 + 900 * k * k, 0.8 + 0.3 * Math.sin(t * 60), { rot: v * 3, cor2: '#ffe27a' });
      g.restore();
      linhasFoco(g, m, 520, { r0: 420, n: 80, cor: '#ffffff', alfa: 0.75, sem: Math.floor(t * 26) });
      clarao(g, map(v, 0.16, 0.35, 0, 0.85, E.inQuad));
      return;
    }
    g.fillStyle = '#000';
    g.fillRect(0, 0, W, H);
  },
};

// ------------------------------------------------------------------ 21. título
const BATE = [0.2, 0.4, 0.6, 0.8, 1.0, 1.1, 1.2, 1.3];
/** turma do pôster. k(i) = 0..1 entrada de cada um */
function turma(g, t, T, k, frente) {
  const pl = Math.abs(Math.sin((T / B) * PI)),
    e = (i) => {
      const q = clamp(k(i));
      return q <= 0 ? null : E.outBack(q);
    },
    bal = Math.sin((T / B) * PI);
  let q = frente ? null : e(3);
  if (q) {
    const x = 150,
      y = 1000 + (1 - q) * 700;
    rinoFrente(g, { x, y, s: 3.15, olho: 'hack', t, roda: t * 0.8, roll: bal * 0.03, cab: bal * 0.07, sacode: 0.35 });
  }
  q = frente ? null : e(2);
  if (q) {
    const x = 1748,
      y = 985 + (1 - q) * 900;
    amongo(
      g,
      poseA({
        rosto: { olho: 'mau', boca: 'risada', abre: 0.45 + 0.4 * Math.abs(Math.sin(t * 7)) },
        incl: 0.06,
        lado: 0.05 * bal,
        bE: [-58, -46 - 10 * pl, 46],
        bD: [52, -20, 30],
        maoE: 'garra',
        maoD: 'punhoA',
      }),
      { x, y, s: 3.0, yaw: -0.35, t },
    );
  }
  q = frente ? e(0) : null;
  if (q)
    danicraft(
      g,
      pose({
        rosto: { ...ROSTO.decidido, boca: 'sorriso' },
        peito: { incl: -0.04, giro: -0.12, lado: 0.03 * bal },
        bE: [-48, 22, 26],
        bD: { corpo: [-6, -176, 84] },
        cotD: [1, 0.6, 0.2],
        maoE: 'punho',
        maoD: 'punho',
        pE: [-36, -17, 14],
        pD: [38, -17, -8],
        cab: { yaw: 0.12, roll: -0.05 + 0.03 * bal },
        cauda: { ang: PI - 0.2, onda: 0.34, fase: t * 8, comp: 1.9 },
        vento: 0.25,
        hatY: 2 + 3 * pl,
      }),
      { x: 330 - (1 - q) * 900, y: 1056, s: 2.06, yaw: 0.25, t, relogio: 0.8 + 0.2 * Math.sin(t * 6), brilhoCor: '#9ff6ff' },
    );
  q = frente ? e(1) : null;
  if (q)
    cachorro(
      g,
      poseC({
        rosto: ROSTO_C.bravo,
        dir: -1,
        peito: { incl: 0.02, lado: -0.05 + 0.03 * bal },
        bE: [-46, 10, 30],
        bD: { corpo: [40, -150, 60] },
        cotD: [1, 0.6, 0],
        maoE: 'punho',
        maoD: 'punho',
        pE: [-36, -16, 8],
        pD: [34, -16, -6],
        cab: { roll: 0.05 },
        orelha: 0.12 * bal,
        rabo: 0.1 + 0.32 * Math.sin(t * 22),
        cauda: { ang: 0.15, onda: 0.34, fase: t * 8 + 2, comp: 2.0 },
      }),
      { x: 1600 + (1 - q) * 900, y: 1056, s: 2.2, yaw: -0.35, relogio: 0.9 },
    );
}
function plateia(g, t, T, k, { y = 1150, s = 1.24, xs = [70, 262, 610, 800, 985, 1165, 1330, 1655, 1850] } = {}) {
  xs.forEach((x, i) => {
    const q = E.outBack(clamp(k(i)));
    if (q <= 0) return;
    const f = (T / B + (i % 2)) % 2,
      pulo = f < 1 ? Math.sin(f * PI) : 0;
    jujuba(
      g,
      poseJ({
        ...danca(i, T),
        raiz: [0, -pulo * 34, 0],
        bE: [-34, -52 - 14 * pulo, 10],
        bD: [34, -52 - 14 * pulo, 10],
        pE: [-18, -8 - pulo * 30, 4],
        pD: [18, -8 - pulo * 30, 4],
        olho: i % 3 === 0 ? 'feliz' : 'normal',
      }),
      visualJ(i + 1),
      { x, y: y + (1 - q) * 420 - pulo * 12, s: s * (1 + 0.06 * (i % 3)), yaw: (960 - x) / 1900 },
    );
  });
}

function fundoTitulo(g, t, T, k) {
  g.fillStyle = gradR(g, 960, 420, 60, 1300, [
    [0, '#c06bff'],
    [0.35, '#7c3cf0'],
    [0.7, '#4a1fc0'],
    [1, '#26107c'],
  ]);
  g.fillRect(0, 0, W, H);
  g.save();
  g.globalCompositeOperation = 'lighter';
  raiosLeves(g, 960, 400, T * 0.14, 'rgba(255,170,255,.15)', 16);
  g.restore();
  g.fillStyle = gradR(g, 960, 400, 40, 760, [
    [0, 'rgba(255,236,170,.75)'],
    [0.4, 'rgba(255,170,230,.28)'],
    [1, 'rgba(160,80,255,0)'],
  ]);
  g.fillRect(0, 0, W, H);
  const p = fixo('bolinhasTit', 1920, 520, (q) => {
    for (let j = 0; j < 14; j++)
      for (let i = 0; i < 52; i++) {
        q.fillStyle = 'rgba(24,8,96,.55)';
        q.beginPath();
        q.arc(i * 38 + (j % 2) * 19, 516 - j * 36, 17 * (1 - j / 14), 0, TAU);
        q.fill();
      }
  });
  g.drawImage(p, 0, H - 520);
  bokeh(g, t, { n: 16, alfa: 0.12, cores: ['#ffb0f0', '#9ff0ff', '#ffe27a'] });
  void k;
}
const cTitulo = {
  nome: 'titulo',
  dur: 7.5,
  sons: [
    ...BATE.map((b, i) => [b, i < 4 ? 'letra_bate' : 'letra_quica', 1, (i % 4) * 0.4 - 0.6]),
    [1.35, 'subida_curta', 0.8],
    [1.6, 'titulo_explode', 1],
    [1.7, 'pop', 0.6, -0.5],
    [1.9, 'pop', 0.6, 0.5],
    [2.1, 'pop', 0.5, 0.7],
    [2.3, 'pop', 0.5, -0.7],
    [2.5, 'faixa_abre', 0.8],
    [4.0, 'carimbo', 1],
    [4.9, 'brilho_logo', 0.7],
    [6.95, 'pata_fecha', 0.9],
  ],
  vozes: [[1.62, 'narrador_titulo']],
  bloom: 0.24,
  f(g, c, t, T) {
    const rev = 1.6,
      u = t - rev,
      ult = BATE.filter((b) => t >= b).pop(),
      desde = ult == null ? 9 : t - ult,
      tr = tremor(t, (t < rev ? 20 : 34) * Math.exp(-(t < rev ? desde : u) * 9)),
      pul = 1 + 0.012 * Math.max(0, Math.cos((T / B) * TAU)) * (u > 0.4 ? 1 : 0),
      LX = 960,
      LY = t < rev ? 512 : 368;
    if (t < rev) {
      // escuro: as letras caem uma a uma
      g.fillStyle = '#05020f';
      g.fillRect(0, 0, W, H);
      if (ult == null) {
        brilho(g, LX - 200, LY, 200, pulso(t, 0.04, 0.2) * 0.6);
        return;
      }
      const f = Math.exp(-desde * 6);
      g.fillStyle = gradR(g, LX, LY, 60, 1100, [
        [0, rgb('#7c3cf0', 0.35 + 0.5 * f)],
        [0.5, rgb('#3a1a9c', 0.3 + 0.2 * f)],
        [1, rgb('#05020f', 0)],
      ]);
      g.fillRect(0, 0, W, H);
      g.save();
      g.globalAlpha = 0.5 * f;
      raiosLeves(g, LX, LY, Math.floor(t * 10) * 0.3, 'rgba(190,150,255,.4)', 14);
      g.restore();
      const n = BATE.indexOf(ult),
        l = LETRAS[n],
        ex = LX + (l[1] - 210) * 2.4,
        ey = LY + (l[2] - 192) * 2.4;
      g.save();
      g.translate(tr[0], tr[1]);
      estrelaImpacto(g, ex, ey, 520, 0.24 + desde * 1.9, {
        cores: l[3] ? ['#fff', '#ffc0e4', '#ff3f9a'] : ['#fff', '#c8fbff', '#1cb4e8'],
        n: 15,
        sem: n,
        lw: 8,
      });
      logo(g, LX, LY, 2.4, {
        anim: (i) => {
          const b = BATE[i],
            a = t - b;
          if (a < -0.09) return null;
          if (a < 0) {
            const k = 1 + a / 0.09;
            return { esc: lerp(3.4, 1, k * k), alfa: k, ang: (1 - k) * (i % 2 ? 0.5 : -0.5) };
          }
          const m = Math.exp(-a * 9) * Math.cos(a * 42);
          return { esc: 1 - 0.2 * m, escX: 1 + 0.2 * m, dy: 12 * m, ang: 0.05 * m * (i % 2 ? 1 : -1) };
        },
      });
      g.restore();
      onda(g, ex, ey, desde * 2600, 34 * Math.exp(-desde * 6), { cor: l[3] ? '#ffb0dc' : '#b0f6ff' });
      if (desde < 0.034) duasCores(g, [255, 255, 255], l[3] ? [150, 0, 90] : [0, 60, 140]);
      clarao(g, map(t, 1.44, 1.6, 0, 1, E.inQuad));
      return;
    }
    // pôster
    fundoTitulo(g, t, T, u);
    const zg = 1 + 0.02 * smooth(u / 5.5);
    g.save();
    g.translate(960 + tr[0], 540 + tr[1]);
    g.scale(zg, zg);
    g.translate(-960, -540);
    estrelaImpacto(g, LX, LY, 1150, u * 2.1, { cores: ['#fff', '#ffe95a', '#ff5ab0'], n: 21, sem: 4, lw: 9 });
    confete(g, t, { n: 70, vel: 210, tam: 14 });
    const ent = (i) => (u - 0.1 - i * 0.2) * 3.4;
    turma(g, t, T, ent, false);
    logo(g, LX, LY, 1.86 * (1 + 0.5 * Math.exp(-u * 9)) * pul, {
      palitos: u * 1.6,
      tracos: (u - 0.35) * 2,
      t,
      giro: 0.012 * Math.sin(t * 1.7),
      lampejo: map(t, 4.8, 5.5, 0.001, 1.01),
    });
    coroa(g, LX - 296, LY - 272 + Math.sin(t * 2.3) * 3, 0.5 * E.outBack(clamp((u - 0.7) * 4)), T, { giro: -0.36 + 0.03 * Math.sin(t * 3) });
    if (u > 1.0) brilho(g, LX - 296, LY - 290, 140, 0.5 + 0.5 * Math.sin(t * 5), { cor2: '#ffe27a', rot: t });
    faixa(g, 'A SEMPONIA DA TEMPORADA', LX - 16, 726, { k: (u - 0.88) * 1.25, tam: 58, t, curva: 26 });
    turma(g, t, T, ent, true);
    plateia(g, t, T, (i) => (u - 0.35 - ((i * 5) % 9) * 0.09) * 3.4);
    const kf = clamp((t - 3.86) / 0.14);
    if (kf >= 1) estrelaImpacto(g, LX, 850, 400, 0.06 + (t - 4.0) * 2.2, { cores: ['#fff', '#ffe95a', '#ff8a1c'], n: 17, sem: 7, lw: 7 });
    selo(g, 'O FILME', LX, 850, kf, { tam: 66, t });
    g.restore();
    if (t > 4 && t < 4.05) tingir(g, '#fff4c0', 0.6, 'screen');
    clarao(g, 1 - u * 4.5);
    vinheta(g, 0.3, '#12003c');
    const fe = clamp((t - 6.98) / 0.5);
    if (fe > 0) {
      const p = pegada(960, 600, 0.4 + 15 * E.inCubic(fe), 0.14 * (1 - fe));
      g.lineWidth = 16;
      g.lineJoin = 'round';
      g.strokeStyle = TINTA;
      g.stroke(p);
      g.fillStyle = '#ffd23c';
      g.fill(p);
      if (fe > 0.93) {
        g.globalAlpha = map(fe, 0.93, 1, 0, 1);
        g.fillRect(0, 0, W, H);
        g.globalAlpha = 1;
      }
    }
  },
};

// ------------------------------------------------------------------ 22. "Em Breve!"
const cBreve = {
  nome: 'embreve',
  dur: 6.0,
  sons: [
    [0.02, 'subida_curta', 0.5],
    ...[0, 1, 2, 3, 4, 5, 6].map((i) => [0.08 + i * 0.06, 'bolha', 0.55, i * 0.2 - 0.6]),
    [0.5, 'titulo_explode', 0.8],
    [0.95, 'latido_feliz', 0.9],
    [1.7, 'latido_feliz', 0.6],
    [3.86, 'energia_cai', 1],
    [4.05, 'glitch', 0.7],
    [5.12, 'tv_desliga', 0.6],
    [5.15, 'nota_final', 0.8],
  ],
  vozes: [
    [0.42, 'narrador_breve'],
    [4.1, 'amongo_final'],
  ],
  bloom: 0.24,
  f(g, c, t, T) {
    const apaga = t > 3.9,
      esc = apaga ? (t < 4.1 ? (Math.floor(t * 30) % 2 ? 0.35 : 1) : 1) : 0,
      S = 'Em Breve!',
      bal = Math.sin((T / B) * PI);
    const ab = E.outExpo(clamp(t * 1.9));
    g.fillStyle = '#ffd23c';
    g.fillRect(0, 0, W, H);
    g.save();
    g.beginPath();
    g.arc(960, 560, 1250 * ab, 0, TAU);
    g.clip();
    g.fillStyle = grad(g, 0, 0, 0, H, [
      [0, '#ff4fa8'],
      [0.5, '#ff7a6c'],
      [1, '#ffc24c'],
    ]);
    g.fillRect(0, 0, W, H);
    raiosLeves(g, 960, 400, T * 0.13, 'rgba(255,255,255,.14)', 16);
    const p = fixo('bolinhasBreve', 1920, 620, (q) => {
      for (let j = 0; j < 16; j++)
        for (let i = 0; i < 52; i++) {
          q.fillStyle = 'rgba(255,60,130,.42)';
          q.beginPath();
          q.arc(i * 38 + (j % 2) * 19, 616 - j * 38, 18 * (1 - j / 16), 0, TAU);
          q.fill();
        }
    });
    g.drawImage(p, 0, H - 620);
    g.restore();
    confete(g, t, { n: 80, vel: 230, tam: 15, sem: 3 });
    const tr = tremor(t, 22 * Math.exp(-Math.max(0, t - 0.5) * 8) * (t > 0.5 ? 1 : 0));
    // a turminha pulando no ritmo
    [
      [210, 1.7],
      [452, 1.42],
      [700, 1.2],
      [1220, 1.22],
      [1468, 1.45],
      [1712, 1.68],
    ].forEach(([x, s], i) => {
      const e = E.outBack(clamp((t - 0.75 - Math.abs(i - 2.5) * 0.12) * 3));
      if (e <= 0) return;
      const f = (T / B + (i % 2)) % 2,
        pulo = f < 1 ? Math.sin(f * PI) : 0;
      jujuba(
        g,
        poseJ({
          ...danca(i, T),
          raiz: [0, -pulo * 44, 0],
          bE: [-34, -54 - 16 * pulo, 10],
          bD: [34, -54 - 16 * pulo, 10],
          pE: [-18, -8 - pulo * 40, 4],
          pD: [18, -8 - pulo * 40, 4],
          olho: i % 2 ? 'feliz' : 'normal',
        }),
        visualJ([3, 1, 5, 2, 6, 4][i]),
        { x, y: 1040 + (1 - e) * 520, s, yaw: (960 - x) / 1500 },
      );
    });
    const ec = E.outBack(clamp((t - 0.62) * 2.8));
    if (ec > 0) {
      const pc = Math.abs(bal) * 16,
        y = 1052 + (1 - ec) * 640 - pc,
        s = 1.86;
      cachorro(
        g,
        poseC({
          rosto: { ...ROSTO_C.feliz, abre: 0.8 + 0.2 * Math.abs(bal) },
          dir: 1,
          raiz: [0, -82 + pc * 0.2, 0],
          peito: { lado: bal * 0.07 },
          bE: [-52, -30 - 14 * bal, 20],
          bD: [50, -34 + 14 * bal, 20],
          maoE: 'aberta',
          maoD: 'aberta',
          pE: [-20, -16, 4],
          pD: [20, -16, 4],
          cab: { roll: bal * 0.09 },
          orelha: -bal * 0.3,
          rabo: 0.1 + 0.6 * Math.sin(t * 30),
          raboEsc: 1.3,
          cauda: { ang: PI - 0.2, onda: 0.36, fase: t * 9, comp: 1.8 },
        }),
        { x: 960, y, s, yaw: 0.35, relogio: 0.7 },
      );
      chapeuSolto(g, { x: 960 + (6 + bal * 14) * s, y: y - 283 * s - Math.abs(bal) * 5, s: s * 0.92, roll: bal * 0.09 - 0.05 });
    }
    if (esc > 0) {
      g.fillStyle = `rgba(4,2,14,${esc})`;
      g.fillRect(0, 0, W, H);
    } // faltou luz de novo...
    if (apaga && t > 4.12 && t < 5.14) {
      const v = t - 4.12,
        a = smooth(v * 5) * (1 - smooth((v - 0.86) * 8)),
        ri = Math.abs(Math.sin(v * 17));
      g.fillStyle = gradR(g, 960, 752, 20, 620, [
        [0, `rgba(30,170,255,${0.4 * a})`],
        [1, 'rgba(0,40,120,0)'],
      ]);
      g.fillRect(0, 0, W, H);
      rostoNoEscuro(g, 960 + tremor(t, 5)[0], 752 - ri * 12, 4.1, { olho: 'mau', boca: 'risada', abre: 0.25 + 0.75 * ri }, a, {
        cor: '#25d0ff',
        branco: '#e6fbff',
        t,
      });
    }
    // o letreiro fica por cima de tudo, sempre
    const y0 = 330,
      some = 1 - smooth((t - 5.62) * 3.4),
      neon = apaga ? 1 : 0;
    g.save();
    g.translate(tr[0], tr[1]);
    g.globalAlpha = some;
    if (t > 0.5) estrelaImpacto(g, 1490, y0 - 20, 420, 0.25 + (t - 0.5) * 1.6, { cores: ['#fff', '#fff3a0', '#ffb02a'], n: 15, sem: 9, lw: 8 });
    const op = {
      fonte: 'Titan',
      tam: 292,
      esp: 4,
      grad: neon
        ? [
            [0, '#fffbe0'],
            [1, '#ffd23c'],
          ]
        : [
            [0, '#ffffff'],
            [0.55, '#fff3c0'],
            [1, '#ffd23c'],
          ],
      bordas: [
        [26, '#2a0a5c'],
        [13, neon ? '#ff3f9a' : '#ff2f8c'],
      ],
      fundo: { dx: 0, dy: 20, cor: '#2a0a5c', n: 5 },
    };
    letras(g, S, 960, y0, op, (i, n) => {
      const b = i === n - 1 ? 0.5 : 0.08 + i * 0.05,
        a = t - b + 0.12;
      if (a <= 0) return null;
      const k = clamp(a / 0.12),
        m = Math.exp(-Math.max(0, a - 0.12) * 7) * Math.cos(Math.max(0, a - 0.12) * 32),
        d = apaga ? 0 : Math.max(0, Math.sin((T / B) * PI - i * 0.55)) * 13;
      return {
        esc: lerp(2.4, 1, k * k) * (1 + 0.16 * m * (k >= 1 ? 1 : 0)),
        alfa: k,
        dy: -d - 16 * m * (k >= 1 ? 1 : 0),
        ang: (i === n - 1 ? 0.09 : 0) + 0.02 * Math.sin(t * 4 + i),
      };
    });
    g.restore();
    // recado pequeno
    const ap = smooth((t - 1.3) * 4) * some;
    if (ap > 0) {
      g.save();
      g.globalAlpha = ap;
      g.fillStyle = 'rgba(30,6,70,.78)';
      g.fill(
        arred(
          [
            [762, 1029],
            [1158, 1029],
            [1158, 1071],
            [762, 1071],
          ],
          21,
        ),
      );
      letreiro(g, 'Projeto de fã não oficial', 960, 1051, { fonte: 'Fredoka', tam: 29, cor: '#ffffff' });
      g.restore();
    }
    if (apaga && t < 4.5) glitch(g, c, 0.5 * (1 - (t - 3.9) / 0.6), Math.floor(t * 22));
    clarao(g, 0.25 - t * 2);
    g.fillStyle = `rgba(0,0,0,${smooth((t - 5.72) * 4.4)})`;
    g.fillRect(0, 0, W, H);
  },
};

export const FINAL = [cSalto, cTitulo, cBreve];
