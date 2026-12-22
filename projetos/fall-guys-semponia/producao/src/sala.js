// Casa do DANICRAFT2000 por dentro: parede verde, sofá marrom, janela, relógio, vaso com flor, TV e o plantão.
import { logo } from './logo.js';
import {
  W,
  H,
  TAU,
  Path2D,
  TINTA,
  clamp,
  lerp,
  smooth,
  hash,
  rng,
  ruido2,
  mc,
  rgb,
  grad,
  gradR,
  suave,
  poli,
  arred,
  circ,
  fixo,
  tela,
  plano,
  estrela,
  E,
} from './nucleo.js';
import { linha, peca, capsula, curva } from './boneco.js';
import { letreiro, medir } from './fx.js';

const cx = (g, x, y, w, h, cor, lw = 4, r = 0) => {
  const p = arred(
    [
      [x, y],
      [x + w, y],
      [x + w, y + h],
      [x, y + h],
    ],
    r || 0.1,
  );
  g.fillStyle = cor;
  g.fill(p);
  if (lw) {
    g.lineWidth = lw;
    g.strokeStyle = TINTA;
    g.lineJoin = 'round';
    g.stroke(p);
  }
  return p;
};
export const PAREDE = '#457742',
  SOFA = '#8A421C';

/** janela da sala; vidro = desenho de dentro (g, x, y, w, h) */
export function janela(g, x, y, w, h, e, vidro) {
  const m = 26 * e;
  g.save();
  const f = cx(g, x, y, w, h, '#BCBCBC', 5 * e, 16 * e);
  g.save();
  g.clip(f);
  g.fillStyle = 'rgba(60,40,110,.32)';
  g.fillRect(x + w - 11 * e, y, 11 * e, h);
  g.fillRect(x, y + h - 11 * e, w, 11 * e);
  g.restore();
  g.save();
  g.beginPath();
  g.rect(x + m, y + m, w - 2 * m, h - 2 * m);
  g.clip();
  vidro(g, x + m, y + m, w - 2 * m, h - 2 * m);
  g.restore();
  g.lineWidth = 4 * e;
  g.strokeStyle = TINTA;
  g.strokeRect(x + m, y + m, w - 2 * m, h - 2 * m);
  g.lineWidth = 9 * e;
  g.beginPath();
  g.moveTo(x + w / 2, y + m);
  g.lineTo(x + w / 2, y + h - m);
  g.moveTo(x + m, y + h * 0.5);
  g.lineTo(x + w - m, y + h * 0.5);
  g.stroke();
  g.lineWidth = 3.4 * e;
  g.strokeStyle = '#BCBCBC';
  g.stroke();
  g.restore();
}
/** céu da noite na janela (modo: noite, raio, portal) */
export const vidroNoite =
  (modo, k = 1) =>
  (g, x, y, w, h) => {
    g.fillStyle = grad(
      g,
      0,
      y,
      0,
      y + h,
      modo === 'raio'
        ? [
            [0, '#dff6ff'],
            [1, '#8fc6ff'],
          ]
        : [
            [0, '#1d1a5c'],
            [0.65, '#5a2f8e'],
            [1, '#c0508a'],
          ],
    );
    g.fillRect(x, y, w, h);
    if (modo !== 'raio') {
      g.fillStyle = '#fff';
      for (let i = 0; i < 22; i++) {
        g.globalAlpha = 0.4 + 0.6 * hash(i);
        g.beginPath();
        g.arc(x + hash(i + 4) * w, y + hash(i + 40) * h * 0.55, 1 + hash(i + 9) * 1.6, 0, TAU);
        g.fill();
      }
      g.globalAlpha = 1;
      g.fillStyle = '#fff3c4';
      g.beginPath();
      g.arc(x + w * 0.76, y + h * 0.26, h * 0.085, 0, TAU);
      g.fill();
    }
    const cs = modo === 'raio' ? ['#2b3a78', '#141b48'] : ['#432a80', '#2a1a5e'];
    for (let k2 = 0; k2 < 2; k2++) {
      let a = x - 10;
      let i = 0;
      while (a < x + w) {
        const bw = w * (0.07 + hash(i * 3 + k2 * 50) * 0.09),
          bh = h * (0.2 + hash(i * 5 + k2 * 70) * (k2 ? 0.22 : 0.4));
        g.fillStyle = cs[k2];
        g.fillRect(a, y + h - bh, bw + 1, bh);
        if (modo === 'noite')
          for (let q = 0; q < 9; q++)
            if (hash(i * 31 + q * 7 + k2) < 0.5) {
              g.fillStyle = 'rgba(255,214,110,.85)';
              g.fillRect(a + bw * (0.18 + 0.35 * (q % 3) * 0.8), y + h - bh + 8 + Math.floor(q / 3) * 16, bw * 0.14, 7);
            }
        a += bw;
        i++;
      }
    }
    if (modo === 'portal') {
      g.globalAlpha = 0.72 * k;
      g.fillStyle = '#71F7FF';
      g.fillRect(x, y, w, h);
      g.globalAlpha = 1;
    }
    g.fillStyle = 'rgba(255,255,255,.22)';
    for (const [a, b, r] of [
      [0.2, 0.26, 0.13],
      [0.72, 0.25, 0.12],
      [0.22, 0.78, 0.13],
      [0.7, 0.76, 0.12],
    ]) {
      g.beginPath();
      g.ellipse(x + w * a, y + h * b, w * r, h * r * 1.1, 0.3, 0, TAU);
      g.fill();
    }
  };
