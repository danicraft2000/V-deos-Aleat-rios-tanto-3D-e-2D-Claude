// Cachorro branco: a forma poderosa do DANICRAFT2000.
// A cabeça foi traçada ponto a ponto por cima do desenho original (coordenadas em pixels da folha, vira para os dois lados).
import { Path2D, TAU, TINTA, lerp, cascoSuave, suave, amostrar, pincel, misturar, sombraDe, K, E, m3, v3, multi } from './nucleo.js';
import { Vista, ik, cadeia, capsula, peca, linha, membro, anel, mao } from './boneco.js';
import { caudaCachecol, COR } from './danicraft.js';

const U = 0.129,
  OX = 1040,
  OY = 700;
const B = '#ffffff',
  SOM = '#b9b6de';

export const ROSTO_C = {
  calmo: { bravo: 0, boca: 'sorriso' },
  feliz: { bravo: 0, boca: 'aberta', abre: 1 },
  bravo: { bravo: 1, boca: 'brava' },
  rosnar: { bravo: 1, boca: 'rosnar' },
  uivo: { bravo: 0, boca: 'uivo', olho: 'fechado' },
  grito: { bravo: 1, boca: 'aberta', abre: 1 },
  susto: { bravo: 0, boca: 'sorriso', pup: 0.6 },
};

const CRANIO = [
  [585, 758],
  [600, 820],
  [634, 905],
  [702, 1003],
  [800, 1098],
  [905, 1158],
  [1000, 1186],
  [1110, 1194],
  [1210, 1184],
  [1310, 1156],
  [1398, 1110, 1],
  [1443, 1100, 1],
  [1495, 1055],
  [1540, 1000],
  [1572, 940],
  [1580, 893],
  [1562, 845],
  [1520, 806],
  [1465, 793],
  [1415, 803, 1],
  [1426, 700],
  [1429, 600],
  [1420, 520],
  [1395, 430],
  [1350, 345],
  [1285, 278],
  [1205, 235],
  [1120, 212],
  [1040, 206],
  [950, 214],
  [866, 241, 1],
  [893, 203, 1],
  [845, 211],
  [760, 246],
  [690, 312],
  [640, 381, 1],
  [598, 480],
  [578, 600],
  [578, 700],
];
const ORELHA_P = [
  [712, 411],
  [640, 381],
  [585, 360],
  [533, 345],
  [470, 388],
  [410, 462],
  [384, 535],
  [377, 604, 1],
  [404, 556, 1],
  [405, 625],
  [421, 712],
  [462, 816, 1],
  [585, 758],
  [662, 714],
];
const ORELHA_L = [
  [1205, 238, 1],
  [1290, 188],
  [1355, 171],
  [1420, 205],
  [1500, 305],
  [1560, 420],
  [1594, 549, 1],
  [1415, 526, 1],
];

/**
 * Cabeça. op = {x, y, s, dir (1 direita, -1 esquerda), roll, gx, gy (virada fina), luz, tom, orelha (balanço)}
 */
