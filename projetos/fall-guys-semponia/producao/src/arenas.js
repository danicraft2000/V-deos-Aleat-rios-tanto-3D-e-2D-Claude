// Mundo do jogo: céus, pistas infláveis, obstáculos, ilhas, arena do Rino, lama rosa, placar de chances e carimbos.
import { W, H, TAU, Path2D, TINTA, clamp, lerp, smooth, hash, mc, sombraDe, luzDe, grad, suave, arred, circ, fixo, E, v3, m3 } from './nucleo.js';
import { Cena, PAD, giroW, fundoCeu, rumo } from './cena3.js';
import { ceu, letreiro, estrelaImpacto } from './fx.js';
import { peca, linha, capsula } from './boneco.js';
import { cabecaSolta, ROSTO } from './danicraft.js';

export const COR3 = {
  rosa: '#ff6fbb',
  rosaC: '#ff9ed4',
  amar: '#ffd23c',
  amarC: '#ffe27a',
  ciano: '#34d0f5',
  azul: '#2f7bff',
  roxo: '#9b5cff',
  verde: '#5bd94c',
  laranja: '#ff8a2f',
  branco: '#fff6ff',
};
const N = (l) => l.map(([x, y, e, s, o]) => [x, y, e, s, o]);
// ------------------------------------------------------------------ céus
export const CEUS = {
  dia: () =>
    ceu(
      'dia',
      [
        [0, '#1f78f0'],
        [0.3, '#4fb4ff'],
        [0.5, '#b4ecff'],
        [0.56, '#f2feff'],
        [0.66, '#c4ecff'],
        [1, '#6fb8ff'],
      ],
      {
        sol: [700, 420, 900, '#fff6c8'],
        bruma: '#cfeeff',
        nuvens: N([
          [250, 780, 0.8, 1],
          [760, 800, 0.55, 2],
          [1250, 770, 0.9, 3],
          [1800, 800, 0.6, 4],
          [2350, 780, 0.95, 5],
          [500, 560, 0.42, 6],
          [1550, 500, 0.5, 7],
          [2150, 590, 0.36, 8],
          [150, 960, 1.4, 9],
          [900, 990, 1.2, 10],
          [1650, 970, 1.5, 11],
          [2450, 985, 1.3, 12],
          [500, 1210, 1.8, 13],
          [1400, 1230, 2, 14],
          [2300, 1200, 1.9, 15],
        ]),
      },
    ),
  tarde: () =>
    ceu(
      'tarde',
      [
        [0, '#5a35c8'],
        [0.28, '#c45ad8'],
        [0.46, '#ff8fb0'],
        [0.55, '#ffd9a0'],
        [0.66, '#ffb0a8'],
        [1, '#8a5ad0'],
      ],
      {
        sol: [1900, 700, 1000, '#fff0b0'],
        bruma: '#ffc4c0',
        nuvens: N([
          [300, 780, 0.8, 21, { cor: '#ffd6c8', som: '#d987b8' }],
          [900, 800, 0.6, 22, { cor: '#ffd6c8', som: '#d987b8' }],
          [1500, 775, 0.9, 23, { cor: '#ffe0c0', som: '#e08fa8' }],
          [2250, 800, 0.8, 24, { cor: '#ffe6c0', som: '#e593a0' }],
          [650, 540, 0.45, 25, { cor: '#ffb8d0', som: '#b868c8' }],
          [1700, 480, 0.5, 26, { cor: '#ffc4c8', som: '#c070c0' }],
          [200, 980, 1.4, 27, { cor: '#ffc8c8', som: '#c47ab8' }],
          [1100, 1000, 1.5, 28, { cor: '#ffc0c8', som: '#b870b8' }],
          [2100, 990, 1.5, 29, { cor: '#ffcabc', som: '#c878b0' }],
          [600, 1230, 2, 30, { cor: '#e8a0c8', som: '#9a5cb8' }],
          [1800, 1230, 2.1, 31, { cor: '#e8a0c8', som: '#9a5cb8' }],
        ]),
      },
    ),
  areia: () =>
    ceu(
      'areia',
      [
        [0, '#e0602c'],
        [0.3, '#ff9a3c'],
        [0.5, '#ffd06a'],
        [0.56, '#fff0b8'],
        [0.68, '#ffc06a'],
        [1, '#d86a4a'],
      ],
      {
        sol: [1350, 620, 1000, '#fff8d0'],
        bruma: '#ffd090',
        nuvens: N([
          [260, 790, 0.8, 41, { cor: '#ffe6b0', som: '#f0a060' }],
          [980, 805, 0.55, 42, { cor: '#ffe6b0', som: '#f0a060' }],
          [1700, 785, 0.9, 43, { cor: '#ffeab8', som: '#f0a868' }],
          [2400, 800, 0.7, 44, { cor: '#ffe6b0', som: '#f0a060' }],
          [300, 990, 1.5, 45, { cor: '#ffd8a0', som: '#e08a58' }],
          [1300, 1000, 1.6, 46, { cor: '#ffd8a0', som: '#e08a58' }],
          [2300, 990, 1.5, 47, { cor: '#ffd8a0', som: '#e08a58' }],
          [800, 1230, 2.1, 48, { cor: '#f8b888', som: '#c86a50' }],
          [2000, 1240, 2.1, 49, { cor: '#f8b888', som: '#c86a50' }],
        ]),
      },
    ),
  roxo: () =>
    ceu(
      'roxo',
      [
        [0, '#2a1a8c'],
        [0.35, '#6a3ad0'],
        [0.52, '#c86ae8'],
        [0.57, '#ffc0f0'],
        [0.7, '#e878c8'],
        [1, '#a03aa8'],
      ],
      {
        sol: [900, 660, 900, '#ffd6f8'],
        bruma: '#e6a8f0',
        nuvens: N([
          [300, 780, 0.85, 61, { cor: '#e8b8ff', som: '#9a68d8' }],
          [1000, 800, 0.6, 62, { cor: '#e8b8ff', som: '#9a68d8' }],
          [1700, 775, 0.95, 63, { cor: '#f0c4ff', som: '#a070dc' }],
          [2350, 800, 0.7, 64, { cor: '#e8b8ff', som: '#9a68d8' }],
          [500, 1000, 1.5, 65, { cor: '#d89af0', som: '#8a54c8' }],
          [1700, 1000, 1.6, 66, { cor: '#d89af0', som: '#8a54c8' }],
        ]),
      },
    ),
  epico: () =>
    ceu(
      'epico',
      [
        [0, '#0e0a4a'],
        [0.25, '#2c1c8c'],
        [0.42, '#6a2cb8'],
        [0.52, '#d84a9c'],
        [0.57, '#ffb06a'],
        [0.66, '#a83c98'],
        [1, '#2a1470'],
      ],
      {
        sol: [1350, 780, 900, '#ffe0a0'],
        bruma: '#8a3ca8',
        nuvens: N([
          [250, 790, 0.85, 81, { cor: '#c86ac8', som: '#5a2c9c', topo: '#ffb0b8' }],
          [950, 805, 0.6, 82, { cor: '#c86ac8', som: '#5a2c9c', topo: '#ffb0b8' }],
          [1800, 785, 0.95, 83, { cor: '#d070c0', som: '#5f2f9c', topo: '#ffb8a8' }],
          [2450, 800, 0.7, 84, { cor: '#c86ac8', som: '#5a2c9c', topo: '#ffb0b8' }],
          [400, 1000, 1.6, 85, { cor: '#8a48b8', som: '#3c1f80', topo: '#d880c8' }],
          [1500, 1010, 1.7, 86, { cor: '#8a48b8', som: '#3c1f80', topo: '#d880c8' }],
          [2500, 1000, 1.6, 87, { cor: '#8a48b8', som: '#3c1f80', topo: '#d880c8' }],
          [900, 1240, 2.2, 88, { cor: '#5a309c', som: '#2a1668', topo: '#9458b8' }],
          [2100, 1240, 2.2, 89, { cor: '#5a309c', som: '#2a1668', topo: '#9458b8' }],
        ]),
      },
    ),
};
/** cena do jogo com céu pronto. cam = {pos, alvo, fov, roll, dx, dy} */
export function mundo(g, nome, cam, { nev = null, giro = 0 } = {}) {
  const NV = { dia: '#c8efff', tarde: '#ffc8b8', areia: '#ffd890', roxo: '#e0a8f4', epico: '#b050a8' };
  const cn = new Cena(g, { fov: 46, ...cam, nevoa: nev ?? { cor: NV[nome], z0: 26, z1: 110, max: 0.72 } });
  fundoCeu(cn, CEUS[nome](), { giro, hz: 0.555 });
  return cn;
}