/** relógio de parede cinza do desenho; hora em voltas */
export function relogioParede(g, x, y, r, { giro = 0, achat = 1, hora = 0, esp = 0 } = {}) {
  g.save();
  g.translate(x, y);
  g.rotate(giro);
  g.scale(achat, 1);
  const lw = r * 0.06;
  if (esp) {
    g.fillStyle = '#3c3a40';
    g.beginPath();
    g.ellipse(-esp, esp * 0.4, r * 1.02, r * 1.02, 0, 0, TAU);
    g.fill();
    g.lineWidth = lw;
    g.strokeStyle = TINTA;
    g.stroke();
  }
  peca(g, circ(0, 0, r), { cor: '#8e8e92', som: '#5a5766', luz: [-r * 0.1, -r * 0.12], lw });
  peca(g, circ(0, 0, r * 0.8), { cor: '#c9c9cc', som: '#9a97ac', luz: [r * 0.05, r * 0.07], lw: lw * 0.7 });
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * TAU;
    linha(
      g,
      [
        [Math.sin(a) * r * 0.62, Math.cos(a) * r * 0.62],
        [Math.sin(a) * r * 0.72, Math.cos(a) * r * 0.72],
      ],
      lw * (i % 3 ? 0.6 : 1.1),
    );
  }
  const m = hora * TAU,
    hh = m / 12 + 0.9;
  linha(
    g,
    [
      [0, 0],
      [Math.sin(hh) * r * 0.4, -Math.cos(hh) * r * 0.4],
    ],
    lw * 1.5,
  );
  linha(
    g,
    [
      [0, 0],
      [Math.sin(m) * r * 0.6, -Math.cos(m) * r * 0.6],
    ],
    lw,
  );
  linha(
    g,
    [
      [0, 0],
      [Math.sin(m * 60) * r * 0.62, -Math.cos(m * 60) * r * 0.62],
    ],
    lw * 0.6,
    '#d01f3a',
  );
  g.fillStyle = TINTA;
  g.beginPath();
  g.arc(0, 0, lw * 1.3, 0, TAU);
  g.fill();
  g.fillStyle = 'rgba(255,255,255,.5)';
  g.beginPath();
  g.ellipse(-r * 0.3, -r * 0.36, r * 0.24, r * 0.15, -0.7, 0, TAU);
  g.fill();
  g.restore();
}
export function flor(g, x, y, s, giro = 0, vento = 0) {
  g.save();
  g.translate(x, y);
  g.rotate(giro);
  g.scale(s, s);
  curva(
    g,
    [
      [0, 0],
      [6 + vento * 20, -34],
      [vento * 44, -74],
    ],
    5,
    TINTA,
  );
  curva(
    g,
    [
      [0, 0],
      [6 + vento * 20, -34],
      [vento * 44, -74],
    ],
    2.6,
    '#3f9a3c',
  );
  const p = suave([
    [2, -26],
    [22, -40],
    [34, -34],
    [20, -22],
  ]);
  peca(g, p, { cor: '#5fd04c', som: '#2f8a44', luz: [-2, -3], lw: 2 });
  g.translate(vento * 44, -82);
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * TAU;
    peca(g, circ(Math.cos(a) * 14, Math.sin(a) * 14, 8.4), { cor: '#a6f58c', som: '#58c060', luz: [-2, -2], lw: 2 });
  }
  peca(g, circ(0, 0, 8.6), { cor: '#5a3a1a', som: '#38200c', luz: [-2, -2], lw: 2 });
  g.restore();
}
export function vaso(g, x, y, s, giro = 0, terra = true) {
  g.save();
  g.translate(x, y);
  g.rotate(giro);
  g.scale(s, s);
  if (terra) {
    g.fillStyle = '#541F00';
    g.beginPath();
    g.ellipse(0, -62, 31, 9, 0, 0, TAU);
    g.fill();
  }
  peca(
    g,
    poli([
      [-30, -58],
      [30, -58],
      [22, 0],
      [-22, 0],
    ]),
    { cor: '#B95F54', som: '#7c3244', luz: [-10, -3], lw: 2.6 },
  );
  peca(
    g,
    poli([
      [-36, -72],
      [36, -72],
      [34, -56],
      [-34, -56],
    ]),
    { cor: '#cf7264', som: '#8d3d4c', luz: [-12, -2], lw: 2.6 },
  );
  g.restore();
}
/** sofá de lado, virado para a direita */
export function sofa(g, parte = 'tudo') {
  const c = { cor: SOFA, som: '#552414', luz: [-14, -16], lw: 5 };
  if (parte !== 'frente') {
    peca(
      g,
      arred(
        [
          [96, 520],
          [250, 500],
          [300, 560],
          [330, 800],
          [120, 830],
        ],
        [46, 46, 30, 20, 20],
      ),
      c,
    );
    peca(
      g,
      arred(
        [
          [210, 690],
          [640, 690],
          [650, 790],
          [210, 800],
        ],
        [20, 44, 20, 10],
      ),
      { ...c, cor: '#9c5026' },
    );
  }
  if (parte !== 'fundo') {
    peca(
      g,
      arred(
        [
          [120, 770],
          [660, 770],
          [660, 890],
          [120, 890],
        ],
        [10, 30, 26, 26],
      ),
      c,
    );
    peca(
      g,
      arred(
        [
          [90, 706],
          [420, 706],
          [446, 760],
          [446, 890],
          [90, 890],
        ],
        [48, 44, 20, 26, 26],
      ),
      { ...c, luz: [-16, -18] },
    );
    const p = circ(138, 754, 30, 30);
    peca(g, p, { cor: '#a9592c', som: '#6b3018', luz: [-5, -6], lw: 4 });
    curva(
      g,
      [
        [147, 749],
        [136, 740],
        [127, 752],
        [138, 763],
      ],
      3.4,
    );
    for (const x of [130, 600])
      peca(
        g,
        poli([
          [x, 890],
          [x + 34, 890],
          [x + 28, 920],
          [x + 6, 920],
        ]),
        { cor: '#3a2016', som: '#1f0f12', luz: [-4, 0], lw: 4 },
      );
    for (let i = 0; i < 3; i++)
      curva(
        g,
        [
          [196 + i * 60, 728],
          [202 + i * 60, 740],
          [218 + i * 60, 744],
        ],
        3,
      );
  }
}
export function balde(g, x, y, s, giro = 0, { cheio = 1, t = 0 } = {}) {
  // pipoca
  g.save();
  g.translate(x, y);
  g.rotate(giro);
  g.scale(s, s);
  if (cheio)
    for (let i = 0; i < 17; i++) pipoca(g, -30 + (i % 7) * 10 + (hash(i) - 0.5) * 6, -58 - Math.floor(i / 7) * 9 - hash(i + 5) * 6, 1, i + t * 0);
  const p = poli([
    [-36, -56],
    [36, -56],
    [26, 8],
    [-26, 8],
  ]);
  g.lineWidth = 5;
  g.strokeStyle = TINTA;
  g.lineJoin = 'round';
  g.stroke(p);
  g.save();
  g.clip(p);
  g.fillStyle = '#fff';
  g.fillRect(-40, -60, 80, 80);
  g.fillStyle = '#ff3b45';
  for (let i = 0; i < 4; i++)
    g.fill(
      poli([
        [-36 + i * 20.6, -58],
        [-26 + i * 20.6, -58],
        [-19 + i * 14.8, 10],
        [-26 + i * 14.8, 10],
      ]),
    );
  g.fillStyle = 'rgba(60,20,110,.28)';
  g.fillRect(12, -60, 40, 80);
  g.restore();
  g.restore();
}
export function pipoca(g, x, y, s, i) {
  g.save();
  g.translate(x, y);
  g.rotate(i * 2.3);
  g.scale(s, s);
  const p = new Path2D();
  for (const [a, b, r] of [
    [-3, -2, 5],
    [4, -3, 4.6],
    [0, 4, 4.8],
  ]) {
    p.moveTo(a + r, b);
    p.arc(a, b, r, 0, TAU);
  }
  g.lineWidth = 3;
  g.strokeStyle = TINTA;
  g.stroke(p);
  g.fillStyle = '#fff6d8';
  g.fill(p);
  g.fillStyle = '#ffd98a';
  g.beginPath();
  g.arc(1, 1, 2, 0, TAU);
  g.fill();
  g.restore();
}