export function cabecaCao(g, r, op = {}) {
  const { x = 0, y = 0, s = 1, dir = 1, roll = 0, gx = 0, gy = 0, luz = [-0.62, -0.78], tom = null, orelha = 0, est = 1 } = op;
  const f = tom ?? ((c) => c),
    lw = op.lw ?? 2.4,
    tinta = op.tinta ?? TINTA;
  g.save();
  g.translate(x, y);
  g.rotate(roll);
  g.scale((s * dir) / Math.sqrt(est), s * est);
  const L = [luz[0] * dir, luz[1]];
  // profundidade: cada parte desliza um pouco com a virada
  const q = (px, py, z = 0) => [(px - OX) * U + gx * z, (py - OY) * U + gy * z];
  const P = (l, z = 0, k = 1 / 6, fe = true) =>
    suave(
      l.map((p) => {
        const a = q(p[0], p[1], z);
        return p[2] ? [a[0], a[1], 1] : a;
      }),
      fe,
      k,
    );
  const giraO = (l, cx, cy, a) =>
    l.map((p) => {
      const c = Math.cos(a),
        e = Math.sin(a),
        dx = p[0] - cx,
        dy = p[1] - cy;
      return p[2] ? [cx + dx * c - dy * e, cy + dx * e + dy * c, 1] : [cx + dx * c - dy * e, cy + dx * e + dy * c];
    });
  const cor = f(op.cor ?? B),
    som = f(op.som ?? SOM),
    oc = { cor, som, luz: [L[0] * 7, L[1] * 6], lw, tinta };
  // orelha de lá
  peca(g, P(giraO(ORELHA_L, 1300, 300, -orelha * 0.7), -5), { ...oc, luz: [L[0] * 3, L[1] * 5] });
  // crânio + focinho
  const cr = P(CRANIO, 0);
  peca(g, cr, { ...oc, luz: [L[0] * 12, L[1] * 9] });
  g.fillStyle = tinta;
  g.fill(pincel([q(866, 241), q(800, 276), q(738, 320)], lw * 1.3, 10, (u) => 1 - u * 0.95));
  g.fill(pincel([q(1398, 1110), q(1478, 1042), q(1522, 982)], lw * 1.3, 10, (u) => 1 - u * 0.95));
  // olhos
  const elip = (cx, cy, rx, ry, rot, z) => {
    const c = new Path2D(),
      a = q(cx, cy, z);
    c.ellipse(a[0], a[1], rx * U, ry * U, rot, 0, TAU);
    return c;
  };
  const bravo = r.bravo ?? 0,
    pup = r.pup ?? 1,
    px = r.px ?? 0,
    py = r.py ?? 0;
  const olho = (cx, cy, rx, ry, rot, z, palp, bx, by, brx, bry, hx, hy) => {
    const c = elip(cx, cy, rx, ry, rot, z);
    g.fillStyle = f('#ffffff');
    g.fill(c);
    g.save();
    g.clip(c);
    if (r.olho !== 'fechado') {
      g.fillStyle = f(op.corOlho ?? '#0b0710');
      g.fill(elip(bx + px * 34, by + py * 60, brx * pup, bry * pup, -0.17, z + 1));
      g.fillStyle = '#fff';
      g.fill(elip(hx + px * 34, hy + py * 60, 18 * pup, 21 * pup, 0, z + 1));
    }
    if (bravo > 0) {
      // pálpebra de bravo
      const p = palp.map((a) => q(a[0], lerp(a[1] - 230, a[1], bravo), z));
      g.beginPath();
      g.moveTo(p[0][0], p[0][1]);
      g.lineTo(p[1][0], p[1][1]);
      g.lineTo(p[2][0], p[2][1]);
      const t = q(palp[2][0], 200, z),
        u = q(palp[0][0], 200, z);
      g.lineTo(t[0], t[1]);
      g.lineTo(u[0], u[1]);
      g.closePath();
      g.fillStyle = cor;
      g.fill();
    }
    g.restore();
    if (r.olho === 'fechado') {
      g.fillStyle = cor;
      g.fill(c);
      const a = q(cx - rx * 0.8, cy + 60, z),
        m = q(cx, cy + 190, z),
        b = q(cx + rx * 0.8, cy + 60, z);
      g.fillStyle = tinta;
      g.fill(pincel([a, m, b], lw * 1.5));
      return;
    }
    g.lineWidth = lw * 0.75;
    g.strokeStyle = tinta;
    if (bravo > 0.5) {
      // contorno só abaixo da pálpebra
      g.save();
      g.beginPath();
      const p = palp.map((a) => q(a[0], a[1], z)),
        e0 = q(palp[0][0] + (palp[0][0] > palp[2][0] ? 300 : -300), palp[0][1], z),
        e2 = q(palp[2][0] + (palp[0][0] > palp[2][0] ? -300 : 300), palp[2][1], z);
      g.moveTo(e0[0], e0[1]);
      p.forEach((a) => g.lineTo(a[0], a[1]));
      g.lineTo(e2[0], e2[1]);
      g.lineTo(e2[0], 90);
      g.lineTo(e0[0], 90);
      g.closePath();
      g.clip();
      g.stroke(c);
      g.restore();
    } else g.stroke(c);
  };
  olho(
    1234,
    600,
    138,
    222,
    -0.2,
    3,
    [
      [1162, 548],
      [1235, 440],
      [1330, 350],
    ],
    1232,
    674,
    48,
    95,
    1215,
    612,
  );
  olho(
    1020,
    653,
    148,
    240,
    -0.23,
    5,
    [
      [1172, 550],
      [1006, 520],
      [835, 486],
    ],
    1108,
    697,
    48,
    95,
    1088,
    640,
  );
  g.fillStyle = tinta;
  if (bravo > 0.5) {
    g.fill(
      pincel(
        [q(1160, 556, 5), q(1188, 484, 4), q(1250, 414, 3), q(1318, 354, 3)],
        lw * 2.1,
        14,
        (u) => 0.55 + 0.6 * Math.sin(Math.PI * Math.min(1, u * 1.05)) ** 0.7 * (1 - u * 0.5),
      ),
    );
    g.fill(
      pincel(
        [q(1160, 556, 5), q(1085, 526, 5), q(1000, 514, 5), q(838, 482, 5)],
        lw * 2.3,
        14,
        (u) => 0.55 + 0.6 * Math.sin(Math.PI * Math.min(1, u * 1.05)) ** 0.7 * (1 - u * 0.5),
      ),
    );
    g.fill(pincel([q(1140, 540, 5), q(1122, 500, 5), q(1128, 462, 5)], lw * 1.1));
  } else {
    const sb = (r.sob ?? 0) * -40;
    g.fill(pincel([q(826, 470 + sb, 5), q(848, 395 + sb, 5), q(900, 353 + sb, 5), q(980, 350 + sb, 5)], lw * 1.35));
    g.fill(pincel([q(1108, 323 + sb, 3), q(1160, 291 + sb, 3), q(1225, 300 + sb, 3), q(1293, 363 + sb, 3)], lw * 1.35));
  }
  // nariz
  const nz = 9;
  g.fillStyle = f('#0b0710');
  g.fill(elip(1270, 915, 160, 98, -0.14, nz));
  g.fillStyle = f('#ffffff');
  g.fill(elip(1268, 873, 117, 47, -0.17, nz));
  if (op.tinta && op.tinta !== TINTA) {
    g.lineWidth = lw * 0.6;
    g.strokeStyle = tinta;
    g.stroke(elip(1270, 915, 160, 98, -0.14, nz));
  }
  // boca
  const b = r.boca,
    ab = r.abre ?? 1,
    bz = 6;
  if (b === 'sorriso') {
    g.fillStyle = tinta;
    g.fill(pincel([q(868, 935, bz), q(868, 1012, bz), q(925, 1078, bz), q(1000, 1094, bz), q(1082, 1078, bz)], lw * 1.3));
  } else if (b === 'brava') {
    g.fillStyle = tinta;
    g.fill(pincel([q(1078, 1102, bz), q(1040, 990, bz), q(945, 912, bz), q(824, 914, bz)], lw * 1.5));
  } else if (b === 'aberta' || b === 'uivo') {
    const dy = (v) => 960 + (v - 960) * lerp(0.35, 1.05, ab);
    const c =
      b === 'uivo'
        ? elip(1000, 1085, 78, 100 * ab, 0.2, bz)
        : P(
            [
              [1090, 963, 1],
              [1028, 989],
              [945, 965],
              [872, 905],
              [812, 830, 1],
              [796, 912],
              [802, dy(1009)],
              [890, dy(1097)],
              [1000, dy(1152)],
              [1077, dy(1119)],
              [1101, dy(1031)],
            ],
            bz,
          );
    g.fillStyle = '#4e1417';
    g.fill(c);
    g.save();
    g.clip(c);
    if (b === 'aberta') {
      // língua de coração do desenho
      const k = lerp(0.35, 1.05, ab),
        h = P(
          [
            [906, dy(1102), 1],
            [930, dy(1050)],
            [936, dy(1012)],
            [912, dy(990)],
            [884, dy(1009), 1],
            [868, dy(968)],
            [836, dy(962)],
            [806, dy(985)],
            [800, dy(1040)],
            [860, dy(1085)],
          ],
          bz,
        );
      void k;
      g.fillStyle = '#ff1313';
      g.fill(h);
      g.lineWidth = lw * 0.9;
      g.strokeStyle = tinta;
      g.stroke(h);
      if (bravo > 0.5) {
        g.fillStyle = '#fff';
        for (const [a, w] of [
          [1050, 34],
          [850, 30],
        ]) {
          const p0 = q(a - w, 900, bz),
            p1 = q(a + w, 900, bz),
            p2 = q(a, 1040, bz);
          void p0;
          void p1;
          void p2;
        }
        for (const [x0, y0, x1, y1, x2, y2] of [
          [1086, 960, 1020, 985, 1058, 1040],
          [890, 920, 836, 860, 850, 950],
        ]) {
          const a0 = q(x0, y0, bz),
            a1 = q(x1, y1, bz),
            a2 = q(x2, y2, bz);
          g.beginPath();
          g.moveTo(a0[0], a0[1]);
          g.lineTo(a1[0], a1[1]);
          g.lineTo(a2[0], a2[1]);
          g.closePath();
          g.fill();
          g.lineWidth = lw * 0.6;
          g.stroke();
        }
      }
    } else {
      g.fillStyle = '#ff4a4a';
      g.fill(elip(1000, 1160, 60, 50, 0.2, bz));
    }
    g.restore();
    g.lineWidth = lw * 1.05;
    g.strokeStyle = tinta;
    g.lineJoin = 'round';
    g.stroke(c);
  } else if (b === 'rosnar') {
    const c = P(
      [
        [1096, 975, 1],
        [1030, 990],
        [945, 958],
        [870, 900],
        [806, 868, 1],
        [800, 950],
        [850, 1030],
        [945, 1085],
        [1040, 1092],
        [1100, 1062, 1],
      ],
      bz,
    );
    g.fillStyle = f('#ffffff');
    g.fill(c);
    g.lineWidth = lw * 1.15;
    g.strokeStyle = tinta;
    g.lineJoin = 'round';
    g.stroke(c);
    linha(
      g,
      [
        q(1098, 1020, bz),
        q(1062, 1052, bz),
        q(1030, 1022, bz),
        q(990, 1048, bz),
        q(955, 1005, bz),
        q(918, 1022, bz),
        q(890, 968, bz),
        q(856, 975, bz),
        q(838, 925, bz),
        q(804, 914, bz),
      ],
      lw * 0.95,
      tinta,
    );
  }
  // orelha de cá: preenche por cima e traça só por fora
  const op3 = giraO(ORELHA_P, 640, 560, orelha);
  const or = P(op3, -3, 1 / 6, false);
  const orF = new Path2D(or);
  orF.closePath();
  // sombra só na ponta de baixo; a emenda com a cabeça fica limpa
  g.fillStyle = cor;
  g.fill(orF);
  g.save();
  g.clip(orF);
  {
    const e0 = q(op3[0][0] - 60, op3[0][1], -3),
      e1 = q(op3[op3.length - 1][0] - 60, op3[op3.length - 1][1], -3);
    g.beginPath();
    g.moveTo(e0[0], e0[1] - 60);
    g.lineTo(e0[0], e0[1]);
    g.lineTo(e1[0], e1[1]);
    g.lineTo(e1[0] - 6, e1[1] + 60);
    g.lineTo(-200, e1[1] + 60);
    g.lineTo(-200, e0[1] - 60);
    g.closePath();
    g.clip();
    const m = new Path2D();
    m.rect(-900, -900, 1800, 1800);
    m.addPath(orF, { a: 1, b: 0, c: 0, d: 1, e: 0, f: L[1] * 8 });
    g.fillStyle = som;
    g.fill(m, 'evenodd');
  }
  g.restore();
  g.save();
  g.lineWidth = lw * 1.5;
  g.strokeStyle = tinta;
  g.lineCap = 'round';
  g.lineJoin = 'round';
  const nm = op3.length;
  const miolo = suave(
    op3.slice(1, nm - 1).map((p) => {
      const a = q(p[0], p[1], -3);
      return p[2] ? [a[0], a[1], 1] : a;
    }),
    false,
  );
  g.stroke(miolo);
  g.fillStyle = tinta;
  const A = (i) => q(op3[i][0], op3[i][1], -3);
  g.fill(pincel([A(1), [(A(0)[0] + A(1)[0]) / 2, (A(0)[1] + A(1)[1]) / 2], A(0)], lw * 1.5, 8, (u) => 1 - u * 0.95));
  g.fill(pincel([A(nm - 2), [(A(nm - 2)[0] + A(nm - 1)[0]) / 2, (A(nm - 2)[1] + A(nm - 1)[1]) / 2], A(nm - 1)], lw * 1.5, 8, (u) => 1 - u * 0.95));
  const fr = giraO(
    [
      [404, 556],
      [424, 500],
      [464, 438],
    ],
    640,
    560,
    orelha,
  ).map((p) => q(p[0], p[1], -3));
  g.fill(pincel(fr, lw * 1.3, 8, (u) => 1 - u * 0.95));
  g.restore();
  g.restore();
}