// ------------------------------------------------------------------ pista reta (ao longo de z)
/** o = {z0, z1 (múltiplos de 6), larg, inc: inclinação (y por z), cores} */
export function pista(
  cn,
  {
    z0 = -12,
    z1 = 90,
    larg = 10,
    passo = 6,
    inc = 0,
    x = 0,
    cores = [
      [COR3.rosa, COR3.rosaC],
      [COR3.amar, COR3.amarC],
    ],
    grade = true,
    esp = 1.3,
  } = {},
) {
  const Y = (z) => z * inc,
    zi = Math.floor(z0 / passo) * passo,
    faixas = [];
  for (let z = zi; z < z1; z += passo) faixas.push(z);
  const perto = cn.pos[2];
  faixas.sort((a, b) => Math.abs(b + passo / 2 - perto) - Math.abs(a + passo / 2 - perto));
  for (const z of faixas) {
    const i = Math.round(z / passo),
      [c1, c2] = cores[((i % cores.length) + cores.length) % cores.length],
      zm = Math.max(0.5, cn.prof([x, Y(z + passo / 2), z + passo / 2])),
      a = -larg / 2 + x,
      b = larg / 2 + x,
      P = (xx, zz, dy = 0) => [xx, Y(zz) + dy, zz];
    if (cn.prof(P(x, z + passo)) < -passo && cn.prof(P(x, z)) < -passo) continue;
    const lado = cn.pos[0] < a ? [a, 1] : cn.pos[0] > b ? [b, 1] : null,
      L = cn.larg(zm, 1);
    for (const xx of [a, b])
      if ((xx === a) === cn.pos[0] < x && lado)
        cn.face([P(xx, z), P(xx, z + passo), P(xx, z + passo, -esp), P(xx, z, -esp)], cn.neb(sombraDe(c1, 0.4), zm), { lw: L });
    cn.face([P(a, z), P(b, z), P(b, z, -esp), P(a, z, -esp)], cn.neb(sombraDe(c1, 0.3), zm), { lw: L });
    cn.face([P(a, z), P(b, z), P(b, z + passo), P(a, z + passo)], cn.neb(c1, zm), { lw: L });
    const q = (u, v) => P(lerp(a, b, u), lerp(z, z + passo, v)),
      cor = cn.neb(c2, zm);
    if (i % 2)
      for (const v of [0.08, 0.56]) cn.face([q(0.16, v), q(0.5, v + 0.2), q(0.84, v), q(0.84, v + 0.2), q(0.5, v + 0.4), q(0.16, v + 0.2)], cor);
    else
      for (let k = 0; k < 5; k++)
        for (let j = 0; j < 3; j++)
          if ((k + j) % 2) cn.face([q(k / 5, j / 3), q((k + 1) / 5, j / 3), q((k + 1) / 5, (j + 1) / 3), q(k / 5, (j + 1) / 3)], cor);
  }
  if (grade)
    for (const s of [-1, 1])
      for (const z of faixas) {
        const i = Math.round(z / passo),
          xx = x + s * (larg / 2 + 0.25),
          p0 = [xx, Y(z) + 0.32, z],
          p1 = [xx, Y(z + passo) + 0.32, z + passo];
        cn.add(
          cn.prof([xx, Y(z + passo / 2), z + passo / 2]),
          () => cn.tubo(p0, p1, 0.42, i % 2 ? COR3.ciano : COR3.branco, { cor2: i % 2 ? '#8fe8ff' : '#ffb4de', n: 6 }),
          -0.4,
        );
      }
}
/** arco inflável com letreiro */
export function arco(cn, z, texto, { larg = 10, alt = 5.4, cor = COR3.roxo, cor2 = COR3.amar, y = 0, virado = false } = {}) {
  const img = fixo('arco_' + texto, 1400, 260, (q) => {
    q.fillStyle = grad(q, 0, 0, 0, 260, [
      [0, '#ff5aae'],
      [1, '#d8208a'],
    ]);
    q.fillRect(0, 0, 1400, 260);
    for (let i = 0; i < 24; i++) {
      q.fillStyle = i % 2 ? '#ffd23c' : '#fff';
      q.fillRect(i * 60, 0, 60, 26);
      q.fillRect(i * 60, 234, 60, 26);
    }
    letreiro(q, texto, 700, 138, { fonte: 'Titan', tam: 170, cor: '#fff', bordas: [[14, '#4a1a8c']] });
  });
  const a = larg / 2 + 0.6;
  cn.add(
    cn.prof([0, y, z]),
    () => {
      for (const s of cn.pos[0] > 0 ? [-1, 1] : [1, -1]) cn.tubo([s * a, y - 0.5, z], [s * a, y + alt, z], 0.62, cor, { cor2, n: 8 });
      cn.tubo([-a, y + alt, z], [a, y + alt, z], 0.7, cor, { cor2, n: 14 });
      const f = cn.pos[2] < z ? 1 : -1,
        zz = z - 0.75 * f;
      cn.placa(
        [
          [-3.9 * f, y + alt + 0.72, zz],
          [3.9 * f, y + alt + 0.72, zz],
          [3.9 * f, y + alt - 0.72, zz],
          [-3.9 * f, y + alt - 0.72, zz],
        ],
        img,
      );
    },
    virado ? 1 : 0,
  );
}
/** parede de portas; quebra = {i: k} abre a porta i com os pedaços voando */
export function portas(cn, z, { larg = 10, n = 5, alt = 3.3, quebra = {}, y = 0 } = {}) {
  const w = larg / n;
  for (let i = 0; i < n; i++) {
    const x = -larg / 2 + (i + 0.5) * w,
      k = quebra[i] ?? 0;
    const cor = [COR3.ciano, COR3.amar, COR3.rosa, COR3.verde, COR3.laranja][i % 5];
    if (k <= 0)
      cn.add(cn.prof([x, y, z]), () =>
        cn.caixa({
          c: [x, y, z],
          t: [w - 0.34, alt, 0.5],
          cor,
          r: 0.16,
          pad: PAD.junta(PAD.borda(0.09, luzDe(cor, 0.4), ['frente', 'tras']), (nome, q, c, inf) => {
            if (nome !== 'frente' && nome !== 'tras') return;
            const p = [];
            for (let j = 0; j < 16; j++) {
              const a = (j / 16) * TAU;
              p.push(q(0.5 + Math.cos(a) * 0.24, 0.42 + Math.sin(a) * 0.17));
            }
            c.face(p, c.neb('#fff6ff', inf.zm));
          }),
        }),
      );
    else
      for (let j = 0; j < 6; j++) {
        const u = k,
          a = hash(j * 7 + i) * TAU,
          px = x + (j % 2 ? 0.4 : -0.4) + Math.cos(a) * u * 3.2,
          py = y + 0.4 + (j / 6) * alt + u * (3 + hash(j) * 3) - 7 * u * u,
          pz = z + u * (5 + hash(j + 3) * 6);
        if (py > -6)
          cn.add(cn.prof([px, py, pz]), () =>
            cn.caixa({ c: [px, py, pz], t: [w * 0.42, alt * 0.3, 0.45], M: giroW(u * 6 + j, u * 5, u * 7 * (j % 2 ? 1 : -1)), cor, r: 0.1 }),
          );
      }
  }
  for (let i = 0; i <= n; i++) {
    const x = -larg / 2 + i * w;
    cn.add(cn.prof([x, y, z]), () => cn.tubo([x, y, z], [x, y + alt + 0.2, z], 0.24, COR3.branco, { cor2: COR3.roxo, n: 7 }), 0.1);
  }
  cn.add(
    cn.prof([0, y, z]),
    () => cn.tubo([-larg / 2, y + alt + 0.4, z], [larg / 2, y + alt + 0.4, z], 0.36, COR3.roxo, { cor2: '#c79bff', n: 14 }),
    0.15,
  );
}
/** martelo gigante: c = eixo, ang = giro em pé (balanço em x) ou deitado (gira no chão) */
export function martelo(cn, c, ang, { comp = 3.6, deitado = false, cor = COR3.rosa, y = 1.1, bias = 0 } = {}) {
  const d = deitado ? [Math.sin(ang), 0, Math.cos(ang)] : [Math.sin(ang), -Math.cos(ang), 0],
    p0 = deitado ? [c[0], c[1] + y, c[2]] : c,
    p1 = v3.add(p0, v3.mul(d, comp)),
    M = deitado ? giroW(ang) : giroW(0, 0, ang);
  cn.add(
    cn.prof(p1),
    () => {
      cn.tubo(p0, p1, 0.2, COR3.branco, { cor2: COR3.azul, n: 8 });
      const t = [2.3, 1.35, 1.35],
        cb = deitado ? v3.add(p1, [0, -0.68, 0]) : v3.add(p1, m3.ap(M, [0, -0.68, 0]));
      cn.caixa({
        c: cb,
        t: deitado ? [2.3, 1.35, 1.35] : t,
        M,
        cor,
        r: 0.3,
        pad: PAD.junta(PAD.listras(5, '#fff6ff', ['frente', 'tras', 'topo', 'base'])),
      });
    },
    bias,
  );
  if (deitado) cn.add(cn.prof(c), () => cn.cil({ c, r: 0.55, r2: 0.42, h: y + 0.4, cor: COR3.roxo, topo: '#c79bff' }));
}
/** ilha redonda flutuante com pedra embaixo */
export function ilha(
  cn,
  c,
  r,
  { alt = 0.9, cor = COR3.rosa, cor2 = COR3.amar, aneis = null, pedra = true, n = 12, giro = 0, lado = COR3.roxo } = {},
) {
  if (pedra) {
    const p = cn.p([c[0], c[1] - alt, c[2]]);
    if (p) {
      const g = cn.g,
        k = p[2],
        R = r * k * 0.96,
        h = r * k * 1.15,
        pts = [
          [-R, 0, 1],
          [-R * 0.9, h * 0.24],
          [-R * 0.62, h * 0.42],
          [-R * 0.5, h * 0.7],
          [-R * 0.2, h * 0.84],
          [R * 0.02, h * 1.06],
          [R * 0.2, h * 0.8],
          [R * 0.52, h * 0.62],
          [R * 0.66, h * 0.36],
          [R * 0.92, h * 0.2],
          [R, 0, 1],
        ];
      g.save();
      g.translate(p[0], p[1]);
      peca(g, suave(pts), { cor: cn.neb('#a878c8', p[3]), som: cn.neb('#6a4a9c', p[3]), luz: [-R * 0.12, -h * 0.05], lw: cn.larg(p[3], 1) });
      g.restore();
    }
  }
  cn.cil({
    c: [c[0], c[1] - alt, c[2]],
    r,
    h: alt,
    cor: lado,
    topo: cor,
    padLado: (i, m, f) => {
      if (i % 4 < 2) f(0.12, 0.88, '#c79bff');
    },
    padTopo: (q, ci) => {
      const z = Math.max(1, q.prof(ci));
      (
        aneis ?? [
          [1, cor],
          [0.86, cor2],
          [0.62, cor],
          [0.36, cor2],
        ]
      ).forEach(([k, cc], j) => {
        q.disco(ci, r * k, q.neb(cc, z));
        if (j === 1 || j === 2)
          for (let i = 0; i < n; i += 2)
            q.setor(ci, r * k * 0.74, r * k * 0.98, (i / n) * TAU + giro, ((i + 1) / n) * TAU + giro, q.neb(luzDe(cc, 0.32), z));
      });
    },
  });
}
/** poste central com duas barras girando */
export function barrasGira(cn, c, a1, a2, { comp = 6.8, y1 = 0.42, y2 = 1.75, r = 0.3, rastro = 0 } = {}) {
  cn.add(cn.prof(c), () => cn.cil({ c, r: 0.8, r2: 0.6, h: 2.5, cor: (i) => (Math.floor(i / 6) % 2 ? COR3.roxo : '#c79bff'), topo: COR3.amar }));
  cn.add(cn.prof(c), () => cn.bola([c[0], c[1] + 2.9, c[2]], 0.6, COR3.amar), 0.1);
  for (const [a, y, cor] of [
    [a1, y1, COR3.laranja],
    [a2, y2, COR3.ciano],
  ])
    for (const s of [0, Math.PI])
      for (let k = rastro; k >= 0; k--) {
        const an = a + s - Math.sign(a1 === a ? 1 : -1) * k * 0.14,
          d = rumo(an),
          m = v3.add(c, v3.mul(d, comp * 0.6));
        m[1] = c[1] + y;
        cn.add(
          cn.prof(m),
          (g) => {
            g.save();
            if (k) g.globalAlpha = 0.24;
            cn.tubo([c[0] + d[0] * 0.5, c[1] + y, c[2] + d[2] * 0.5], [c[0] + d[0] * comp, c[1] + y, c[2] + d[2] * comp], r, cor, {
              cor2: '#fff6ff',
              n: 9,
            });
            g.restore();
          },
          0.2 - k * 0.05,
        );
      }
}
export function palmeira(cn, p, e, t, s = 0) {
  cn.add(cn.prof(p), (g) => {
    const q = cn.p(p);
    if (!q) return;
    const k = (q[2] * e) / 100,
      n = (c) => cn.neb(c, q[3]),
      v = Math.sin(t * 1.6 + s) * 6;
    g.save();
    g.translate(q[0], q[1]);
    g.scale(k, k);
    const lw = cn.larg(q[3], 1) / k;
    peca(
      g,
      suave([
        [-15, 4, 1],
        [-10, -70],
        [6 + v * 0.4, -170, 1],
        [22 + v * 0.4, -168, 1],
        [8, -70],
        [15, 4, 1],
      ]),
      { cor: n('#c98a4a'), som: n('#8a5a4a'), luz: [-6, 0], lw },
    );
    for (const a of [-2.9, -2.3, -1.65, -0.95, -0.35, 0.2]) {
      const L = 118,
        cx = 14 + v * 0.4,
        cy = -172,
        ax = Math.cos(a),
        ay = Math.sin(a);
      peca(
        g,
        suave([
          [cx, cy, 1],
          [cx + ax * L * 0.5 - ay * 20, cy + ay * L * 0.5 - 20],
          [cx + ax * L + v, cy + ay * L + 34, 1],
          [cx + ax * L * 0.55 + ay * 6, cy + ay * L * 0.5 + 12],
        ]),
        { cor: n('#4fcf5a'), som: n('#1f8a5a'), luz: [-4, -7], lw },
      );
    }
    for (const [a, b] of [
      [4, -164],
      [20, -160],
    ])
      peca(g, circ(a + v * 0.4, b, 11), { cor: n('#8a4a2a'), som: n('#5a2a2a'), luz: [-3, -3], lw });
    g.restore();
  });
}