/** desenha uma imagem num quadrilátero em perspectiva (tiras verticais): q = [esq-cima, dir-cima, dir-baixo, esq-baixo] */
export function emPerspectiva(g, img, q, n = 28) {
  const iw = img.width,
    ih = img.height;
  for (let i = 0; i < n; i++) {
    const a = i / n,
      b = (i + 1) / n,
      k = (u) => u,
      xa = lerp(q[0][0], q[1][0], k(a)),
      xb = lerp(q[0][0], q[1][0], k(b)),
      ya = lerp(q[0][1], q[1][1], (k(a) + k(b)) / 2),
      yb = lerp(q[3][1], q[2][1], (k(a) + k(b)) / 2);
    g.drawImage(img, a * iw, 0, iw / n, ih, xa - 0.3, ya, xb - xa + 0.9, yb - ya);
  }
}
const TELA_TV = [
  [1512, 516],
  [1738, 470],
  [1738, 764],
  [1512, 718],
];
/** TV de tubo virada para o sofá; conteudo = imagem ou null (desligada); brilhoP = pontinho apagando */
export function tv(g, conteudo, { ponto = null } = {}) {
  peca(
    g,
    arred(
      [
        [1440, 800],
        [1880, 800],
        [1880, 900],
        [1440, 900],
      ],
      12,
    ),
    { cor: '#a86a3a', som: '#6a3a28', luz: [-40, -14], lw: 5 },
  );
  for (const x of [1470, 1670]) {
    cx(g, x, 822, 180, 56, '#8a5230', 4, 6);
    g.fillStyle = '#ffd23c';
    g.beginPath();
    g.arc(x + 90, 850, 7, 0, TAU);
    g.fill();
    g.lineWidth = 3;
    g.strokeStyle = TINTA;
    g.stroke();
  }
  linha(
    g,
    [
      [1700, 470],
      [1640, 330],
    ],
    7,
  );
  linha(
    g,
    [
      [1700, 470],
      [1640, 330],
    ],
    3,
    '#c9c9d8',
  );
  linha(
    g,
    [
      [1712, 470],
      [1800, 346],
    ],
    7,
  );
  linha(
    g,
    [
      [1712, 470],
      [1800, 346],
    ],
    3,
    '#c9c9d8',
  );
  for (const p of [
    [1640, 330],
    [1800, 346],
  ])
    peca(g, circ(p[0], p[1], 9), { cor: '#ff5a5a', som: '#a01f44', luz: [-3, -3], lw: 3 });
  peca(
    g,
    arred(
      [
        [1764, 446],
        [1868, 500],
        [1868, 752],
        [1764, 800],
      ],
      14,
    ),
    { cor: '#5b3a2a', som: '#36201e', luz: [10, 0], lw: 5 },
  );
  peca(
    g,
    arred(
      [
        [1490, 496],
        [1766, 440],
        [1766, 802],
        [1490, 744],
      ],
      20,
    ),
    { cor: '#8a5a3a', som: '#54302a', luz: [-10, -12], lw: 5 },
  );
  const s = arred(TELA_TV, 20);
  g.fillStyle = '#0c1024';
  g.fill(s);
  g.save();
  g.clip(s);
  if (conteudo) emPerspectiva(g, conteudo, TELA_TV);
  else {
    g.fillStyle = 'rgba(120,150,255,.12)';
    g.fill(
      poli([
        [1530, 500],
        [1620, 480],
        [1560, 740],
        [1500, 740],
      ]),
    );
  }
  if (ponto) ponto(g, 1625, 617);
  g.fillStyle = 'rgba(255,255,255,.13)';
  g.fill(
    poli([
      [1520, 500],
      [1600, 480],
      [1545, 740],
      [1500, 740],
    ]),
  );
  g.restore();
  g.lineWidth = 5;
  g.strokeStyle = TINTA;
  g.stroke(s);
  for (const y of [640, 676]) {
    g.fillStyle = '#ffd23c';
    g.beginPath();
    g.ellipse(1752, y, 6, 9, 0, 0, TAU);
    g.fill();
    g.lineWidth = 2.6;
    g.strokeStyle = TINTA;
    g.stroke();
  }
}
const fundoSala = () =>
  fixo('sala_fundo', 2760, 1500, (q) => {
    q.translate(420, 210);
    q.fillStyle = grad(q, 0, -210, 0, 860, [
      [0, '#35633a'],
      [0.4, PAREDE],
      [1, '#4f8a4a'],
    ]);
    q.fillRect(-420, -210, 2760, 1500);
    q.fillStyle = 'rgba(120,190,100,.16)';
    for (let i = -6; i < 34; i++) q.fillRect(i * 76, -210, 38, 1080);
    q.fillStyle = 'rgba(190,240,150,.13)';
    for (let i = -6; i < 34; i++) for (let j = -2; j < 9; j++) q.fill(estrela(i * 76 + 57, j * 116 + (i % 2) * 58, 9, 4, 4, 0));
    // luz quente do abajur na parede
    q.globalCompositeOperation = 'lighter';
    q.fillStyle = gradR(q, 30, 360, 10, 760, [
      [0, 'rgba(255,170,80,.30)'],
      [0.4, 'rgba(255,140,60,.11)'],
      [1, 'rgba(255,120,40,0)'],
    ]);
    q.fillRect(-420, -210, 2760, 1100);
    q.globalCompositeOperation = 'source-over';
    // piso de tábuas
    q.fillStyle = '#9a5f38';
    q.fillRect(-420, 858, 2760, 640);
    for (let j = 0; j < 9; j++) {
      const y = 858 + j * j * 5.4 + j * 22,
        y2 = 858 + (j + 1) ** 2 * 5.4 + (j + 1) * 22;
      q.fillStyle = j % 2 ? '#8f5531' : '#a4673e';
      q.fillRect(-420, y, 2760, y2 - y);
      q.lineWidth = 3;
      q.strokeStyle = 'rgba(40,12,30,.7)';
      q.beginPath();
      q.moveTo(-420, y);
      q.lineTo(2340, y);
      q.stroke();
      for (let i = 0; i < 12; i++) {
        const x = -420 + i * 250 + hash(i * 3 + j * 17) * 160;
        q.beginPath();
        q.moveTo(x, y);
        q.lineTo(960 + (x - 960) * (1 + (y2 - y) * 0.0022), y2);
        q.stroke();
      }
    }
    cx(q, -440, 822, 2800, 40, '#e8dccb', 5);
    q.fillStyle = 'rgba(60,20,90,.25)';
    q.fillRect(-430, 846, 2780, 14);
    // quadro do cachorro branco (pista do que vem aí)
    cx(q, 372, 170, 210, 250, '#c98a3c', 5, 8);
    cx(q, 394, 192, 166, 206, '#8fd0ff', 4, 4);
    q.fillStyle = '#5ab85a';
    q.fillRect(396, 340, 162, 56);
    q.save();
    q.translate(477, 312);
    peca(
      q,
      suave([
        [-44, -8],
        [-40, -44],
        [-6, -60],
        [34, -44],
        [44, -8],
        [58, 6],
        [50, 30],
        [10, 44],
        [-30, 34],
      ]),
      { cor: '#fff', som: '#c3c0e2', luz: [-6, -6], lw: 3 },
    );
    peca(
      q,
      suave([
        [-38, -40, 1],
        [-66, -34],
        [-74, 6, 1],
        [-46, 2, 1],
      ]),
      { cor: '#fff', som: '#c3c0e2', luz: [0, -5], lw: 3 },
    );
    peca(
      q,
      suave([
        [26, -50, 1],
        [54, -52],
        [66, -12, 1],
        [44, -14, 1],
      ]),
      { cor: '#fff', som: '#c3c0e2', luz: [0, -5], lw: 3 },
    );
    q.fillStyle = TINTA;
    for (const x of [-4, 22]) {
      q.beginPath();
      q.ellipse(x, -10, 5, 10, 0, 0, TAU);
      q.fill();
    }
    q.beginPath();
    q.ellipse(28, 12, 13, 8, -0.1, 0, TAU);
    q.fill();
    curva(
      q,
      [
        [-8, 22],
        [6, 32],
        [18, 28],
      ],
      3,
    );
    q.restore();
    // tapete
    q.fillStyle = 'rgba(30,8,40,.35)';
    q.beginPath();
    q.ellipse(1000, 985, 640, 86, 0, 0, TAU);
    q.fill();
    [
      ['#5a2c8c', 1],
      ['#ffb84a', 0.88],
      ['#8c3fb0', 0.76],
      ['#ff7aa8', 0.5],
      ['#5a2c8c', 0.4],
    ].forEach(([c, k]) => {
      q.fillStyle = c;
      q.beginPath();
      q.ellipse(1000, 976, 630 * k, 80 * k, 0, 0, TAU);
      q.fill();
      if (k === 1) {
        q.lineWidth = 5;
        q.strokeStyle = TINTA;
        q.stroke();
      }
    });
  });