export function rabo(g, x, y, e, ang, dir, o) {
  g.save();
  g.translate(x, y);
  g.scale(dir * e, e);
  g.rotate(ang);
  const c = suave(
    [
      [4, 6, 1],
      [-6, 8],
      [-14, 2],
      [-17, -10],
      [-15, -20, 1],
      [-9, -9, 1],
      [-12, -20],
      [-9, -31],
      [-2, -37, 1],
      [1, -26],
      [6, -15, 1],
    ].map((p) => [p[0] * 1.35, p[1] * 1.35, p[2]]),
  );
  peca(g, c, { ...o, luz: [o.luz[0] * dir, o.luz[1]] });
  g.restore();
}

export const BASE_C = {
  raiz: [0, -82, 0],
  peito: { incl: 0, lado: 0, giro: 0, est: 1 },
  cab: { roll: 0, gx: 0, gy: 0, x: 0, y: 0 },
  dir: 1,
  bE: [-20, 58, 6],
  bD: [20, 58, 6],
  cotE: [-1, 0, -0.6],
  cotD: [1, 0, -0.6],
  pE: [-15, -16, 0],
  pD: [15, -16, 0],
  peE: [-1.0, 0],
  peD: [1.0, 0],
  joE: [-0.3, 0, 1],
  joD: [0.3, 0, 1],
  maoE: 'aberta',
  maoD: 'aberta',
  angE: 0,
  angD: 0,
  rabo: 0,
  orelha: 0,
  rosto: { bravo: 0, boca: 'sorriso', abre: 1, pup: 1 },
  cauda: { ang: Math.PI / 2, onda: 0.1, fase: 0, comp: 1 },
};
export const poseC = (...ps) =>
  ps.reduce((a, b) => {
    const o = { ...a };
    for (const k in b) o[k] = b[k] && typeof b[k] === 'object' && !Array.isArray(b[k]) && a[k] ? { ...a[k], ...b[k] } : b[k];
    return o;
  }, BASE_C);