// ------------------------------------------------------------------ lama rosa
/** superfície da lama vista de lado/da câmera: enche a tela de y para baixo (2D) com ondas e bolhas */
export function lama2D(g, y, t, { amp = 16, cor = '#ff4fb0', topo = '#ff9ad6', fundo = '#c21f8c', n = 16, x0 = -80, x1 = W + 80 } = {}) {
  const S = (x, k = 1, f = 0) => y + Math.sin(x * 0.006 + t * 2.4 + f) * amp * k + Math.sin(x * 0.017 - t * 3.1 + f) * amp * 0.45 * k,
    p = [];
  for (let i = 0; i <= 40; i++) {
    const x = lerp(x0, x1, i / 40);
    p.push([x, S(x)]);
  }
  const c = suave([...p, [x1, H + 200, 1], [x0, H + 200, 1]].map((q, i) => (i === 0 || i === 40 ? [q[0], q[1], 1] : q)));
  g.lineWidth = 12;
  g.strokeStyle = TINTA;
  g.lineJoin = 'round';
  g.stroke(c);
  g.fillStyle = grad(g, 0, y - 20, 0, y + 620, [
    [0, cor],
    [1, fundo],
  ]);
  g.fill(c);
  g.save();
  g.clip(c);
  g.fillStyle = topo;
  const q2 = [];
  for (let i = 0; i <= 40; i++) {
    const x = lerp(x0, x1, i / 40);
    q2.push([x, S(x) + 4]);
  }
  for (let i = 40; i >= 0; i--) {
    const x = lerp(x0, x1, i / 40);
    q2.push([x, S(x) + 26 + 16 * Math.sin(x * 0.011 + t * 1.7)]);
  }
  g.fill(suave(q2));
  for (let i = 0; i < n; i++) {
    const u = (hash(i) + t * (0.12 + hash(i + 9) * 0.2)) % 1,
      x = lerp(x0, x1, hash(i + 40)),
      yy = y + 560 * (1 - u) + 30,
      r = (12 + hash(i + 3) * 34) * (0.4 + 0.6 * u);
    g.globalAlpha = 0.6;
    g.fillStyle = topo;
    g.beginPath();
    g.arc(x, yy, r, 0, TAU);
    g.fill();
    g.globalAlpha = 0.9;
    g.fillStyle = '#ffd6f0';
    g.beginPath();
    g.ellipse(x - r * 0.36, yy - r * 0.4, r * 0.26, r * 0.16, -0.7, 0, TAU);
    g.fill();
  }
  g.globalAlpha = 1;
  g.restore();
  // bolhas estourando na superfície
  for (let i = 0; i < 9; i++) {
    const u = (hash(i + 70) + t * 0.55) % 1,
      x = lerp(x0, x1, hash(i + 90 + Math.floor(hash(i + 70) + t * 0.55) * 13)),
      r = (20 + hash(i + 5) * 30) * smooth(u / 0.7);
    if (u < 0.75) peca(g, circ(x, S(x) + 4 - r * 0.45, r), { cor, som: fundo, luz: [-r * 0.2, -r * 0.24], lw: 6 });
    else
      for (let j = 0; j < 5; j++) {
        const a = -Math.PI * (0.15 + j * 0.175),
          d = r * (0.6 + (u - 0.75) * 6);
        g.fillStyle = cor;
        g.beginPath();
        g.arc(x + Math.cos(a) * d, S(x) + Math.sin(a) * d + (u - 0.75) ** 2 * 900, 7 * (1 - (u - 0.75) * 3), 0, TAU);
        g.fill();
      }
  }
}
/** respingo de lama: k 0..1 */
export function respingo(g, x, y, k, { r = 260, n = 18, cor = '#ff4fb0', som = '#c21f8c', sem = 1 } = {}) {
  if (k <= 0 || k >= 1) return;
  for (let i = 0; i < n; i++) {
    const a = -Math.PI * (0.08 + 0.84 * ((i + hash(i + sem)) / n)),
      v = r * (1.2 + hash(i * 3 + sem) * 1.9),
      px = x + Math.cos(a) * v * k,
      py = y + Math.sin(a) * v * k * 1.6 + 1700 * k * k,
      q = (10 + hash(i * 5 + sem) * 26) * (1 - k * 0.5),
      d = Math.atan2(Math.sin(a) * v * 1.6 + 3400 * k, Math.cos(a) * v);
    const c = new Path2D();
    capsula(c, [px, py, q], [px - Math.cos(d) * q * 2.2, py - Math.sin(d) * q * 2.2, q * 0.35]);
    peca(g, c, { cor, som, luz: [-q * 0.3, -q * 0.35], lw: 5 });
  }
}