function abajur(g, on = 1) {
  linha(
    g,
    [
      [30, 330],
      [30, 880],
    ],
    14,
  );
  linha(
    g,
    [
      [30, 330],
      [30, 880],
    ],
    7,
    '#c9a05a',
  );
  g.fillStyle = TINTA;
  g.beginPath();
  g.ellipse(30, 890, 62, 13, 0, 0, TAU);
  g.fill();
  peca(
    g,
    poli([
      [-26, 210],
      [86, 210],
      [126, 350],
      [-66, 350],
    ]),
    { cor: on ? '#ffe2a0' : '#8a7a9a', som: on ? '#ffb85a' : '#5a4a7a', luz: [-24, -4], lw: 5 },
  );
  if (on) {
    g.save();
    g.globalCompositeOperation = 'lighter';
    g.fillStyle = gradR(g, 30, 320, 10, 420, [
      [0, `rgba(255,190,110,${0.34 * on})`],
      [1, 'rgba(255,140,60,0)'],
    ]);
    g.fillRect(-400, -100, 860, 860);
    g.restore();
  }
}

/**
 * Sala inteira. o = {modo: 'noite'|'raio', luz 0..1 (energia), tvImg, tvCor, tvK, meio(g) (personagem no sofá), frente(g), semTV, hora, ponto}
 */