export const entreC = (a, b, k) => misturar(a, b, k);

function pata(V, tor, ang, k = 1) {
  const M = multi(m3.ry(ang[0]), m3.rx(-ang[1])),
    pts = [];
  for (const [z, w, h] of [
    [-14, 9, 16],
    [-8, 15, 24],
    [2, 18, 31],
    [14, 20, 35],
    [27, 20, 35],
    [39, 17, 29],
    [48, 12, 19],
    [53, 6, 9],
  ])
    for (const [x, y] of [
      [-w, 16],
      [w, 16],
      [-w, 16 - h * 0.45],
      [w, 16 - h * 0.45],
      [-w * 0.72, 16 - h * 0.84],
      [w * 0.72, 16 - h * 0.84],
      [0, 16 - h],
    ])
      pts.push(V.p(v3.add(tor, m3.ap(M, [x * k, 16 + (y - 16) * k, z * k]))));
  return cascoSuave(pts, 26);
}

/** em pé, com esqueleto 3D (mesma ideia do DANICRAFT) */
export function cachorro(g, P, op = {}) {
  const { x = 0, y = 0, s = 1, yaw = 0.4, pitch = 0, roll = 0, persp = 1100, piv = [0, -130, 0], luz = [-0.62, -0.78], tom = null, relogio = 0 } = op;
  const f = tom ?? ((c) => c),
    lw = op.lw ?? 2.5,
    tinta = op.tinta ?? TINTA;
  const o = { f, s: (c, k) => f(sombraDe(c, k)), L: luz, lw, tinta };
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
  const oc = { cor: f(op.cor ?? B), som: f(op.som ?? SOM), lw, tinta };
  const est = P.peito.est ?? 1,
    Mp = multi(m3.ry(P.peito.giro), m3.rx(P.peito.incl), m3.rz(P.peito.lado)),
    A = P.raiz;
  const N = v3.add(A, m3.ap(Mp, [0, -70 * est, 0]));
  const tr = [];
  const k0 = 1 / Math.sqrt(est);
  for (const [u, r] of amostrar(
    [
      [0, 13],
      [0.18, 17.5],
      [0.45, 18.5],
      [0.75, 16],
      [1, 12.5],
    ],
    12,
  ))
    tr.push(...anel(V, V.v(v3.lerp(A, N, u)), m3.ap(V.R, [r * k0, 0, 0]), m3.ap(V.R, m3.ap(Mp, [0, 0, r * 0.85 * k0])), 14, 2));
  const omb = [-1, 1].map((k) => v3.add(A, m3.ap(Mp, [k * 14, -62 * est, 0])));
  const bracos = [0, 1].map((i) => {
    const h = i ? P.bD : P.bE,
      S = V.v(omb[i]),
      H = Array.isArray(h) ? V.v(v3.add(omb[i], m3.ap(Mp, h))) : h.tela ? [h.tela[0], h.tela[1], h.z ?? 20] : V.v(h.corpo);
    const J = ik(S, H, 34, 34, m3.ap(V.R, m3.ap(Mp, i ? P.cotD : P.cotE)));
    return { i, S, J, H, z: (J[2] + H[2] * 1.5) / 2.5 };
  });
  const desBraco = (b) => {
    const h = V.t(b.H),
      e2 = V.t(b.J),
      ang = Math.atan2(h[1] - e2[1], h[0] - e2[0]) + ((b.i ? P.angD : P.angE) ?? 0),
      oh = { ...oc, luz: [luz[0] * 4, luz[1] * 4], lw: lw * h[2] };
    const m = () => peca(g, cadeia(membro(V, b.S, b.J, b.H, 8.2, 8, 7.6)), { ...oc, luz: [luz[0] * 5, luz[1] * 4] }),
      hh = () => mao(g, b.i ? P.maoD : P.maoE, h[0], h[1], ang, h[2] * 0.98 * (P.maoEsc ?? 1), b.i ? -1 : 1, oh);
    if (b.H[2] > b.J[2] + 22) {
      m();
      hh();
    } else {
      hh();
      m();
    }
    if (b.i && !op.semRelogio) {
      // o relógio continua no pulso
      const a = V.t(v3.lerp(b.J, b.H, 0.8)),
        d = V.t(v3.lerp(b.J, b.H, 0.98)),
        c = new Path2D();
      capsula(c, [a[0], a[1], 8.8 * a[2]], [d[0], d[1], 8.8 * d[2]]);
      peca(g, c, { cor: f('#2a2740'), som: f('#15132a'), luz: [luz[0] * 3, luz[1] * 3], lw, tinta });
      const m2 = [(a[0] + d[0]) / 2, (a[1] + d[1]) / 2],
        e = a[2];
      if (relogio) {
        g.save();
        g.globalCompositeOperation = 'lighter';
        const gr = g.createRadialGradient(m2[0], m2[1], 0, m2[0], m2[1], 44 * e);
        gr.addColorStop(0, `rgba(120,255,255,${0.8 * relogio})`);
        gr.addColorStop(1, 'rgba(0,120,255,0)');
        g.fillStyle = gr;
        g.fillRect(m2[0] - 50, m2[1] - 50, 100, 100);
        g.restore();
      }
      for (const [r, c2] of [
        [9.4, tinta],
        [7.8, f('#ffd23c')],
        [5.6, '#c9ffff'],
      ]) {
        g.fillStyle = c2;
        g.beginPath();
        g.arc(m2[0], m2[1], r * e, 0, TAU);
        g.fill();
      }
    }
  };
  const perna = (i) => {
    const T = i ? P.pD : P.pE,
      an = i ? P.peD : P.peE,
      Q = V.v(v3.add(A, [i ? 8 : -8, 0, 0])),
      J = ik(Q, V.v(T), 34, 34, m3.ap(V.R, i ? P.joD : P.joE));
    peca(g, pata(V, T, an, P.pataEsc ?? 0.86), { ...oc, luz: [luz[0] * 7, luz[1] * 9] });
    peca(g, cadeia(membro(V, Q, J, V.v(T), 8, 7.4, 7.4)), { ...oc, luz: [luz[0] * 5, luz[1] * 3] });
  };
  const zt = V.v(v3.lerp(A, N, 0.6))[2],
    dir = P.dir ?? 1;
  const r0 = V.p(v3.add(A, [-dir * 3, -10, -16]));
  const raboAtras = V.v(v3.add(A, [0, -10, -16]))[2] < zt;
  const desRabo = () =>
    (P.raboEsc ?? 1) > 0.02 && rabo(g, r0[0] - dir * 6, r0[1], r0[2] * (P.raboEsc ?? 1), P.rabo, dir, { ...oc, luz: [luz[0] * 4, luz[1] * 4] });
  if (raboAtras) desRabo();
  bracos
    .filter((b) => b.z < zt - 2)
    .sort((a, b) => a.z - b.z)
    .forEach(desBraco);
  [0, 1].sort((a, b) => V.v(a ? P.pD : P.pE)[2] - V.v(b ? P.pD : P.pE)[2]).forEach(perna);
  peca(g, cascoSuave(tr, 34), { ...oc, luz: [luz[0] * 8, luz[1] * 5] });
  if (!raboAtras) desRabo();
  const n2 = V.p(N);
  // cachecol
  if (!op.semCachecol) {
    const c = P.cauda;
    caudaCachecol(g, n2[0] - dir * 6, n2[1] + 6, 1, { ...c, comp: (c.comp ?? 1) * 1.15 }, o);
    colar(g, n2[0], n2[1] + 5, 17, o, P.peito.lado + roll);
  }
  const frente = bracos.filter((b) => b.z >= zt - 2).sort((a, b) => a.z - b.z);
  const depois = frente.filter((b) => op.bracoFrente?.[b.i] || b.H[2] > zt + 46);
  frente.filter((b) => !depois.includes(b)).forEach(desBraco);
  if (!op.semCabeca)
    cabecaCao(g, P.rosto, {
      x: n2[0] + dir * 4 + P.cab.x,
      y: n2[1] - 60 + P.cab.y,
      dir,
      roll: P.cab.roll + roll,
      gx: P.cab.gx,
      gy: P.cab.gy,
      luz,
      tom,
      orelha: P.orelha,
      lw,
      tinta,
      cor: op.cor,
      som: op.som,
      corOlho: op.corOlho,
    });
  depois.forEach(desBraco);
  g.restore();
}

