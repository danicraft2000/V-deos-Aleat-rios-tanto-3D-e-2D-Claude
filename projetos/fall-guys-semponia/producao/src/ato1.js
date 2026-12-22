// ATO 1 — São Paulo, a sala, o plantão, o apagão, o AMONGO e o portal (0 a 36 s).
import {
  W,
  H,
  TAU,
  TINTA,
  clamp,
  lerp,
  smooth,
  hash,
  ruido2,
  tremor,
  mc,
  rgb,
  grad,
  gradR,
  suave,
  poli,
  circ,
  arred,
  plano,
  E,
  K,
  map,
  pulso,
  tela,
} from './nucleo.js';
import {
  linhasFoco,
  onda,
  faiscas,
  brilho,
  raio,
  particulas,
  portal,
  vinheta,
  zoomBorrado,
  glitch,
  clarao,
  tingir,
  comLuz,
  letreiro,
  raiosSol,
  aberracao,
} from './fx.js';
import { linha, curva, peca } from './boneco.js';
import { saoPaulo, helicoptero, passaros, fachada } from './sp.js';
import { sala, plantao, vidroTV, bocaFala, balde, pipoca, relogioParede, vaso, flor, janela, vidroNoite, PAREDE, SOFA } from './sala.js';
import { danicraft, pose, ROSTO, chapeuSolto } from './danicraft.js';
import { amongo, poseA, rostoNoEscuro } from './amongo.js';

/** legenda de lugar, estilo cinema */
export function lugar(g, t, titulo, sub) {
  if (t < 0) return;
  const a = smooth(t * 3) * smooth((2.9 - t) * 3);
  if (a <= 0) return;
  g.save();
  g.globalAlpha = a;
  g.fillStyle = grad(g, 0, 700, 0, 990, [
    [0, 'rgba(10,0,30,0)'],
    [1, 'rgba(10,0,30,.72)'],
  ]);
  g.fillRect(0, 700, W, 300);
  g.restore();
  const w = E.outExpo(clamp(t * 1.8));
  g.save();
  g.globalAlpha = a;
  g.fillStyle = '#ffd23c';
  g.fillRect(128, 848, 10, 104 * w);
  g.restore();
  const n = titulo.length;
  g.save();
  g.font = '78px Anton';
  g.letterSpacing = '9px';
  g.textAlign = 'left';
  g.textBaseline = 'middle';
  let x = 166;
  for (let i = 0; i < n; i++) {
    const q = E.outExpo(clamp((t - 0.1 - i * 0.022) * 3.2));
    g.globalAlpha = a * q;
    g.fillStyle = '#fff';
    g.fillText(titulo[i], x, 884 + (1 - q) * 46);
    x += g.measureText(titulo[i]).width;
  }
  g.globalAlpha = a * smooth((t - 0.5) * 3);
  g.font = '34px Fredoka';
  g.letterSpacing = '4px';
  g.fillStyle = '#ffd9a0';
  g.fillText(sub, 168, 942);
  g.restore();
}