export function sala(g, t, cam, o = {}) {
  const {
    luz = 1,
    modo = 'noite',
    tvImg = null,
    tvCor = '#6fc4ff',
    tvK = 1,
    meio,
    frente,
    semTV = false,
    hora = 0.12 + t / 60,
    ponto = null,
    vidro,
  } = o;
  plano(g, cam, 0.86, () => {
    g.drawImage(fundoSala(), -420, -210);
    janela(g, 806, 120, 500, 350, 1, vidro ?? vidroNoite(modo));
    if (!o.semRelogio) relogioParede(g, 1440, 236, 74, { hora });
  });
  plano(g, cam, 0.94, () => {
    abajur(g, luz);
    if (!o.semVaso) {
      cx(g, 936, 706, 210, 18, '#b5743c', 5, 6);
      for (const x of [954, 1112]) cx(g, x, 724, 16, 152, '#8a5230', 4);
      flor(g, 1040, 646, 1.05, Math.sin(t * 1.3) * 0.03);
      vaso(g, 1040, 706, 0.94);
    }
  });
  plano(g, cam, 1, () => {
    g.fillStyle = 'rgba(30,8,50,.35)';
    g.beginPath();
    g.ellipse(390, 912, 350, 26, 0, 0, TAU);
    g.ellipse(1660, 908, 270, 20, 0, 0, TAU);
    g.fill();
    sofa(g, 'fundo');
    meio?.(g);
    sofa(g, 'frente');
    if (!semTV) tv(g, tvImg, { ponto });
    frente?.(g);
  });
  // energia caindo: escurece tudo
  if (luz < 1) {
    g.save();
    g.globalCompositeOperation = 'multiply';
    g.fillStyle = mc('#ffffff', modo === 'raio' ? '#7fa8ff' : '#1c1e58', (1 - luz) * (modo === 'raio' ? 0.75 : 1));
    g.fillRect(0, 0, W, H);
    g.restore();
  }
  if (tvK > 0)
    plano(g, cam, 1, () => {
      // luz da TV: não lava a própria TV e o feixe some na sala
      const f = tvK * (0.8 + 0.2 * ruido2(t * 9, 5));
      g.save();
      const m = new Path2D();
      m.rect(-600, -500, 3200, 2200);
      m.addPath(
        arred(
          [
            [1490, 496],
            [1766, 440],
            [1868, 500],
            [1868, 752],
            [1766, 802],
            [1490, 744],
          ],
          14,
        ),
      );
      g.clip(m, 'evenodd');
      g.globalCompositeOperation = 'lighter';
      g.fillStyle = gradR(g, 1560, 620, 40, 1150, [
        [0, rgb(tvCor, 0.36 * f)],
        [0.35, rgb(tvCor, 0.13 * f)],
        [1, rgb(tvCor, 0)],
      ]);
      g.fillRect(-400, -300, 2800, 1700);
      g.fillStyle = grad(g, 1512, 0, 420, 0, [
        [0, rgb(tvCor, 0.2 * f)],
        [0.6, rgb(tvCor, 0.06 * f)],
        [1, rgb(tvCor, 0)],
      ]);
      g.fill(
        poli([
          [1512, 520],
          [1512, 716],
          [300, 1000],
          [300, 330],
        ]),
      );
      g.restore();
    });
}