// ------------------------------------------------------------------ placar de chances, cartelas e carimbo
const icone = (vivo) =>
  fixo('ico_dani_' + vivo, 190, 210, (q) => {
    cabecaSolta(q, vivo ? { boca: 'sorriso' } : ROSTO.tonto, {
      x: 95,
      y: 128,
      s: 1.18,
      yaw: 0.12,
      lw: 2.8,
      tom: vivo ? null : (c) => mc(c, '#6a6488', 0.72),
    });
  });
/** n = chances que restam; perdeu = 0..1 anima a perda da (n+1)ª; entra(i) = 0..1 */
export function chances(g, n, t, { perdeu = 1, entra = null, x = 100, y = 192, esc = 1, central = false } = {}) {
  const w = 112 * esc,
    x0 = central ? (central === true ? W / 2 : central) - 2 * w : x;
  for (let i = 0; i < 5; i++) {
    const e = entra ? entra(i) : 1;
    if (e <= 0.01) continue;
    const morto = i > n || (i === n && perdeu > 0),
      k = i === n ? clamp(perdeu) : morto ? 1 : 0,
      px = x0 + i * w,
      bate = morto ? 0 : Math.abs(Math.sin(t * Math.PI * 2.5)) ** 6 * 5,
      tre = i === n && perdeu < 1 && perdeu > 0 ? Math.sin(perdeu * 70) * 13 * (1 - perdeu) : 0,
      s = e * esc * (0.62 + (i === n && perdeu > 0 && perdeu < 1 ? 0.5 * Math.sin(perdeu * Math.PI) : 0));
    g.save();
    g.translate(px + tre, y - bate);
    g.scale(s, s);
    g.fillStyle = morto ? '#4a3f66' : ['#ff5aae', '#ffd23c', '#34d0f5', '#9b5cff', '#5bd94c'][i];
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
    g.drawImage(icone(!morto), -95, -122);
    if (morto) {
      const c = E.outBack(clamp(k * 3 - 0.4));
      if (c > 0) {
        g.save();
        g.scale(c, c);
        for (const d of [-1, 1])
          linha(
            g,
            [
              [-58 * d, -58],
              [58 * d, 58],
            ],
            40,
            TINTA,
          );
        for (const d of [-1, 1])
          linha(
            g,
            [
              [-58 * d, -58],
              [58 * d, 58],
            ],
            24,
            '#ff2a4a',
          );
        g.restore();
      }
    }
    g.restore();
  }
}
/** cartela da fase: pílula com número da chance e nome do lugar */
export function cartelaFase(g, t, n, nome, { cor = '#ff5aae', dur = 1.7, y = 860 } = {}) {
  if (t < 0 || t > dur) return;
  const e = E.outBack(clamp(t * 3.4)),
    s = E.inQuad(clamp((t - dur + 0.22) / 0.22)),
    dx = lerp(-900, 0, e) - s * 1100;
  g.save();
  g.translate(dx, 0);
  g.rotate(-0.025);
  g.font = '74px Titan';
  const w = g.measureText(nome).width;
  g.fillStyle = TINTA;
  g.fill(
    arred(
      [
        [92, y - 62],
        [92 + 330 + w + 96, y - 62],
        [92 + 330 + w + 96, y + 66],
        [92, y + 66],
      ],
      64,
    ),
  );
  g.fillStyle = '#fff';
  g.fill(
    arred(
      [
        [100, y - 54],
        [100 + 314 + w + 96, y - 54],
        [100 + 314 + w + 96, y + 58],
        [100, y + 58],
      ],
      56,
    ),
  );
  g.fillStyle = cor;
  g.fill(
    arred(
      [
        [108, y - 46],
        [386, y - 46],
        [386, y + 50],
        [108, y + 50],
      ],
      48,
    ),
  );
  letreiro(g, n, 247, y + 5, { fonte: 'Titan', tam: 50, cor: '#fff', bordas: [[6, sombraDe(cor, 0.6)]] });
  letreiro(g, nome, 420, y + 4, { fonte: 'Titan', tam: 74, cor: '#3a1a7c', alinh: 'left' });
  g.restore();
}
/** carimbo gigante (ELIMINADO!) */
export function carimbo(g, t, s, { cor = ['#ff8aa0', '#ff1f3c'], ang = -0.09, x = W / 2, y = 560, tam = 250, borda = '#5a0018', raio = 1050 } = {}) {
  if (t < 0) return;
  const e = t < 0.13 ? lerp(3.4, 0.94, E.inQuad(t / 0.13)) : 1 + 0.06 * Math.exp(-(t - 0.13) * 14) * Math.cos((t - 0.13) * 60),
    tr = t > 0.1 ? 22 * Math.exp(-(t - 0.1) * 11) : 0,
    dx = Math.sin(t * 90) * tr,
    dy = Math.cos(t * 77) * tr;
  if (t > 0.1)
    estrelaImpacto(g, x, y, raio, Math.min(0.54, (t - 0.1) * 2.6), { sem: 4, n: 17, cores: ['#fff', '#ffe95a', '#ff5a8c'], lw: 10, ang: t * 0.12 });
  letreiro(g, s, x + dx, y + dy, {
    fonte: 'Titan',
    tam,
    ang,
    esc: e,
    alfa: clamp(t * 14),
    grad: [
      [0, cor[0]],
      [1, cor[1]],
    ],
    bordas: [
      [30, TINTA],
      [19, '#ffffff'],
      [8, borda],
    ],
    fundo: { dx: 0, dy: 20, cor: TINTA, n: 4 },
  });
}
/** contagem 3, 2, 1, JÁ! */
export function contagem(g, u, s, { cor = ['#fff3a0', '#ffb81c'], x = W / 2, y = 470, k = 1 } = {}) {
  const e = E.outBack2(clamp(u * 5)),
    sai = clamp((u - 0.28) / 0.12);
  letreiro(g, s, x, y, {
    fonte: 'Titan',
    tam: (s.length > 1 ? 380 : 460) * k,
    esc: e * (1 + sai * 0.7),
    alfa: 1 - sai,
    ang: -0.05,
    grad: [
      [0, cor[0]],
      [1, cor[1]],
    ],
    bordas: [
      [32, TINTA],
      [20, '#fff'],
      [9, '#e0208a'],
    ],
    fundo: { dx: 0, dy: 24, cor: TINTA, n: 4 },
  });
}
/** texto de trailer entrando no impacto */
export function frase(g, t, s, { x = W / 2, y = 540, tam = 120, dur = 1.6, cor = '#fff', fonte = 'Titan', borda = '#3a1a8c', ang = 0 } = {}) {
  if (t < 0 || t > dur) return;
  const e = 1 + 0.7 * (1 - E.outExpo(clamp(t * 4))),
    a = clamp(t * 12) * clamp((dur - t) * 8);
  letreiro(g, s, x, y, {
    fonte,
    tam,
    esc: e * (1 + t * 0.03),
    alfa: a,
    ang,
    cor,
    bordas: [
      [20, TINTA],
      [10, borda],
    ],
    fundo: { dx: 0, dy: 12, cor: TINTA, n: 3 },
  });
}
/** painel de telão */
export const telao = (nome, w, h, f) => fixo('telao_' + nome, w, h, f);