// ------------------------------------------------------------------ 1. São Paulo
const cSP = {
  nome: 'sp',
  dur: 5.4,
  sons: [
    [0, 'cidade', 0.8],
    [0.3, 'subida_ar', 0.35],
    [1.2, 'heli', 0.35, -0.6],
    [4.75, 'whoosh_longo', 0.8],
  ],
  vozes: [[1.35, 'narrador_inicio']],
  f(g, c, t) {
    const y = K(t, [
        [0, -330],
        [3.6, 26, E.ioCubic],
        [4.7, 34, E.lin],
        [5.4, 560, E.inExpo],
      ]),
      z = K(t, [
        [0, 1.02],
        [4.7, 1.13, E.io],
        [5.4, 3.3, E.inExpo],
      ]),
      x = K(t, [
        [0, -130],
        [4.7, 60, E.io],
        [5.4, -260, E.inExpo],
      ]);
    saoPaulo(g, t + 4, { x, y, z });
    plano(g, { x, y, z }, 0.5, () => {
      helicoptero(g, lerp(-160, 1500, t / 5.4), 210 + Math.sin(t * 1.5) * 14, 1.15, t);
      passaros(g, lerp(1700, 700, t / 5.4), 420 - t * 16, 1, t);
    });
    lugar(g, t - 1.35, 'SÃO PAULO, BRASIL', 'Numa noite qualquer...');
    zoomBorrado(g, c, W / 2 - 120, H / 2 + 220, map(t, 4.7, 5.4, 0, 0.5, E.inQuad), 7);
    clarao(g, 1 - smooth(t * 1.4), '#000');
    clarao(g, map(t, 5.22, 5.4, 0, 0.35), '#ffd9a0');
  },
};
// ------------------------------------------------------------------ 2. fachada
const cCasa = {
  nome: 'fachada',
  dur: 2.8,
  sons: [
    [0, 'pouso_ar', 0.5],
    [0.2, 'grilos', 0.5],
    [2.3, 'whoosh_longo', 0.7],
  ],
  f(g, c, t) {
    const e = K(t, [
        [0, 0],
        [0.5, 0.18, E.outExpo],
        [2.2, 0.4, E.lin],
        [2.8, 1, E.inExpo],
      ]),
      z = lerp(0.9, 4.2, e ** 1.6),
      k = clamp(e * 1.5);
    fachada(g, t, { x: lerp(60, -265, k), y: lerp(-40, 142, k), z });
    lugar(g, t - 0.3, 'CASA DO DANICRAFT2000', 'Rua dos Desenhos, nº 2000');
    zoomBorrado(g, c, W / 2, H / 2, map(t, 0, 0.3, 0.3, 0) + map(t, 2.25, 2.8, 0, 0.5, E.inQuad), 7);
    clarao(g, map(t, 0, 0.18, 0.35, 0), '#ffd9a0');
    clarao(g, map(t, 2.55, 2.8, 0, 0.8), '#bfeaff');
  },
};
// ------------------------------------------------------------------ 3. sala
const SENTADO = {
  raiz: [0, -186, 0],
  pE: [-14, -186, 74],
  pD: [16, -186, 74],
  peE: [-0.2, 1.15],
  peD: [0.2, 1.15],
  peito: { incl: -0.1 },
  joE: [-0.2, -1, 0.2],
  joD: [0.2, -1, 0.2],
  cauda: { ang: 1.72, onda: 0.05, fase: 0, comp: 0.9 },
};
/** DANI no sofá comendo pipoca */
function noSofa(g, t, extra = {}, op = {}) {
  const f = (t * 0.9) % 1,
    leva = smooth(f / 0.3) * smooth((0.75 - f) / 0.2),
    mast = f > 0.55 ? Math.abs(Math.sin(t * 22)) : 0;
  const P = pose(
    SENTADO,
    {
      bE: [lerp(16, 26, leva), lerp(62, 10, leva), lerp(48, 58, leva)],
      bD: [-14, 62, 44],
      maoE: 'punho',
      maoD: 'bloco',
      cab: { pitch: -0.02 + leva * 0.06, roll: Math.sin(t * 2.2) * 0.03 },
      rosto: leva > 0.5 ? { boca: 'oh', abre: 0.7 } : mast ? { boca: 'fala', abre: 0.25 + mast * 0.3, olho: 'feliz' } : { boca: 'sorriso' },
    },
    extra,
  );
  danicraft(g, P, { x: 372, y: 908, s: 1.2, yaw: 0.86, t, reflexo: 0.5, reflexoCor: '#8fdcff', ...op });
  if (!op.semBalde) balde(g, 470, 700, 0.95, 0.08);
}
const cSala = {
  nome: 'sala',
  dur: 3.2,
  sons: [
    [0, 'pouso_ar', 0.4],
    [0.1, 'tv_ao_longe', 0.55],
    [0.5, 'croc', 0.7, -0.3],
    [1.1, 'croc', 0.5, -0.3],
    [1.95, 'magia_curta', 0.85],
    [2.75, 'vinheta_plantao', 0.9],
  ],
  f(g, c, t) {
    if (t < 1.8) {
      const z = K(t, [
        [0, 1.0],
        [1.8, 1.34, E.io],
      ]);
      sala(
        g,
        t + 2,
        { x: lerp(20, -300, smooth(t / 1.7)), y: lerp(0, 90, smooth(t / 1.7)), z },
        {
          tvImg: desenhoTV(t),
          tvCor: '#ffd88a',
          meio: (q) => {
            noSofa(q, t + 0.12, {}, { relogio: pulso(t, 1.3, 2.2) * 0.7, reflexoCor: '#ffe6a0' });
            for (let i = 0; i < 3; i++) {
              const u = (t * 0.9 + 0.86 + i * 0.05) % 1;
              if (u < 0.3) pipoca(q, lerp(470, 420, u / 0.3) + i * 14, 660 - Math.sin((u / 0.3) * Math.PI) * 90 - i * 10, 1, i);
            }
          },
        },
      );
      clarao(g, map(t, 0, 0.25, 0.8, 0), '#bfeaff');
    } else {
      // close no relógio poderoso
      const u = t - 1.8,
        z = lerp(1, 1.12, E.outCubic(clamp(u / 1.4))),
        v = smooth((u - 0.85) / 0.25);
      g.save();
      g.translate(W / 2, H / 2);
      g.scale(z, z);
      g.translate(-W / 2, -H / 2);
      g.fillStyle = gradR(g, 960, 520, 60, 1200, [
        [0, mc('#5a3f9c', '#b03050', v)],
        [1, mc('#1d1346', '#3a0a26', v)],
      ]);
      g.fillRect(-50, -50, W + 100, H + 100);
      g.save();
      g.globalAlpha = 0.5;
      g.fillStyle = SOFA;
      g.fill(
        poli([
          [-60, 780],
          [W + 60, 700],
          [W + 60, H + 60],
          [-60, H + 60],
        ]),
      );
      g.restore();
      const br = E.outCubic(clamp(u * 1.6)) * (0.75 + 0.25 * Math.sin(u * 9));
      relogioGrande(g, 960, 520, 1, u, br);
      g.restore();
      if (u > 0.85) {
        tingir(g, '#ff2038', 0.24 * v * (0.6 + 0.4 * Math.sin(u * 26)), 'screen');
      }
      brilho(g, 1075, 395, 330, pulso(u, 0.1, 0.62), { rot: u * 0.5 });
      vinheta(g, 0.6);
      clarao(g, map(u, 0, 0.09, 0.6, 0));
    }
  },
};
/** desenho animado que ele estava vendo antes do plantão: uma jujuba pulando */
function desenhoTV(t) {
  const [c, g] = tela('tvdes', 640, 360);
  raiosSol(g, 320, 190, 12, t * 0.4, '#ffb84a', '#ffd26a', 500);
  const y = 250 - Math.abs(Math.sin(t * 5)) * 90;
  g.fillStyle = '#e07a2a';
  g.fillRect(0, 285, 640, 90);
  peca(
    g,
    suave([
      [270, y + 50],
      [280, y - 50],
      [320, y - 90],
      [360, y - 50],
      [370, y + 50],
      [320, y + 70],
    ]),
    { cor: '#ff6fb5', som: '#b0388a', luz: [-8, -8], lw: 5 },
  );
  g.fillStyle = '#fff';
  g.beginPath();
  g.ellipse(322, y - 26, 30, 34, 0, 0, TAU);
  g.fill();
  g.fillStyle = TINTA;
  for (const k of [-10, 14]) {
    g.beginPath();
    g.ellipse(322 + k, y - 28, 5, 12, 0, 0, TAU);
    g.fill();
  }
  return c;
}
/** relógio poderoso em close, no pulso */
export function relogioGrande(g, x, y, s, t, br = 0.5, { braco = true } = {}) {
  g.save();
  g.translate(x, y);
  g.scale(s, s);
  g.rotate(-0.16);
  const L = [-26, -20];
  if (braco) {
    peca(
      g,
      suave([
        [-1300, -170],
        [-330, -150],
        [-215, -165, 1],
        [-225, 0],
        [-205, 175, 1],
        [-330, 160],
        [-1300, 190],
      ]),
      { cor: '#8C01FE', som: '#4a0a9c', luz: L, lw: 8 },
    );
    for (const [a, b] of [
      [-420, -110],
      [-560, -96],
    ])
      curva(
        g,
        [
          [a, b],
          [a + 40, b + 60],
          [a + 10, b + 150],
        ],
        7,
        '#4a0a9c',
      );
    peca(
      g,
      suave([
        [-215, -128],
        [200, -138],
        [420, -170],
        [700, -190],
        [1300, -210],
        [1300, 260],
        [700, 230],
        [420, 170],
        [200, 140],
        [-215, 130],
      ]),
      { cor: '#FFCE97', som: '#d98f72', luz: L, lw: 8 },
    );
    peca(
      g,
      arred(
        [
          [-226, -168],
          [-150, -172],
          [-146, 176],
          [-222, 178],
        ],
        26,
      ),
      { cor: '#a63bff', som: '#5c10b0', luz: L, lw: 8 },
    );
  }
  peca(
    g,
    arred(
      [
        [-120, -178],
        [120, -184],
        [126, 186],
        [-116, 182],
      ],
      20,
    ),
    { cor: '#2a2740', som: '#14122a', luz: [-30, -8], lw: 8 },
  );
  if (br > 0) {
    g.save();
    g.globalCompositeOperation = 'lighter';
    g.fillStyle = gradR(g, 0, 0, 90, 640, [
      [0, `rgba(80,200,255,${0.5 * br})`],
      [0.35, `rgba(40,130,255,${0.2 * br})`],
      [1, 'rgba(0,80,255,0)'],
    ]);
    g.fillRect(-700, -700, 1400, 1400);
    g.restore();
  }
  for (const k of [-1, 1])
    peca(
      g,
      arred(
        [
          [150, k * 60 - 20],
          [196, k * 60 - 20],
          [196, k * 60 + 20],
          [150, k * 60 + 20],
        ],
        10,
      ),
      { cor: '#ffb52a', som: '#b0701a', luz: [-8, -8], lw: 7 },
    );
  peca(g, circ(0, 0, 172), { cor: '#ffd23c', som: '#c98a1c', luz: [-14, -16], lw: 8 });
  peca(g, circ(0, 0, 134), { cor: '#7a4a12', lw: 5 });
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * TAU;
    g.fillStyle = '#fff3b0';
    g.beginPath();
    g.arc(Math.cos(a) * 153, Math.sin(a) * 153, 7, 0, TAU);
    g.fill();
  }
  g.fillStyle = gradR(g, -20, -30, 10, 150, [
    [0, mc('#39c4f0', '#eaffff', br)],
    [1, mc('#0f5fb0', '#2fb4ff', br)],
  ]);
  g.beginPath();
  g.arc(0, 0, 126, 0, TAU);
  g.fill();
  // anel de energia girando
  g.lineWidth = 7;
  g.strokeStyle = `rgba(255,255,255,${0.25 + 0.65 * br})`;
  for (let i = 0; i < 3; i++) {
    g.beginPath();
    g.arc(0, 0, 110, t * 2.4 + i * 2.09, t * 2.4 + i * 2.09 + 1.1);
    g.stroke();
  }
  const pt = (k, c) => {
    g.fillStyle = c;
    g.beginPath();
    g.moveTo(-48 * k, 34 * k);
    g.bezierCurveTo(-52 * k, -2 * k, -22 * k, -20 * k, 0, -20 * k);
    g.bezierCurveTo(22 * k, -20 * k, 52 * k, -2 * k, 48 * k, 34 * k);
    g.bezierCurveTo(44 * k, 62 * k, 20 * k, 50 * k, 0, 48 * k);
    g.bezierCurveTo(-20 * k, 50 * k, -44 * k, 62 * k, -48 * k, 34 * k);
    g.fill();
    for (const [a, b, r, q] of [
      [-58, -22, 17, 0.5],
      [-24, -56, 19, 0.15],
      [24, -56, 19, -0.15],
      [58, -22, 17, -0.5],
    ]) {
      g.beginPath();
      g.ellipse(a * k, b * k, r * k, r * 1.32 * k, -q, 0, TAU);
      g.fill();
    }
  };
  pt(1.12, rgb('#0a2f7c', 0.5));
  pt(1, mc('#0b4aa8', '#ffffff', br * 0.9));
  g.fillStyle = 'rgba(255,255,255,.55)';
  g.beginPath();
  g.ellipse(-58, -72, 34, 15, -0.8, 0, TAU);
  g.fill();
  g.restore();
}
// ------------------------------------------------------------------ 4. plantão
const cTV = {
  nome: 'plantao',
  dur: 5.6,
  sons: [
    [0.02, 'impacto_leve', 0.6],
    [2.9, 'dados', 0.4, 0.5],
    [3.6, 'glitch', 0.45],
    [4.5, 'glitch', 0.6],
    [5.02, 'glitch_forte', 0.95],
    [5.05, 'risada_glitch', 0.7],
  ],
  vozes: [[0.5, 'jornal']],
  f(g, c, t, T) {
    const z = K(t, [
        [0, 1.5],
        [0.32, 1, E.outExpo],
        [4.6, 1.04, E.lin],
        [5.6, 1.07, E.io],
      ]),
      hack = map(t, 2.6, 4.8, 0, 1),
      tr = tremor(t, map(t, 4.4, 5.4, 0, 16));
    g.save();
    g.translate(W / 2 + tr[0], H / 2 + tr[1]);
    g.scale(z, z);
    g.translate(-W / 2, -H / 2);
    plantao(g, t, { fala: bocaFala(t, 0.55, 5.0), hack });
    g.restore();
    vidroTV(g, T);
    const q = Math.floor(t * 24),
      sorte = hash(q * 7);
    if (t > 3.55 && sorte < 0.16 + 0.35 * map(t, 3.6, 5.2, 0, 1)) glitch(g, c, 0.2 + 0.55 * map(t, 3.6, 5.2, 0, 1), q);
    // o sorriso do AMONGO invade a transmissão
    const some = [
      [4.02, 4.08],
      [4.62, 4.72],
      [5.04, 5.6],
    ].some(([a, b]) => t >= a && t < b);
    if (some) {
      const f = Math.floor(t * 20);
      g.fillStyle = f % 3 ? '#0a0410' : '#1a0008';
      g.fillRect(0, 0, W, H);
      const u = t - 5.04,
        e = 7.2 + (u > 0 ? u * 2.2 : 0),
        dx = (hash(f) - 0.5) * 60;
      for (const [cor, d] of [
        ['#ff2a4a', -16],
        ['#17e6ff', 16],
      ])
        rostoNoEscuro(g, 900 + dx + d, 560, e, { olho: 'mau', boca: 'serrada' }, 0.55, { cor, branco: cor, lado: 1 });
      rostoNoEscuro(g, 900 + dx, 560, e, { olho: 'mau', boca: 'serrada' }, 1, { cor: '#ff8903', branco: '#fff2d8', lado: 1 });
      vidroTV(g, T, 1.4);
      glitch(g, c, 0.5 + 0.3 * hash(f + 9), f + 3);
    }
  },
};
// ------------------------------------------------------------------ 5. reação
const cReacao = {
  nome: 'reacao',
  dur: 1.6,
  sons: [
    [0, 'risco_disco', 0.7],
    [0.14, 'impacto', 0.75],
    [0.16, 'suspense_corda', 0.7],
  ],
  vozes: [[0.3, 'dani_oque']],
  f(g, c, t, T) {
    const k = E.outExpo(clamp((t - 0.12) * 4)),
      z = lerp(1.5, 2.5, E.outCubic(clamp(t / 1.6))); // dolly zoom: o fundo cresce, o rosto fica
    sala(g, T, { x: -390, y: 60, z: z * 0.9, r: -0.03 }, { tvK: 0.5, tvCor: '#7fb6ff', meio: () => {}, semTV: false });
    g.save();
    g.globalCompositeOperation = 'multiply';
    g.fillStyle = rgb('#4a4fb8', 0.75);
    g.fillRect(0, 0, W, H);
    g.restore();
    if (t > 0.12)
      linhasFoco(g, 960, 520, {
        r0: 620,
        r1: 1300,
        n: 80,
        cor: '#ffffff',
        alfa: 0.75 * (1 - map(t, 0.9, 1.6, 0, 0.6)),
        sem: Math.floor(t * 14),
        larg: 1.1,
      });
    const tr = tremor(t, 14 * Math.exp(-t * 3)),
      fala = t > 0.32 && t < 1.05 ? 0.45 + 0.5 * Math.abs(Math.sin(t * 13)) : 0.3,
      r = t < 0.12 ? { boca: 'fala', abre: 0.5, olho: 'feliz' } : { ...ROSTO.susto, abre: fala * 0.9, pup: lerp(1, 0.42, k), queixo: 15 * k };
    const s = lerp(4.5, 5.0, k),
      y = lerp(690, 668, k),
      P = pose({
        rosto: r,
        chapeu: 1,
        hatY: K(t, [
          [0.12, 0],
          [0.3, 26, E.outCubic],
          [0.55, 0, E.inQuad],
          [0.66, 5, E.outQuad],
          [0.76, 0, E.inQuad],
        ]),
        bE: [-26, 58, 40],
        bD: [26, 58, 40],
        maoE: 'aberta',
        maoD: 'aberta',
        peito: { incl: -0.12 * k },
        cab: { yaw: 0.16, roll: 0.03 },
      });
    danicraft(g, P, { x: 960 + tr[0], y: y + 232 * s - 160 + tr[1], s, yaw: 0.1, t, persp: 900, reflexo: 0.85, reflexoCor: '#7fd4ff' });
    for (let i = 0; i < 14; i++) {
      const v = E.outCubic(clamp((t - 0.1) * 1.3)),
        a = i % 2 ? -0.1 - 0.62 * hash(i) : -Math.PI + 0.1 + 0.62 * hash(i),
        d = v * (640 + hash(i + 3) * 700);
      if (t > 0.1) pipoca(g, 960 + Math.cos(a) * d * 1.1, 930 + Math.sin(a) * d * 0.95 + t * t * 260, 4 + hash(i + 7) * 5, i + t * 3);
    }
    tingir(g, '#5aa6ff', 0.12, 'screen');
    vinheta(g, 0.55);
    if (t < 0.1) glitch(g, c, 0.4 * (1 - t * 10), 3);
  },
};
// ------------------------------------------------------------------ 6. apagão
const olhosNoEscuro = (g, x, y, s, { pisca = 0, px = 0, k = 1 } = {}) => {
  // os óculos dele no breu
  g.save();
  g.translate(x, y);
  g.scale(s, s);
  g.globalAlpha *= k;
  for (const q of [-1, 1]) {
    g.fillStyle = pisca > 0.5 ? '#11143a' : '#ffffff';
    const p = arred(
      [
        [q > 0 ? 3 : -44, -14],
        [q > 0 ? 44 : -3, -14],
        [q > 0 ? 44 : -3, 17],
        [q > 0 ? 3 : -44, 17],
      ],
      2,
    );
    g.fill(p);
    g.lineWidth = 2.6;
    g.strokeStyle = '#3f4aa8';
    g.stroke(p);
    if (pisca > 0.5)
      linha(
        g,
        [
          [q * 23 - 11, 4],
          [q * 23 + 11, 4],
        ],
        2.8,
        '#fff',
      );
    else {
      g.fillStyle = '#0C02FA';
      g.beginPath();
      g.ellipse(q * 9 + 4 + px * 14, 5, 5.6, 8, 0, 0, TAU);
      g.fill();
      g.fillStyle = '#fff';
      g.beginPath();
      g.arc(q * 9 + 2.6 + px * 14, 2, 1.7, 0, TAU);
      g.fill();
    }
  }
  g.restore();
};
const cApagao = {
  nome: 'apagao',
  dur: 3.4,
  sons: [
    [0, 'tv_desliga', 0.9],
    [0.05, 'energia_cai', 0.9],
    [0.75, 'escuro', 0.6],
    [1.0, 'pisca', 0.6],
    [1.35, 'pisca', 0.6],
    [2.75, 'grave_sobe', 0.8],
  ],
  vozes: [[1.25, 'dani_luz']],
  f(g, c, t, T) {
    if (t < 0.55) {
      // a imagem da TV murcha até virar um ponto
      g.fillStyle = '#04040c';
      g.fillRect(0, 0, W, H);
      const a = E.outExpo(clamp(t * 7)),
        b = map(t, 0.16, 0.34, 1, 0, E.inQuad),
        h = lerp(H, 7, a),
        w = Math.max(10, W * b);
      g.save();
      g.globalCompositeOperation = 'lighter';
      g.fillStyle = gradR(g, W / 2, H / 2, 0, 700, [
        [0, `rgba(120,170,255,${0.5 * (1 - map(t, 0.3, 0.55, 0, 1))})`],
        [1, 'rgba(40,60,200,0)'],
      ]);
      g.fillRect(0, 0, W, H);
      g.fillStyle = '#eaf6ff';
      if (t < 0.44) {
        g.beginPath();
        g.ellipse(W / 2, H / 2, w / 2, h / 2, 0, 0, TAU);
        g.fill();
        if (a < 0.9) g.fillRect(0, H / 2 - h / 2, W, h);
      }
      g.restore();
      brilho(g, W / 2, H / 2, 420, pulso(t, 0.28, 0.55), { cor2: '#7fb0ff' });
      return;
    }
    const u = t - 0.55,
      z = lerp(1.18, 1.3, u / 2.85),
      luar = smooth(u * 1.5);
    sala(
      g,
      T,
      { x: -120, y: 60, z },
      {
        luz: 0,
        tvK: 0,
        tvImg: null,
        meio: (q) => {
          noSofa(
            q,
            0.72,
            {
              bE: [10, 62, 46],
              bD: [-12, 60, 44],
              maoE: 'punho',
              cab: {
                yaw: K(u, [
                  [0.9, 0],
                  [1.15, -0.5, E.io],
                  [1.6, -0.5],
                  [1.85, 0.3, E.io],
                ]),
              },
              rosto: { boca: 'torto' },
            },
            { tom: (cor) => mc(cor, '#15174a', 0.55) },
          );
        },
      },
    );
    g.save();
    g.globalCompositeOperation = 'multiply';
    g.fillStyle = mc('#02020a', '#a9b2ff', luar * 0.86);
    g.fillRect(0, 0, W, H);
    g.restore();
    plano(g, { x: -120, y: 60, z }, 1, () => {
      // luar entrando pela janela
      g.save();
      g.globalCompositeOperation = 'lighter';
      g.globalAlpha = luar;
      for (let i = 0; i < 7; i++) {
        const q = i * 13;
        g.fillStyle = grad(g, 1060, 300, 760, 1000, [
          [0, 'rgba(110,140,255,.075)'],
          [1, 'rgba(80,100,255,.012)'],
        ]);
        g.fill(
          poli([
            [840 + q, 150 + q * 0.5],
            [1270 - q, 150 + q * 0.5],
            [1040 - q * 1.6, 1010],
            [330 + q * 1.6, 1010],
          ]),
        );
      }
      g.restore();
      const pis = (u > 0.42 && u < 0.52) || (u > 0.78 && u < 0.88) || (u > 2.0 && u < 2.08) ? 1 : 0,
        px = K(u, [
          [0.9, 0.2],
          [1.15, -1, E.io],
          [1.6, -1],
          [1.85, 0.9, E.io],
        ]);
      olhosNoEscuro(g, 402, 516, 1.18, { pisca: pis, px, k: smooth((u - 0.2) * 6) });
      // olhos do AMONGO abrindo lá atrás
      const ab = E.outBack(clamp((u - 2.2) * 3.4));
      if (u > 2.2) {
        g.save();
        g.translate(1290, 560);
        g.scale(1, ab);
        g.globalCompositeOperation = 'lighter';
        g.fillStyle = gradR(g, 0, 0, 10, 260, [
          [0, 'rgba(255,120,20,.5)'],
          [1, 'rgba(255,60,0,0)'],
        ]);
        g.fillRect(-280, -280, 560, 560);
        g.restore();
        g.save();
        g.translate(1290, 560);
        g.scale(1, Math.max(0.03, ab));
        rostoNoEscuro(g, 0, 0, 1.7, { olho: 'mau', boca: u > 2.5 ? 'serrada' : 'nada' }, 1, { cor: '#ff9a1c', branco: '#fff0c8', lado: -1 });
        g.restore();
      }
    });
    vinheta(g, 0.8, '#000008');
    clarao(g, map(u, 0, 0.25, 1, 0), '#04040c');
  },
};
// ------------------------------------------------------------------ 7. o vilão
const laranjaRim = [
  { cor: '#bfe8ff', dx: 9, dy: 5, alfa: 0.95 },
  { cor: '#7fb0ff', dx: -7, dy: 3, alfa: 0.5 },
];
const cVilao = {
  nome: 'vilao',
  dur: 5.2,
  sons: [
    [0, 'grave_batida', 0.9],
    [0.55, 'trovao', 1],
    [1.12, 'impacto_forte', 0.95],
    [1.14, 'guitarra_vilao', 0.8],
    [2.4, 'trovao_longe', 0.5],
    [4.3, 'trovao', 0.8],
  ],
  vozes: [
    [2.25, 'amongo_meu'],
    [4.75, 'amongo_risada'],
  ],
  f(g, c, t, T) {
    if (t < 0.55) {
      // sorriso crescendo no breu
      g.fillStyle = '#030208';
      g.fillRect(0, 0, W, H);
      const s = K(t, [
        [0, 2.6],
        [0.55, 8.6, E.inCubic],
      ]);
      g.save();
      g.globalCompositeOperation = 'lighter';
      g.fillStyle = gradR(g, 960, 540, 20, 900, [
        [0, 'rgba(255,120,20,.34)'],
        [1, 'rgba(255,40,0,0)'],
      ]);
      g.fillRect(0, 0, W, H);
      g.restore();
      const tr = tremor(t, 10 * t);
      rostoNoEscuro(g, 960 + tr[0] - s * 1, 540 + tr[1], s, { olho: 'mau', boca: 'serrada' }, 1, { cor: '#ff9a1c', branco: '#fff4dc', lado: 1 });
      return;
    }
    if (t < 1.12) {
      // relâmpago: silhueta e revelação
      const u = t - 0.55,
        f = u < 0.07 ? 1 : u < 0.14 ? 0.1 : u < 0.24 ? 0.95 : map(u, 0.24, 0.57, 0.9, 0.25),
        sil = u < 0.12,
        tr = tremor(t, 26 * Math.exp(-u * 6));
      const cam = { x: 180, y: 30, z: 1.24, dx: tr[0], dy: tr[1], r: 0.02 };
      sala(g, T, cam, {
        luz: 0,
        modo: f > 0.2 ? 'raio' : 'noite',
        tvK: 0,
        semTV: true,
        meio: (q) =>
          noSofa(
            q,
            0.72,
            { rosto: ROSTO.susto, cab: { yaw: 0.2 }, bE: [4, 40, 56], bD: [-6, 38, 58] },
            { x: 372, tom: (cor) => mc(cor, '#1a2470', sil ? 0.9 : 0.35), semBalde: true },
          ),
        frente: () => {},
      });
      tingir(g, mc('#0a0c34', '#ffffff', f), 1, 'multiply');
      raio(g, 1080, -20, 1000, 520, { sem: Math.floor(t * 24), amp: 90, lw: 9 * f, ramos: 3, alfa: f });
      comLuz(
        g,
        'vil',
        (q) =>
          plano(q, cam, 1, () =>
            amongo(q, poseA({ rosto: { olho: 'mau', boca: 'serrada' } }), { x: 1330, y: 912, s: 2.35, yaw: -0.42, pitch: -0.06, t }),
          ),
        { tom: { cor: sil ? '#05040f' : mc('#3a3f8c', '#ffffff', f * 0.8), alfa: 1 }, rim: laranjaRim },
      );
      if (sil)
        plano(g, cam, 1, () => {
          const w = 2.35;
          rostoNoEscuro(g, 1302, 912 - 190 * w, w, { olho: 'mau', boca: 'serrada' }, 1, { cor: '#ff9a1c', branco: '#fff0c8', lado: -1 });
        });
      clarao(g, u < 0.05 ? 0.85 : 0, '#eaf6ff');
      vinheta(g, 0.5);
      return;
    }
    if (t < 2.2) {
      cartela(g, c, t - 1.12);
      return;
    }
    // fala dele em contra-plongée
    const u = t - 2.2,
      fala = bocaFala(t, 2.28, 4.75),
      ri = t > 4.75,
      f = pulso((u * 1.3) % 1.7, 0, 0.16) * 0.9 + (u > 2.08 && u < 2.3 ? 0.8 : 0),
      cam = { x: 250 + u * 14, y: -70, z: 1.62 + u * 0.05, r: -0.05 + u * 0.012 };
    sala(g, T, cam, { luz: 0, modo: f > 0.3 ? 'raio' : 'noite', tvK: 0, semTV: true, semVaso: false, meio: () => {}, frente: () => {} });
    tingir(g, mc('#5a62c0', '#cfe4ff', f), 1, 'multiply');
    g.save();
    g.globalCompositeOperation = 'lighter';
    g.fillStyle = gradR(g, 1180, 1000, 60, 1000, [
      [0, 'rgba(255,110,20,.42)'],
      [1, 'rgba(255,60,0,0)'],
    ]);
    g.fillRect(0, 0, W, H);
    g.restore();
    const g1 = K(u, [
        [0, 0],
        [0.25, 1, E.outBack],
        [1.2, 1],
        [1.4, 0.35, E.io],
      ]),
      apo = E.outBack(clamp((u - 1.4) * 4)),
      bra =
        u < 1.4
          ? { bD: [lerp(20, 54, g1), lerp(70, -8, g1), lerp(20, 60, g1)], maoD: 'punhoA' }
          : { bD: { tela: [lerp(120, -96, apo), lerp(-120, -104, apo)], z: 130 }, cotD: [0.6, 1, 0.4], maoD: 'apontar' },
      bal = Math.sin(u * 5.5) * 0.03;
    comLuz(
      g,
      'vil',
      (q) =>
        amongo(
          q,
          poseA({
            rosto: {
              olho: ri ? 'riso' : 'mau',
              boca: fala > 0.08 || ri ? 'risada' : 'serrada',
              abre: ri ? 0.55 + 0.45 * Math.abs(Math.sin(t * 17)) : fala,
            },
            lado: bal,
            est: 1 + fala * 0.02 + (ri ? Math.sin(t * 34) * 0.02 : 0),
            bE: [-26, 60, 34],
            maoE: 'punhoA',
            ...bra,
          }),
          { x: 1010, y: 1330 + (ri ? Math.abs(Math.sin(t * 17)) * -16 : 0), s: 4.0, yaw: lerp(-0.3, -0.12, smooth(u)), pitch: -0.2, persp: 760, t },
        ),
      {
        tom: { cor: mc('#9a86d8', '#ffffff', 0.35 + f * 0.65), alfa: 1 },
        rim: [
          { cor: '#bfe8ff', dx: 13, dy: 7, alfa: 0.9 },
          { cor: '#ff6a1c', dx: -9, dy: -12, alfa: 0.75 },
        ],
      },
    );
    if (ri) linhasFoco(g, 960, 560, { r0: 640, n: 70, cor: '#ff8903', alfa: 0.6, sem: Math.floor(t * 12) });
    vinheta(g, 0.7, '#04000c');
    particulas(g, 960, 1080, 1900, 800, t, { n: 26, cor: '#ffb04a', r: 5, vel: 0.35 });
  },
};
/** cartela de apresentação do vilão (quadro congelado) */
function cartela(g, c, u) {
  const e = E.outExpo(clamp(u * 3.4)),
    s = E.outExpo(clamp((u - 0.06) * 3)),
    sai = map(u, 0.94, 1.08, 0, 1, E.inQuad);
  raiosSol(g, 1240, 620, 16, u * 0.25, '#ff8903', '#ffa42e');
  g.save();
  g.globalAlpha = 0.24;
  g.fillStyle = '#7a1c00';
  for (let i = 0; i < 40; i++)
    for (let j = 0; j < 24; j++) {
      const x = i * 50 + (j % 2) * 25,
        y = j * 46,
        r = clamp((y - 380) / 700) * 21;
      if (r > 1) {
        g.beginPath();
        g.arc(x, y, r, 0, TAU);
        g.fill();
      }
    }
  g.restore();
  g.fillStyle = '#150b1c';
  g.fill(
    poli([
      [-40, 640 + 60 * (1 - e)],
      [W + 40, 500],
      [W + 40, 850],
      [-40, 960],
    ]),
  );
  g.fillStyle = '#ff2a4a';
  g.fill(
    poli([
      [-40, 960],
      [W + 40, 850],
      [W + 40, 878],
      [-40, 990],
    ]),
  );
  g.save();
  g.translate(lerp(900, 0, e) + sai * 1600, 0);
  comLuz(
    g,
    'vil',
    (q) =>
      amongo(q, poseA({ rosto: { olho: 'mau', boca: 'serrada' }, bD: [40, 6, 70], bE: [-30, 62, 40] }), {
        x: 1370 + u * 22,
        y: 1210,
        s: 3.5,
        yaw: -0.3,
        t: u,
      }),
    { rim: [{ cor: '#fff3c0', dx: 10, dy: 8, alfa: 1 }] },
  );
  g.restore();
  g.save();
  g.translate(-sai * 1500 + u * 14, 0);
  letreiro(g, 'AMONGO', lerp(-700, 560, s), 700, {
    fonte: 'Titan',
    tam: 232,
    ang: -0.075,
    grad: [
      [0, '#fff2b0'],
      [0.55, '#ffd23c'],
      [1, '#ff8903'],
    ],
    bordas: [
      [22, '#150b1c'],
      [9, '#ffffff'],
    ],
    fundo: { dx: 0, dy: 18, cor: '#150b1c', n: 5 },
  });
  const s2 = E.outBack(clamp((u - 0.24) * 4));
  letreiro(g, 'O CHEATER', 640, 862, { fonte: 'Anton', tam: 92, ang: -0.075, cor: '#fff', esp: 16, esc: s2, bordas: [[12, '#ff2a4a']] });
  g.restore();
  if (u < 0.1) clarao(g, 1 - u * 10, '#fff');
  if ((u > 0.42 && u < 0.5) || (u > 0.72 && u < 0.77)) glitch(g, c, 0.5, Math.floor(u * 30));
  if (u > 0.96) glitch(g, c, 0.8, Math.floor(u * 40));
}
// ------------------------------------------------------------------ 8. o portal abre
const cPortal = {
  nome: 'portal_abre',
  dur: 2.0,
  sons: [
    [0, 'carrega', 0.9],
    [0.72, 'portal_abre', 1],
    [0.76, 'impacto_forte', 0.9],
    [0.9, 'portal_loop', 0.8],
  ],
  f(g, c, t, T) {
    const ab = E.outBack(clamp((t - 0.72) * 1.9)),
      k = clamp((t - 0.72) * 3),
      carr = clamp(t / 0.7),
      tr = tremor(t, t > 0.72 ? 30 * Math.exp(-(t - 0.72) * 4) + 6 : carr * 8),
      cam = {
        x: K(t, [
          [0, 330],
          [0.7, 380, E.lin],
          [1.1, 120, E.outExpo],
          [2, 60, E.lin],
        ]),
        y: 20,
        z: K(t, [
          [0, 1.5],
          [0.7, 1.62, E.lin],
          [1.1, 1.08, E.outExpo],
          [2, 1.02, E.lin],
        ]),
        dx: tr[0],
        dy: tr[1],
        r: Math.sin(t * 3) * 0.012 * k,
      };
    sala(g, T, cam, {
      luz: 0.72 * k,
      modo: 'portal',
      vidro: vidroNoite('portal', k),
      tvK: k * 1.5,
      tvCor: '#7f9bff',
      semTV: true,
      meio: (q) => {
        if (t > 0.72)
          noSofa(
            q,
            0.72,
            {
              rosto: { ...ROSTO.susto, abre: 0.8 },
              cab: { yaw: 0.2, roll: -0.1 },
              bE: [2, 20, 60],
              bD: [0, 18, 62],
              maoE: 'aberta',
              maoD: 'aberta',
              peito: { incl: -0.3 },
              cauda: { ang: -0.2, onda: 0.4, fase: t * 14, comp: 1.4 },
              hatR: -0.16,
              hatY: 8,
            },
            { semBalde: true },
          );
      },
      frente: () => {},
    });
    tingir(g, mc(mc('#4a50b0', '#7a68d0', carr), '#d3dbff', k), 1, 'multiply');
    plano(g, cam, 1, () => {
      portal(g, 1590, 520, 430 * ab, T, { achat: 0.94 });
    });
    const m = E.outBack(clamp((t - 0.1) * 3.2)),
      soco = map(t, 0.66, 0.76, 0, 1, E.inExpo);
    comLuz(
      g,
      'vil',
      (q) =>
        plano(q, cam, 1, () =>
          amongo(
            q,
            poseA({
              rosto: { olho: t > 0.72 ? 'riso' : 'mau', boca: 'risada', abre: 0.5 + 0.5 * Math.abs(Math.sin(t * 16)) },
              bD: [lerp(18, 40, m) + soco * 26, lerp(66, -96, m) + soco * 50, lerp(20, 24, m)],
              maoD: t > 0.68 ? 'aberta' : 'punhoA',
              bE: [-34, lerp(66, 34, m), 24],
              lado: -0.06 * m + soco * 0.14,
              est: 1 + 0.06 * m - soco * 0.05,
            }),
            { x: 1190, y: 915, s: 1.86, yaw: 0.34, t },
          ),
        ),
      {
        tom: { cor: mc('#7a78c8', '#ffffff', k * 0.8 + carr * 0.2), alfa: 1 },
        rim: [
          { cor: k ? '#ffe37a' : '#6fd8ff', dx: k ? -12 : 8, dy: 4, alfa: 1 },
          { cor: '#7fb8ff', dx: 8, dy: -3, alfa: 0.7 },
        ],
      },
    );
    // energia juntando na mão
    plano(g, cam, 1, () => {
      const hx = 1190 + 175,
        hy = 480;
      if (t < 0.74) {
        g.save();
        g.globalCompositeOperation = 'lighter';
        g.fillStyle = gradR(g, hx, hy, 4, 190 * carr + 20, [
          [0, 'rgba(255,255,255,.95)'],
          [0.25, 'rgba(120,200,255,.75)'],
          [1, 'rgba(40,40,255,0)'],
        ]);
        g.fillRect(hx - 240, hy - 240, 480, 480);
        g.restore();
        for (let i = 0; i < 4; i++) {
          const a = hash(i + Math.floor(t * 20) * 5) * TAU;
          raio(g, hx, hy, hx + Math.cos(a) * 230 * carr, hy + Math.sin(a) * 230 * carr, {
            sem: i + Math.floor(t * 20) * 9,
            amp: 30,
            lw: 4,
            ramos: 1,
          });
        }
        for (let i = 0; i < 26; i++) {
          const u = (hash(i) + t * 1.7) % 1,
            a = hash(i + 50) * TAU,
            d = (1 - u) * 420;
          g.fillStyle = ['#ffd23c', '#6fd8ff', '#ff5a6e'][i % 3];
          g.globalAlpha = u;
          g.beginPath();
          g.arc(hx + Math.cos(a) * d, hy + Math.sin(a) * d, 5 * (1 - u) + 2, 0, TAU);
          g.fill();
          g.globalAlpha = 1;
        }
      } else {
        const v = t - 0.72;
        onda(g, 1590, 520, 430 + v * 1700, 60 * (1 - v), { cor: '#fff', alfa: 1 - v * 1.1 });
        onda(g, 1590, 520, 380 + v * 1200, 30 * (1 - v), { cor: '#ffd23c', alfa: 1 - v * 1.1 });
        faiscas(g, 1590, 520, v * 1.1, { n: 34, v: 1100, lw: 9, grav: 120, cor: '#bff2ff', cor2: '#ffd23c' });
        for (let i = 0; i < 3; i++) {
          const a = hash(i + Math.floor(t * 18) * 3) * TAU;
          raio(g, 1590 + Math.cos(a) * 420, 520 + Math.sin(a) * 430, 1590 + Math.cos(a) * 760, 520 + Math.sin(a) * 720, {
            sem: i + Math.floor(t * 18) * 7,
            amp: 40,
            lw: 5,
          });
        }
      }
    });
    if (t > 0.72) {
      ventania(g, t, 1590, 520, 0.7 * k);
    }
    if (t > 0.72 && t < 0.8) clarao(g, 1 - (t - 0.72) * 12, '#eef4ff');
    vinheta(g, 0.45);
    aberracao(g, c, 9 * Math.exp(-Math.max(0, t - 0.72) * 6) * k);
  },
};
/** riscos sendo puxados para um ponto */
function ventania(g, t, px, py, alfa = 0.8, n = 46, cor = '#e8f6ff') {
  g.save();
  g.fillStyle = cor;
  for (let i = 0; i < n; i++) {
    const u = (hash(i * 3) + t * (1.1 + hash(i * 3 + 1))) % 1,
      a = hash(i * 3 + 2) * TAU + u * 0.7,
      r0 = lerp(1900, 180, u ** 0.7),
      r1 = r0 + 90 + 330 * (1 - u),
      w = 2 + 5 * (1 - u) * hash(i + 77),
      a2 = a - 0.09;
    g.globalAlpha = alfa * Math.sin(Math.PI * u) * 0.9;
    g.beginPath();
    g.moveTo(px + Math.cos(a) * r0, py + Math.sin(a) * r0);
    g.quadraticCurveTo(
      px + (Math.cos((a + a2) / 2) * (r0 + r1)) / 2 + w,
      py + (Math.sin((a + a2) / 2) * (r0 + r1)) / 2 + w,
      px + Math.cos(a2) * r1,
      py + Math.sin(a2) * r1,
    );
    g.quadraticCurveTo(
      px + (Math.cos((a + a2) / 2) * (r0 + r1)) / 2 - w,
      py + (Math.sin((a + a2) / 2) * (r0 + r1)) / 2 - w,
      px + Math.cos(a) * r0,
      py + Math.sin(a) * r0,
    );
    g.fill();
  }
  g.restore();
}
// ------------------------------------------------------------------ 9. sugado (o desenho original em movimento)
/** coisas da casa indo embora; cada uma espirala até o centro */
function voando(g, t, px, py, lista) {
  for (const [f, x, y, s, ini, dur, gi] of lista) {
    const u = clamp((t - ini) / dur);
    if (u >= 1) continue;
    const e = u <= 0 ? 0 : u ** 1.7,
      a = e * 1.5,
      dx = (x - px) * (1 - e),
      dy = (y - py) * (1 - e),
      c = Math.cos(a),
      q = Math.sin(a),
      tr = u <= 0 ? ruido2(t * 22, gi * 9) * 5 * smooth((t - ini + 0.5) * 3) : 0;
    g.save();
    g.translate(px + dx * c - dy * q + tr, py + dx * q + dy * c + tr * 0.6);
    g.rotate(u * gi * 5 + tr * 0.01);
    const z = s * (1 - e * 0.93);
    g.scale(z, z);
    f(g, t);
    g.restore();
  }
}
const papel = (g) =>
  peca(
    g,
    poli([
      [-26, -34],
      [24, -30],
      [28, 34],
      [-22, 32],
    ]),
    { cor: '#fff', som: '#c9c3e6', luz: [-4, -5], lw: 3 },
  );