// ------------------------------------------------------------------ a TV: plantão de notícias
function globo(g, x, y, r, t, cor = '#ffffff') {
  g.save();
  g.translate(x, y);
  g.lineWidth = r * 0.022;
  g.strokeStyle = cor;
  g.beginPath();
  g.arc(0, 0, r, 0, TAU);
  g.stroke();
  for (let i = 0; i < 6; i++) {
    const a = ((i / 6 + t * 0.09) % 1) * Math.PI,
      w = Math.cos(a) * r;
    g.beginPath();
    g.ellipse(0, 0, Math.abs(w), r, 0, w > 0 ? -Math.PI / 2 : Math.PI / 2, w > 0 ? Math.PI / 2 : Math.PI * 1.5);
    g.stroke();
  }
  for (const k of [-0.6, -0.3, 0, 0.3, 0.6]) {
    const w = Math.sqrt(1 - k * k) * r;
    g.beginPath();
    g.moveTo(-w, k * r);
    g.lineTo(w, k * r);
    g.stroke();
  }
  g.restore();
}
/** logotipo simples do jogo para telas pequenas (letras em pílulas rosa e azul) */
/** apresentadora do Plantão 2000 */
function ancora(g, x, y, s, { t, fala = 0, medo = 0, pisca = 0 }) {
  g.save();
  g.translate(x, y + Math.sin(t * 2.1) * 2);
  g.scale(s, s);
  g.rotate(Math.sin(t * 1.7) * 0.012);
  const lw = 2.6,
    pel = '#b9764a',
    psom = '#8a4a3a',
    cab = '#2b1420';
  peca(
    g,
    suave([
      [-62, -128],
      [-40, -176],
      [40, -176],
      [62, -128],
      [66, -60],
      [58, -34, 1],
      [-58, -34, 1],
      [-66, -60],
    ]),
    { cor: cab, som: '#150811', luz: [-6, -8], lw },
  );
  peca(
    g,
    arred(
      [
        [-104, 90],
        [-92, -8],
        [-38, -34],
        [38, -34],
        [92, -8],
        [104, 90],
      ],
      [4, 34, 14, 14, 34, 4],
    ),
    { cor: '#1fa89a', som: '#0f5f78', luz: [-14, -6], lw },
  );
  peca(
    g,
    poli([
      [-24, -36],
      [24, -36],
      [0, 30],
    ]),
    { cor: '#ffffff', som: '#c9c3e6', luz: [-5, -3], lw: lw * 0.8 },
  );
  peca(
    g,
    arred(
      [
        [-17, -56],
        [17, -56],
        [15, -26],
        [0, -14],
        [-15, -26],
      ],
      5,
    ),
    { cor: pel, som: psom, luz: [-7, 8], lw },
  );
  for (const k of [-1, 1])
    peca(
      g,
      poli([
        [k * 25, -38],
        [k * 44, -26],
        [k * 30, 8],
        [k * 6, 44],
      ]),
      { cor: '#178c86', som: '#0c5068', luz: [-5, -4], lw: lw * 0.9 },
    );
  capsulaMic(g);
  const f = arred(
    [
      [-48, -154],
      [48, -154],
      [48, -58],
      [-48, -58],
    ],
    [18, 18, 22, 22],
  );
  peca(g, f, { cor: pel, som: psom, luz: [-7, -7], lw });
  peca(
    g,
    suave([
      [-54, -150, 1],
      [-30, -172],
      [20, -174],
      [54, -150, 1],
      [50, -116, 1],
      [34, -138],
      [6, -146],
      [-26, -132],
      [-48, -108, 1],
    ]),
    { cor: cab, som: '#150811', luz: [-5, -6], lw },
  );
  for (const k of [-1, 1]) {
    peca(g, circ(k * 51, -88, 5.4), { cor: '#ffd23c', som: '#c98a1c', luz: [-1.5, -1.5], lw: 1.8 });
    if (pisca)
      linha(
        g,
        [
          [k * 21 - 12, -104],
          [k * 21 + 12, -104],
        ],
        lw * 1.2,
      );
    else {
      const e = circ(k * 21, -106, 13.5, 12.5 + medo * 3.5);
      g.fillStyle = '#fff';
      g.fill(e);
      g.lineWidth = lw * 0.8;
      g.strokeStyle = TINTA;
      g.stroke(e);
      g.fillStyle = '#4a2410';
      g.beginPath();
      g.ellipse(k * 21 + Math.sin(t * 1.3) * 2, -105, 5.4 * (1 - medo * 0.35), 7.6 * (1 - medo * 0.3), 0, 0, TAU);
      g.fill();
      g.fillStyle = '#fff';
      g.beginPath();
      g.arc(k * 21 - 1.4, -108, 1.7, 0, TAU);
      g.fill();
      linha(
        g,
        [
          [k * 34, -119 - medo * 2],
          [k * 36.5, -124 - medo * 2],
        ],
        lw * 0.9,
      );
    }
    curva(
      g,
      [
        [k * 34, -126 - medo * 6 + medo * 4],
        [k * 22, -134 - medo * 8],
        [k * 9, -128 - medo * 12],
      ],
      lw * 1.35,
    );
    g.fillStyle = 'rgba(255,90,90,.28)';
    g.beginPath();
    g.ellipse(k * 33, -84, 8, 4.6, 0, 0, TAU);
    g.fill();
  }
  curva(
    g,
    [
      [-2, -96],
      [3, -88],
      [-3, -86],
    ],
    lw * 0.8,
  );
  if (fala > 0.06) {
    const h = 3 + fala * 14,
      c = suave([
        [-15, -76, 1],
        [0, -79],
        [15, -76, 1],
        [10, -76 + h],
        [0, -74 + h * 1.12],
        [-10, -76 + h],
      ]);
    g.fillStyle = '#5a0f22';
    g.fill(c);
    g.save();
    g.clip(c);
    g.fillStyle = '#fff';
    g.fillRect(-14, -80, 28, 6.4);
    g.fillStyle = '#ff5b6e';
    g.beginPath();
    g.ellipse(0, -71 + h, 9, 5, 0, 0, TAU);
    g.fill();
    g.restore();
    g.lineWidth = lw;
    g.strokeStyle = '#7a1228';
    g.stroke(c);
  } else
    curva(
      g,
      [
        [-13, -74],
        [0, -69],
        [13, -75],
      ],
      lw * 1.2,
      '#7a1228',
    );
  g.restore();
}
function capsulaMic(g) {
  const p = new Path2D();
  capsula(p, [-30, 34, 2.4], [-30, 26, 4.6]);
  peca(g, p, { cor: '#3a3a48', som: '#15131f', luz: [-1, -1], lw: 2 });
}
/** abertura da boca acompanhando a voz: v = lista [tempo, volume] a 60 por segundo, ou onda fingida */
export const bocaFala = (t, a, b) =>
  t < a || t > b ? 0 : clamp(0.5 + 0.5 * ruido2(t * 13, 7) + 0.25 * Math.sin(t * 31)) * smooth((t - a) * 14) * smooth((b - t) * 14);