export function colar(g, x, y, r, o, rot = 0) {
  const cs = COR.cachecol;
  g.save();
  g.translate(x, y);
  g.rotate(rot);
  const lim = [-1.12, -0.42, 0.34, 1.12];
  for (let i = 0; i < 3; i++) {
    const c = new Path2D(),
      X = (u) => u * r,
      Y = (u) => 5.5 * (1 - (u / 1.12) ** 2);
    c.moveTo(X(lim[i]), Y(lim[i]) - 7);
    c.quadraticCurveTo(X((lim[i] + lim[i + 1]) / 2), Y((lim[i] + lim[i + 1]) / 2) - 6.4, X(lim[i + 1]), Y(lim[i + 1]) - 7);
    c.lineTo(X(lim[i + 1]), Y(lim[i + 1]) + 6);
    c.quadraticCurveTo(X((lim[i] + lim[i + 1]) / 2), Y((lim[i] + lim[i + 1]) / 2) + 7.6, X(lim[i]), Y(lim[i]) + 6);
    c.closePath();
    peca(g, c, { cor: o.f(cs[i]), som: o.s(cs[i], 0.42), luz: [o.L[0] * 2, -4], lw: o.lw * 0.85, tinta: o.tinta });
  }
  g.restore();
}

// ------------------------------------------------------------------ galope nas quatro patas
const ciclo = (f, k) => {
  f = ((f % 1) + 1) % 1;
  return K(f, k);
};
const FRENTE = [
  [0, [112, -60, -0.5], E.io],
  [0.2, [90, 0, 0], E.inQuad],
  [0.4, [30, 0, 0.2], E.lin],
  [0.52, [2, -24, 1.2], E.outQuad],
  [0.68, [24, -56, 1.0], E.io],
  [0.86, [86, -76, -0.1], E.io],
  [1, [112, -60, -0.5], E.io],
];
const TRAS = [
  [0, [-114, -44, 1.3], E.io],
  [0.16, [-92, -64, 1.3], E.io],
  [0.38, [-22, -48, 0.4], E.io],
  [0.52, [16, -18, -0.3], E.io],
  [0.62, [18, 0, 0], E.inQuad],
  [0.82, [-56, 0, 0.3], E.lin],
  [0.92, [-100, -14, 1.0], E.outQuad],
  [1, [-114, -44, 1.3], E.io],
];
/**
 * Galope visto de lado, para a direita (dir = -1 espelha).
 * op = {x, y (chão), s, dir, incl, rosto, cauda, luz, tom}
 */