const controle = (g) => {
  peca(
    g,
    arred(
      [
        [-14, -44],
        [14, -44],
        [14, 44],
        [-14, 44],
      ],
      8,
    ),
    { cor: '#3a3a48', som: '#1a1826', luz: [-4, -4], lw: 3 },
  );
  for (let i = 0; i < 6; i++) {
    g.fillStyle = i ? '#9fa4c8' : '#ff3b45';
    g.beginPath();
    g.arc(-6 + (i % 2) * 12, -30 + Math.floor(i / 2) * 16, 4, 0, TAU);
    g.fill();
  }
};
const almofada = (g) =>
  peca(
    g,
    suave([
      [-50, -44, 1],
      [0, -34],
      [50, -44, 1],
      [42, 0],
      [50, 44, 1],
      [0, 34],
      [-50, 44, 1],
      [-42, 0],
    ]),
    { cor: '#ffb84a', som: '#c9762a', luz: [-8, -8], lw: 4 },
  );
const coisaEscura = (g) => {
  const p = suave([
    [-30, -10],
    [-22, -34],
    [-8, -36],
    [-4, -10],
    [8, 2],
    [22, -16],
    [34, -40],
    [52, -36],
    [52, -4],
    [34, 34],
    [0, 48],
    [-26, 30],
  ]);
  peca(g, p, { cor: '#5a5140', som: '#2c2722', luz: [-6, -7], lw: 4 });
  g.fillStyle = '#c9c4b4';
  g.beginPath();
  g.ellipse(36, -22, 9, 7, 0, 0, TAU);
  g.fill();
};
const cSuccao = {
  nome: 'succao',
  dur: 4.6,
  sons: [
    [0, 'vento_portal', 1],
    [0.35, 'vidro', 0.5],
    [0.7, 'objeto', 0.6, 0.3],
    [1.8, 'impacto', 0.7],
    [1.82, 'vento_portal', 0.9],
    [2.4, 'objeto', 0.6, 0.4],
    [3.72, 'estica', 0.7],
    [3.95, 'dedo', 0.8, -0.3],
    [4.1, 'dedo', 0.85, -0.3],
    [4.22, 'dedo', 0.9, -0.2],
    [4.34, 'whoosh_longo', 1],
  ],
  vozes: [
    [0.7, 'amongo_risada2'],
    [2.6, 'dani_nao'],
  ],
  f(g, c, t, T) {
    if (t < 1.8) {
      // plano aberto: tudo sai do chão
      const px = 1560,
        py = 520,
        tr = tremor(t, 9 + t * 5),
        k = clamp(t / 0.5),
        cam = { x: lerp(60, -30, t / 1.8), y: 20, z: lerp(1.0, 1.12, t / 1.8), dx: tr[0], dy: tr[1], r: 0.02 * Math.sin(t * 6) - t * 0.012 };
      sala(g, T, cam, {
        luz: 0.85,
        vidro: vidroNoite('portal', 1),
        tvK: 1.3,
        tvCor: '#7f9bff',
        semTV: true,
        semRelogio: t > 0.55,
        semVaso: t > 0.75,
        meio: () => {},
        frente: () => {},
      });
      tingir(g, '#c9d0ff', 0.8, 'multiply');
      plano(g, cam, 1, () => {
        portal(g, px, py, 470 + Math.sin(t * 7) * 10, T);
      });
      plano(g, cam, 1, () => {
        voando(g, t, px, py, [
          [(q) => relogioParede(q, 0, 0, 74, { hora: t }), 1390, 272, 1, 0.55, 0.9, 1],
          [
            (q) => {
              flor(q, 0, -58, 1.0);
              vaso(q, 0, 0, 0.94);
            },
            1035,
            700,
            1,
            0.75,
            1.0,
            -0.7,
          ],
          [papel, 760, 860, 1, 0.1, 1.2, 1.2],
          [papel, 900, 900, 0.9, 0.35, 1.1, -1.4],
          [controle, 700, 760, 1, 0.3, 1.1, 1.6],
          [almofada, 600, 660, 1.2, 0.6, 1.1, 1],
          [papel, 520, 520, 1.1, 0.9, 1.1, 1.3],
          [(q) => balde(q, 0, 20, 1, 0), 560, 720, 1, 0.15, 1.2, -1.2],
          ...Array.from({ length: 20 }, (_, i) => [
            (q) => pipoca(q, 0, 0, 1.2, i),
            480 + hash(i) * 500,
            560 + hash(i + 9) * 300,
            1,
            0.1 + hash(i + 5) * 1.1,
            0.9,
            2,
          ]),
        ]);
        amongo(
          g,
          poseA({
            rosto: { olho: 'riso', boca: 'risada', abre: 0.4 + 0.6 * Math.abs(Math.sin(t * 15)) },
            bE: [-52, lerp(-20, -40, k), 20],
            bD: [52, lerp(-20, -40, k), 20],
            maoE: 'aberta',
            maoD: 'aberta',
            est: 1 + 0.03 * Math.sin(t * 30),
          }),
          { x: 1770, y: 1010, s: 1.75, yaw: -0.5, t },
        );
        // ele agarrado no braço do sofá, corpo na horizontal
        const b = Math.sin(t * 15) * 0.05,
          lev = E.outBack(clamp((t - 0.05) * 2.4));
        danicraft(
          g,
          pose({
            rosto: { ...ROSTO.susto, abre: 0.7 + 0.3 * Math.sin(t * 20), queixo: 14 },
            chapeu: 1,
            hatY: 12 + 6 * Math.sin(t * 21),
            hatR: 0.3,
            cab: { roll: 1.2 * lev + b, yaw: 0.2 },
            bE: { tela: [(414 - 540) / 1.25, (712 - (850 - 74 * lev)) / 1.25], z: 40 },
            bD: [30, -10, 30],
            maoD: 'aberta',
            maoE: 'agarra',
            angE: -0.75,
            pE: [-20, -20 + Math.sin(t * 17) * 12, 14],
            pD: [22, -26 - Math.sin(t * 17) * 12, -6],
            cauda: { ang: 0.1, onda: 0.5, fase: t * 22, comp: 1.5 },
            peito: { giro: b * 3 },
          }),
          { x: 540, y: 850 - 74 * lev, s: 1.25, yaw: 0.3, roll: -1.28 * lev + b, piv: [0, -170, 0], t, esvoaca: { ang: 0.05, k: 1 } },
        );
        ventania(g, t, px, py, 0.8);
      });
      vinheta(g, 0.4);
      return;
    }
    const u = t - 1.8,
      tr = tremor(t, 10 + (u > 1.6 ? 8 : 0)),
      px = 1676,
      py = 776;
    if (t < 3.72) {
      // o desenho do usuário, quadro a quadro
      const z = 1 + 0.06 * smooth(u / 1.9) + 0.14 * Math.exp(-u * 7);
      g.save();
      g.translate(W / 2 + tr[0], H / 2 + tr[1]);
      g.scale(z, z);
      g.rotate(-0.012 + 0.008 * Math.sin(u * 8));
      g.translate(-W / 2, -H / 2);
      g.fillStyle = PAREDE;
      g.fillRect(-200, -200, W + 400, H + 400);
      g.fillStyle = 'rgba(120,190,100,.14)';
      for (let i = -3; i < 16; i++) g.fillRect(i * 150, -200, 75, H + 400);
      g.save();
      g.globalCompositeOperation = 'lighter';
      g.fillStyle = gradR(g, px, py, 500, 1700, [
        [0, 'rgba(90,130,255,.55)'],
        [1, 'rgba(60,60,200,0)'],
      ]);
      g.fillRect(-200, -200, W + 400, H + 400);
      g.restore();
      janela(g, 860, 34, 545, 416, 1.5, vidroNoite('portal', 1));
      portal(g, px, py, 690 + Math.sin(u * 8) * 10, T);
      voando(g, t, px, py, [
        [coisaEscura, 1800, 470, 1.9, 2.5, 1.6, -1],
        [(q) => flor(q, 0, 30, 1.0, 0.4), 1690, 640, 1.2, 2.3, 1.2, 2],
        [(q) => vaso(q, 0, 30, 1.25, 0), 1500, 850, 2.3, 2.35, 1.5, 0.8],
        [papel, 900, 900, 2, 1.8, 1.3, 1.4],
        [papel, 1180, 160, 1.7, 2.6, 1.2, -1.6],
        [controle, 1040, 980, 1.8, 2.2, 1.3, 1.5],
        ...Array.from({ length: 12 }, (_, i) => [
          (q) => pipoca(q, 0, 0, 2.4, i),
          700 + hash(i) * 700,
          100 + hash(i + 9) * 900,
          1,
          1.8 + hash(i + 5) * 1.4,
          1,
          2,
        ]),
      ]);
      {
        const e = clamp((u - 0.5) / 1.5),
          v = e ** 1.8;
        relogioParede(g, lerp(1418, px, v), lerp(330, py, v) + Math.sin(u * 14) * 6, 205 * (1 - v * 0.9), {
          giro: -0.5 + u * 0.5,
          achat: 0.72,
          hora: u * 2,
          esp: 34 * (1 - v),
        });
      }
      // sofá do canto
      peca(
        g,
        suave([
          [-220, 470],
          [90, 474],
          [210, 540],
          [300, 700],
          [350, 900],
          [384, 1180, 1],
          [-220, 1180, 1],
        ]),
        { cor: SOFA, som: '#4f2110', luz: [-22, -20], lw: 9 },
      );
      g.fillStyle = 'rgba(30,8,10,.5)';
      g.beginPath();
      g.ellipse(196, 742, 92, 52, 0.1, 0, TAU);
      g.fill();
      for (const [a, b] of [
        [262, 700],
        [278, 748],
      ])
        curva(
          g,
          [
            [a, b],
            [a - 40, b + 18],
            [a - 66, b + 6],
          ],
          6,
        );
      const b = ruido2(u * 16, 3),
        esc = map(u, 1.2, 1.92, 0, 1);
      danicraft(
        g,
        pose({
          rosto: { olho: 'apertado', boca: t < 2.62 ? 'dentes' : 'grito', abre: 0.62 + 0.3 * Math.sin(t * 27), sob: [-0.5, -0.4, -0.2] },
          chapeu: 0,
          vento: 1.15 + 0.15 * Math.sin(u * 21),
          cab: { roll: 1.18 + b * 0.05, yaw: 0.12 },
          bE: { tela: [-104 - esc * 2, -196], z: 50 },
          maoE: 'agarra',
          angE: 1.32,
          bD: { tela: [108 + Math.sin(u * 15) * 4, -222 + b * 6], z: 40 },
          maoD: 'bloco',
          cotD: [0.4, -1, 0],
          pE: [-26, -14 + Math.sin(u * 13) * 14, 20],
          pD: [20, -24 - Math.sin(u * 13) * 14, -8],
          joE: [-1, 0, 0.6],
          cauda: { ang: 0.15, onda: 0.5, fase: u * 24, comp: 1.25 },
        }),
        {
          x: 612,
          y: 1500,
          s: 4.4,
          yaw: 0.22,
          roll: -1.12 + b * 0.02,
          piv: [0, -190, 0],
          t: u,
          esvoaca: { ang: 0.12, k: 1.1 },
          persp: 900,
          semRelogio: false,
          relogio: 0.4,
        },
      );
      // chapéu escapando
      {
        const e = clamp((u - 1.0) / 0.9),
          v = e ** 2;
        chapeuSolto(g, {
          x: lerp(1210, px, v),
          y: lerp(560, py, v) + b * 6,
          s: 4.3 * (1 - v * 0.9),
          roll: 1.7 + v * 4 + b * 0.05,
          pitch: 0.25,
          yaw: 0.3,
        });
      }
      // tracinhos de tremida do desenho
      g.save();
      const j = Math.floor(u * 12) % 2 ? 6 : -4;
      for (const [x, y, a, n] of [
        [214, 236, 0, 2],
        [656, 40, 2.0, 3],
        [820, 140, 2.2, 2],
        [800, 350, 0.1, 2],
        [430, 945, 1.7, 2],
        [900, 880, 2.1, 2],
        [70, 540, 0.5, 2],
      ]) {
        g.save();
        g.translate(x + j, y);
        g.rotate(a);
        for (let i = 0; i < n; i++)
          curva(
            g,
            [
              [-i * 20 - 8, -38 + i * 6],
              [-i * 20 - 26, 0],
              [-i * 20 - 8, 38 - i * 6],
            ],
            7,
          );
        g.restore();
      }
      g.restore();
      ventania(g, t, px, py, 0.7, 40);
      g.restore();
      vinheta(g, 0.4);
      if (u < 0.08) clarao(g, 1 - u * 12);
      return;
    }
    // os dedos soltando, um por um
    const v = t - 3.72,
      sol = [0.23, 0.38, 0.5].filter((a) => v > a).length,
      foi = clamp((v - 0.6) / 0.28),
      t2 = tremor(t, 12);
    g.save();
    g.translate(t2[0], t2[1]);
    g.scale(1.06, 1.06);
    g.fillStyle = gradR(g, 2100, 700, 100, 2300, [
      [0, '#cfe0ff'],
      [0.2, '#5d86dd'],
      [0.5, '#3a6a4a'],
      [1, '#1f3f2a'],
    ]);
    g.fillRect(-60, -60, W + 120, H + 120);
    portal(g, 2150, 650, 760, T, { alfa: 0.9 });
    ventania(g, t, 2100, 700, 0.9, 46);
    peca(
      g,
      suave([
        [-200, 560],
        [500, 560],
        [820, 640],
        [960, 830],
        [1000, 1200, 1],
        [-200, 1200, 1],
      ]),
      { cor: SOFA, som: '#4f2110', luz: [-34, -34], lw: 13 },
    );
    if (foi < 1) {
      const dx = foi * foi * 1900 + sol * 26 + v * 40,
        dy = -foi * 160;
      g.save();
      g.translate(690 + dx, 610 + dy);
      g.rotate(-0.06 - foi * 0.5);
      const Lz = [-18, -20];
      peca(
        g,
        suave([
          [60, -90],
          [420, -120],
          [900, -170],
          [1700, -260],
          [1700, 120],
          [900, 90],
          [420, 90],
          [90, 80],
        ]),
        { cor: '#8C01FE', som: '#4a0a9c', luz: Lz, lw: 12 },
      );
      peca(
        g,
        suave([
          [-40, -110],
          [120, -120],
          [230, -96],
          [240, 70],
          [110, 96],
          [-40, 90],
        ]),
        { cor: '#FFCE97', som: '#d98f72', luz: Lz, lw: 12 },
      );
      for (let i = 0; i < 4; i++) {
        const solto = i < sol,
          y = -92 + i * 58,
          e = solto ? E.outBack(clamp((v - [0.23, 0.38, 0.5][i]) * 7)) : 0,
          p = suave(
            solto
              ? [
                  [-20, y - 26],
                  [-150 - e * 30, y - 60 - e * 30],
                  [-196 - e * 30, y - 44 - e * 40],
                  [-186 - e * 30, y - 8 - e * 30],
                  [-60, y + 26],
                ]
              : [
                  [-10, y - 28],
                  [-130, y - 34],
                  [-210, y - 8],
                  [-226, y + 50],
                  [-190, y + 66],
                  [-160, y + 34],
                  [-110, y + 26],
                  [-10, y + 28],
                ],
          );
        peca(g, p, { cor: '#FFCE97', som: '#d98f72', luz: Lz, lw: 12 });
      }
      g.restore();
      if (foi <= 0)
        for (let i = 0; i < 4; i++) {
          const u2 = (v * 2.4 + i * 0.25) % 1;
          gotaSuor(g, 700 + i * 60, 470 - u2 * 90, 16 * (1 - u2));
        }
    }
    g.restore();
    vinheta(g, 0.5);
    if (foi > 0) zoomBorrado(g, c, 1900, 620, 0.25 * foi, 6);
    clarao(g, map(v, 0.8, 0.88, 0, 0.6), '#dfe8ff');
    if (v < 0.06) clarao(g, 0.5 - v * 8);
  },
};
function gotaSuor(g, x, y, r) {
  if (r < 1) return;
  g.fillStyle = '#9fe6ff';
  g.beginPath();
  g.moveTo(x, y - r * 1.8);
  g.quadraticCurveTo(x + r, y - r * 0.2, x + r, y + r * 0.3);
  g.arc(x, y + r * 0.3, r, 0, Math.PI);
  g.quadraticCurveTo(x - r, y - r * 0.2, x, y - r * 1.8);
  g.fill();
  g.lineWidth = 5;
  g.strokeStyle = TINTA;
  g.stroke();
}
// ------------------------------------------------------------------ 10. túnel
const cTunel = {
  nome: 'tunel',
  dur: 2.2,
  sons: [
    [0, 'tunel', 1],
    [0.1, 'grito_longe', 0.4],
    [1.75, 'clarao', 0.9],
  ],
  vozes: [],
  f(g, c, t, T) {
    g.fillStyle = '#12083a';
    g.fillRect(0, 0, W, H);
    const cx = 960 + Math.sin(t * 3) * 90,
      cy = 540 + Math.cos(t * 2.3) * 60,
      cs = ['#4E72C6', '#FDCE04', '#5d86dd', '#0033FF', '#8A67A8', '#FD0003'],
      v = t * 5.5 + t * t * 1.6;
    for (let i = 0; i <= 26; i++) {
      const d = i + 1 - (v % 1),
        r = 1500 / d ** 1.25,
        n = i + Math.floor(v),
        k = clamp(d / 24),
        ox = Math.sin(n * 0.35) * 150 * (1 - 1 / d),
        oy = Math.cos(n * 0.28) * 90 * (1 - 1 / d);
      g.fillStyle = mc(cs[((n % 6) + 6) % 6], '#1a0a4a', k * 0.72);
      g.beginPath();
      g.ellipse(cx + ox, cy + oy, r, r * 0.94, n * 0.2, 0, TAU);
      g.fill();
      g.lineWidth = clamp(18 / d, 1, 12);
      g.strokeStyle = 'rgba(12,4,40,.75)';
      g.stroke();
    }
    const fx = cx + Math.sin((Math.floor(v) + 27) * 0.35) * 145,
      fy = cy + Math.cos((Math.floor(v) + 27) * 0.28) * 86,
      bl = map(t, 1.2, 2.2, 0, 1, E.inQuad);
    g.save();
    g.globalCompositeOperation = 'lighter';
    g.fillStyle = gradR(g, fx, fy, 0, 260 + bl * 1500, [
      [0, 'rgba(255,255,255,1)'],
      [0.18, 'rgba(210,240,255,.8)'],
      [1, 'rgba(120,80,255,0)'],
    ]);
    g.fillRect(0, 0, W, H);
    g.restore();
    linhasFoco(g, fx, fy, { r0: 240, n: 70, cor: '#ffffff', alfa: 0.55, sem: Math.floor(t * 18), larg: 0.8 });
    const e = E.inQuad(clamp(t / 2)),
      s = lerp(3.0, 0.32, e),
      dx = lerp(700, fx, E.io(clamp(t / 1.7))),
      dy = lerp(700, fy, E.io(clamp(t / 1.7))),
      gi = t * 5.4;
    danicraft(
      g,
      pose({
        rosto: { ...ROSTO.susto, queixo: 17 },
        chapeu: 0,
        vento: -1,
        bE: [-60, -40 + Math.sin(t * 20) * 14, 20],
        bD: [60, -40 - Math.sin(t * 20) * 14, 20],
        maoE: 'aberta',
        maoD: 'aberta',
        pE: [-46, -10 + Math.sin(t * 17) * 14, 24],
        pD: [46, -10 - Math.sin(t * 17) * 14, -10],
        cauda: { ang: gi + 1.2, onda: 0.5, fase: t * 22, comp: 1.5 },
        cab: { roll: Math.sin(t * 9) * 0.1 },
      }),
      {
        x: dx,
        y: dy + 170 * s,
        s,
        yaw: Math.sin(t * 4) * 0.7,
        pitch: 0.5 * Math.sin(t * 5),
        roll: gi,
        piv: [0, -170, 0],
        t,
        relogio: 0.6 + 0.4 * Math.sin(t * 20),
        tom: (q) => mc(q, '#dfe6ff', bl * 0.5),
      },
    );
    // chapéu, pantufas e pipoca indo junto
    chapeuSolto(g, { x: lerp(1500, fx, e), y: lerp(200, fy, e), s: s * 0.9, roll: -t * 7, pitch: 0.4 });
    for (let i = 0; i < 14; i++) {
      const u = (hash(i) + t * 0.6) % 1,
        a = hash(i + 4) * TAU + t;
      pipoca(g, fx + Math.cos(a) * 1100 * (1 - u) ** 2, fy + Math.sin(a) * 700 * (1 - u) ** 2, 5 * (1 - u) + 0.6, i + t * 5);
    }
    zoomBorrado(g, c, fx, fy, 0.1 + bl * 0.2, 5);
    clarao(g, map(t, 1.75, 2.2, 0, 1, E.inQuad));
    clarao(g, map(t, 0, 0.2, 0.6, 0), '#dfe8ff');
    vinheta(g, 0.5, '#0a0040');
  },
};

export const ATO1 = [cSP, cCasa, cSala, cTV, cReacao, cApagao, cVilao, cPortal, cSuccao, cTunel];