/** o = {t (dentro do plantão), fala 0..1, hack 0..1, sorriso 0..1 (AMONGO na tela), rosto(g) } */
export function plantao(g, t, o = {}) {
  const { fala = 0, hack = 0 } = o,
    k = E.outBack(clamp(t * 2.4));
  g.fillStyle = grad(g, 0, 0, W, H, [
    [0, '#0b2a8c'],
    [0.5, '#1454d8'],
    [1, '#6a1fb0'],
  ]);
  g.fillRect(0, 0, W, H);
  g.save();
  g.globalAlpha = 0.2;
  g.fillStyle = '#6fd0ff';
  for (let i = -3; i < 14; i++) {
    const x = i * 190 + ((t * 60) % 190);
    g.fill(
      poli([
        [x, 0],
        [x + 90, 0],
        [x - 330, H],
        [x - 420, H],
      ]),
    );
  }
  g.restore();
  g.save();
  g.globalAlpha = 0.34;
  globo(g, 1330, 420, 560, t, '#9fe0ff');
  g.restore();
  g.fillStyle = gradR(g, W / 2, 500, 200, 1150, [
    [0, 'rgba(255,255,255,.12)'],
    [1, 'rgba(5,0,50,.6)'],
  ]);
  g.fillRect(0, 0, W, H);
  // quadro com o jogo
  g.save();
  g.translate(1330, 420);
  g.rotate(0.02 * Math.sin(t));
  g.scale(k, k);
  const q = arred(
    [
      [-400, -270],
      [400, -270],
      [400, 270],
      [-400, 270],
    ],
    26,
  );
  g.fillStyle = 'rgba(0,0,40,.45)';
  g.save();
  g.translate(16, 20);
  g.fill(q);
  g.restore();
  g.fillStyle = '#35b8f0';
  g.fill(q);
  g.save();
  g.clip(q);
  for (let i = 0; i < 9; i++) {
    g.fillStyle = i % 2 ? '#ff7ac0' : '#ffd23c';
    g.beginPath();
    g.ellipse(-400 + i * 100, 285, 90, 66 + 26 * Math.sin(i * 2), 0, 0, TAU);
    g.fill();
  }
  logo(g, 0, -4, 1.32, { palitos: 1, t });
  if (hack > 0.4 && Math.sin(t * 40) > 0.2) {
    g.fillStyle = 'rgba(255,20,60,.5)';
    g.fillRect(-400, -270, 800, 540);
  }
  if (hack > 0) {
    g.fillStyle = `rgba(20,0,20,${0.42 * hack})`;
    g.fillRect(-400, -270, 800, 540);
    g.font = '30px VT323';
    g.textAlign = 'left';
    g.textBaseline = 'top';
    g.fillStyle = '#5bff6a';
    const r = rng(Math.floor(t * 12) + 3);
    for (let j = 0; j < 17; j++) {
      if (r() > hack * 1.1) continue;
      let s = '';
      for (let i = 0; i < 14 + r() * 40; i++) s += '01<>/{}#$%&AMONGO'[Math.floor(r() * 17)];
      g.fillText(s, -388, -262 + j * 31);
    }
    g.save();
    g.rotate(-0.1);
    g.fillStyle = '#ff1f3c';
    g.fillRect(-360, -52, 720, 104);
    g.lineWidth = 8;
    g.strokeStyle = '#fff';
    g.strokeRect(-360, -52, 720, 104);
    letreiro(g, 'HACKEADO', 0, 6, { fonte: 'Anton', tam: 88, cor: '#fff', esp: 10 });
    g.restore();
  }
  g.restore();
  g.lineWidth = 14;
  g.strokeStyle = '#fff';
  g.stroke(q);
  g.lineWidth = 4;
  g.strokeStyle = '#0a1a5c';
  g.stroke(q);
  g.restore();
  // apresentadora e bancada
  ancora(g, 520, 772, 2.95, { t, fala, medo: smooth((t - 1.2) / 0.5), pisca: t % 1.9 < 0.1 && t > 0.5 });
  g.fillStyle = '#0a1a5c';
  g.fill(
    poli([
      [0, 838],
      [1040, 800],
      [1120, H],
      [0, H],
    ]),
  );
  g.fillStyle = '#2a66e8';
  g.fill(
    poli([
      [0, 838],
      [1040, 800],
      [1046, 826],
      [0, 866],
    ]),
  );
  g.fillStyle = '#6fd0ff';
  g.fill(
    poli([
      [0, 838],
      [1040, 800],
      [1041, 806],
      [0, 844],
    ]),
  );
  // vinheta PLANTÃO
  const e1 = E.outBack(clamp((t - 0.05) * 3));
  g.save();
  g.translate(lerp(-700, 0, e1), 30);
  g.fillStyle = '#ff1f3c';
  g.fill(
    poli([
      [70, 118],
      [640, 118],
      [600, 226],
      [70, 226],
    ]),
  );
  g.fillStyle = '#fff';
  g.fill(
    poli([
      [640, 118],
      [790, 118],
      [750, 226],
      [600, 226],
    ]),
  );
  letreiro(g, 'PLANTÃO', 335, 176, { fonte: 'Anton', tam: 92, cor: '#fff', esp: 4 });
  letreiro(g, '2000', 694, 176, { fonte: 'Anton', tam: 56, cor: '#ff1f3c', esp: 1 });
  g.restore();
  // faixa de urgência
  const e2 = E.outExpo(clamp((t - 0.25) * 2.2));
  g.save();
  g.translate(lerp(W + 100, 0, e2), -34);
  g.fillStyle = 'rgba(0,0,40,.4)';
  g.fillRect(70, 812, W - 140, 140);
  g.fillStyle = '#fff';
  g.fillRect(60, 800, W - 120, 140);
  g.fillStyle = Math.sin(t * 12) > -0.2 ? '#ff1f3c' : '#c2001c';
  g.fillRect(60, 800, 330, 140);
  letreiro(g, 'URGENTE', 225, 876, { fonte: 'Anton', tam: 82, cor: '#fff', esp: 2 });
  const tx = 'FALL GUYS ESTÁ SENDO HACKEADO!',
    nl = Math.floor(clamp((t - 0.55) / 0.9) * tx.length);
  letreiro(g, tx.slice(0, nl), 422, 876, { fonte: 'Anton', tam: 84, cor: '#101a4a', alinh: 'left', esp: 1 });
  g.restore();
  const e3 = clamp((t - 0.4) * 3);
  g.save();
  g.translate(0, -34);
  g.globalAlpha = e3;
  g.fillStyle = '#ffd23c';
  g.fillRect(60, 940, W - 120, 52);
  g.beginPath();
  g.rect(60, 940, W - 120, 52);
  g.clip();
  g.font = '36px Fredoka';
  g.fillStyle = '#1a1040';
  g.textAlign = 'left';
  g.textBaseline = 'middle';
  const tk = 'JUJUBAS EM PÂNICO   ●   NINGUÉM ESPERAVA POR ISSO   ●   QUEM É O CHEATER?   ●   JOGADORES SOMEM NO MEIO DA PARTIDA   ●   ',
    lt = medir(g, tk, 'Fredoka', 36);
  for (let i = 0; i < 3; i++) g.fillText(tk, 80 - ((t * 230) % lt) + i * lt, 967);
  g.restore();
  // AO VIVO
  if (Math.sin(t * 6) > -0.4) {
    g.fillStyle = '#ff1f3c';
    g.beginPath();
    g.arc(1560, 728, 14, 0, TAU);
    g.fill();
  }
  letreiro(g, 'AO VIVO', 1662, 730, { fonte: 'Fredoka', tam: 40, cor: '#fff' });
  o.rosto?.(g);
}
/** moldura da TV e linhas de tela por cima (quando a câmera entra na TV) */
export function vidroTV(g, t, k = 1) {
  g.save();
  g.globalAlpha = 0.13 * k;
  g.fillStyle = '#000020';
  for (let y = (t * 40) % 5; y < H; y += 5) g.fillRect(0, y, W, 2);
  g.restore();
  g.save();
  g.globalCompositeOperation = 'lighter';
  const y = ((t * 0.27) % 1.3) * H - 160;
  g.fillStyle = grad(g, 0, y, 0, y + 200, [
    [0, 'rgba(140,190,255,0)'],
    [0.5, `rgba(140,190,255,${0.08 * k})`],
    [1, 'rgba(140,190,255,0)'],
  ]);
  g.fillRect(0, y, W, 200);
  g.restore();
  g.fillStyle = gradR(g, W / 2, H / 2, 600, 1180, [
    [0, 'rgba(0,0,30,0)'],
    [1, `rgba(0,0,30,${0.75 * k})`],
  ]);
  g.fillRect(0, 0, W, H);
}
export const imgTV = (t, o) => {
  const [c, g] = tela('tvpeq', 640, 360);
  g.scale(640 / W, 360 / H);
  plantao(g, t, o);
  return c;
};