export function galope(g, f, op = {}) {
  const { x = 0, y = 0, s = 1, dir = 1, incl = 0, luz = [-0.62, -0.78], tom = null, rosto = ROSTO_C.bravo, altura = 0 } = op;
  const fn = tom ?? ((c) => c),
    lw = op.lw ?? 2.6,
    tinta = op.tinta ?? TINTA;
  g.save();
  g.translate(x, y - altura * s);
  g.scale(s * dir, s);
  g.rotate(-incl);
  if (op.smear) {
    g.transform(1 + op.smear, 0, op.smear * -0.35, 1 / Math.sqrt(1 + op.smear), 0, 0);
  }
  const L = [luz[0] * dir, luz[1]],
    oc = { cor: fn(op.cor ?? B), som: fn(op.som ?? SOM), lw, tinta },
    o = { f: fn, s: (c, k) => fn(sombraDe(c, k)), L, lw, tinta };
  const a = Math.cos(TAU * f),
    up = K(((f % 1) + 1) % 1, [
      [0, -10],
      [0.27, 5],
      [0.5, -7],
      [0.77, 5],
      [1, -10],
    ]),
    pit = Math.sin(TAU * f) * 0.13;
  const cx = 0,
    cy = -84 + up,
    al = 41 + a * 9;
  const c = Math.cos(pit),
    e = Math.sin(pit);
  const quad = [cx - al * c, cy + 6 - al * e],
    pei = [cx + al * c * 0.94, cy + al * e],
    meio = [cx - 2, cy - 4 - (1 - a) * 9];
  const V = new Vista({ persp: 5000 });
  const perna = (org, p, tras, tomE) => {
    const [px, py, ang] = p,
      T = [px, py - 9, 0],
      J = ik([org[0], org[1], 0], T, tras ? 33 : 34, 34, tras ? [1, -0.2, 0] : [-1, 0.1, 0]);
    const oo = tomE ? { ...oc, cor: fn(SOM), som: fn('#8f8bbf') } : oc;
    g.save();
    g.translate(px, py - 9);
    g.rotate(ang);
    peca(
      g,
      suave([
        [-11, 9, 1],
        [-13, 0],
        [-7, -10],
        [6, -13],
        [19, -9],
        [25, 1],
        [24, 9, 1],
      ]),
      { ...oo, luz: [L[0] * 5, L[1] * 6] },
    );
    linha(
      g,
      [
        [15, 8],
        [14, 2],
      ],
      lw * 0.8,
      tinta,
    );
    linha(
      g,
      [
        [20, 8],
        [19.5, 3],
      ],
      lw * 0.8,
      tinta,
    );
    g.restore();
    const m = membro(V, [org[0], org[1], 0], J, T, tras ? 14 : 11.5, 8.6, 7.4);
    peca(g, cadeia(m), { ...oo, luz: [L[0] * 5, L[1] * 4] });
  };
  const oF = [pei[0] - 4, pei[1] + 8],
    oT = [quad[0] + 2, quad[1] + 5];
  perna(oF, ciclo(f - 0.07, FRENTE), false, true);
  perna(oT, ciclo(f - 0.08, TRAS), true, true);
  rabo(g, quad[0] - 10, quad[1] - 6, 1.05, -1.15 + Math.sin(TAU * f) * 0.35, 1, { ...oc, luz: [L[0] * 4, L[1] * 4] });
  // tronco
  const tr = amostrar(
    [
      [quad[0], quad[1], 17],
      [(quad[0] + meio[0]) / 2, (quad[1] + meio[1]) / 2 - 1, 15.5],
      [meio[0], meio[1], 14.5],
      [(pei[0] + meio[0]) / 2, (pei[1] + meio[1]) / 2, 17],
      [pei[0], pei[1], 20.5],
    ],
    10,
  );
  const pes = [pei[0] + 27, pei[1] - 25];
  const ct = cadeia(tr);
  capsula(ct, [pei[0] + 2, pei[1] - 3, 17], [pes[0], pes[1], 12.5]);
  peca(g, ct, { ...oc, luz: [L[0] * 6, L[1] * 9] });
  perna(oF, ciclo(f, FRENTE), false, false);
  perna(oT, ciclo(f, TRAS), true, false);
  // cachecol voando para trás
  const cd = op.cauda ?? { ang: Math.PI - 0.12, onda: 0.32, fase: f * TAU * 1.0, comp: 2.1 };
  caudaCachecol(g, pes[0] - 13, pes[1] - 2, 1.12, cd, o);
  colar(g, pes[0] - 3, pes[1] + 1, 15, o, 0.85);
  cabecaCao(g, rosto, {
    x: pes[0] + 21,
    y: pes[1] - 44 + Math.sin(TAU * f + 1) * 2.5,
    s: op.cabEsc ?? 0.94,
    roll: (op.cabRoll ?? 0.04) + pit * -0.5,
    luz: L,
    tom,
    lw,
    tinta,
    orelha: 0.42 + Math.sin(TAU * f) * 0.18,
    gx: 0.2,
    gy: 0.12,
    cor: op.cor,
    som: op.som,
    corOlho: op.corOlho,
  });
  g.restore();
}

/** galope de frente, vindo para a câmera */
export function galopeFrente(g, f, op = {}) {
  const { x = 0, y = 0, s = 1, luz = [-0.62, -0.78], tom = null, rosto = ROSTO_C.bravo, dir = 1 } = op;
  const fn = tom ?? ((c) => c),
    lw = op.lw ?? 2.6,
    tinta = op.tinta ?? TINTA;
  g.save();
  g.translate(x, y);
  g.scale(s, s);
  const oc = { cor: fn(op.cor ?? B), som: fn(op.som ?? SOM), lw, tinta },
    o = { f: fn, s: (c, k) => fn(sombraDe(c, k)), L: luz, lw, tinta },
    V = new Vista({ persp: 420, piv: [0, -80, 0] });
  const a = Math.sin(TAU * f),
    up = Math.cos(TAU * 2 * f) * 5;
  const cp = [0, -78 + up, 26];
  // traseiras
  for (const k of [-1, 1]) {
    const p = ciclo(f + (k > 0 ? 0.06 : 0), TRAS),
      T = [k * 34, p[1] - 9, p[0] - 40],
      Q = [k * 13, -74 + up, -62],
      J = ik(Q, T, 34, 34, [k, 0, 0.6]);
    peca(g, pata(V, T, [k * 0.25, 0], 0.62), { cor: fn(SOM), som: fn('#8f8bbf'), luz: [luz[0] * 5, luz[1] * 6], lw, tinta });
    peca(g, cadeia(membro(V, Q, J, T, 12, 9, 8)), { cor: fn(SOM), som: fn('#8f8bbf'), luz: [luz[0] * 4, luz[1] * 4], lw, tinta });
  }
  const tr = [];
  for (const [z, r, yy] of [
    [-66, 19, -72],
    [-20, 18, -80],
    [26, 24, -78],
  ])
    for (let i = 0; i < 14; i++) {
      const t = (i / 14) * TAU;
      tr.push(V.t([Math.cos(t) * r, yy + up + Math.sin(t) * r, z]));
    }
  peca(g, cascoSuave(tr, 30), { ...oc, luz: [luz[0] * 9, luz[1] * 7] });
  caudaCachecol(g, cp[0] + 14, cp[1] - 20, 1.1, op.cauda ?? { ang: -0.5 + a * 0.2, onda: 0.35, fase: f * TAU, comp: 1.9 }, o);
  for (const k of a > 0 ? [-1, 1] : [1, -1]) {
    const p = ciclo(f + (k > 0 ? 0.5 : 0) * 0.35, FRENTE),
      T = [k * (24 + Math.max(0, p[0]) * 0.1), p[1] - 9, p[0] * 0.95 + 10],
      Q = [k * 17, -76 + up, 30],
      J = ik(Q, T, 34, 34, [k * 0.8, 0.2, -0.4]);
    peca(g, cadeia(membro(V, Q, J, T, 11, 9, 8.4)), { ...oc, luz: [luz[0] * 5, luz[1] * 4] });
    peca(g, pata(V, T, [k * 0.18, -p[2] * 0.6], 0.72), { ...oc, luz: [luz[0] * 6, luz[1] * 8] });
  }
  colar(g, 0, cp[1] - 24, 21, o, a * 0.05);
  cabecaCao(g, rosto, {
    x: dir * 3 + a * 3,
    y: cp[1] - 82,
    s: 1.12,
    dir,
    roll: a * 0.05,
    luz,
    tom,
    lw,
    tinta,
    orelha: 0.35 + a * 0.12,
    gx: 0.1,
    gy: 0.3,
    cor: op.cor,
    som: op.som,
    corOlho: op.corOlho,
  });
  g.restore();
}
