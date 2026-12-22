// Logo do título em vetor: letras, volume em perspectiva, "palitos" coloridos, faixa do nome e o selo "O FILME".
// As medidas das letras vêm do logo de referência (folha de 420 x 386).
import { Path2D, TAU, TINTA, clamp, lerp, grad, arred, suave, poli, circ, E, fixo } from './nucleo.js';
import { capsula, linha } from './boneco.js';
import { letreiro, letras, medir } from './fx.js';

const CX = 210,
  CY = 192,
  FUGA = [203, 205],
  FUNDO = 0.3;
const reta = (p, r = 4.2) => arred(p, r);
/** cada letra: [caminho, centro x, centro y, tipo (0 azul, 1 rosa), brilhos] */
export const LETRAS = [
  [
    reta([
      [46, 47.7],
      [127, 47.7],
      [127, 86.5],
      [86, 86.5],
      [86, 114],
      [124, 114],
      [124, 153],
      [87, 153],
      [87, 242],
      [46, 242],
    ]),
    86,
    150,
    0,
    [
      [52, 52, 119, 52],
      [89, 117.6, 117, 118.4],
    ],
  ],
  [
    reta([
      [146.7, 47.7],
      [193.5, 47.7],
      [227.3, 242],
      [190, 242],
      [180, 204],
      [160, 204],
      [150, 242],
      [113.3, 242],
    ]),
    171,
    150,
    0,
    [[152, 52, 188, 52]],
  ],
  [
    reta([
      [234, 47.7],
      [273, 47.7],
      [273, 202.5],
      [301.5, 202.5],
      [301.5, 242],
      [234, 242],
    ]),
    264,
    150,
    0,
    [
      [240, 52, 267, 52],
      [277, 207, 296, 207],
    ],
  ],
  [
    reta([
      [306.5, 47.7],
      [346, 47.7],
      [346, 202.5],
      [374, 202.5],
      [374, 242],
      [306.5, 242],
    ]),
    338,
    150,
    0,
    [
      [312, 52, 340, 52],
      [350, 207, 368, 207],
    ],
  ],
  [
    suave([
      [123.3, 256, 1],
      [115, 250],
      [100, 245],
      [85, 243.7],
      [68.3, 248.3],
      [55, 260],
      [47.7, 276.7],
      [46, 293.3],
      [49.3, 311.7],
      [59.3, 325],
      [73.3, 333.3],
      [88.3, 336],
      [106.7, 333.3],
      [121, 328.6],
      [124, 324, 1],
      [124, 284, 1],
      [121.5, 282, 1],
      [90, 282, 1],
      [87.7, 285, 1],
      [87.7, 299, 1],
      [90, 301.8, 1],
      [101.7, 301.8, 1],
      [101.7, 311.7, 1],
      [95, 312.7],
      [83.3, 310],
      [75, 300],
      [72.3, 288.3],
      [75, 276.7],
      [83.3, 268.3],
      [95, 266.7],
      [106.7, 270],
      [112.6, 272.6, 1],
    ]),
    85,
    292,
    1,
    [
      [55, 268, 62, 256, 76, 249.4],
      [92, 285.5, 119, 285.5],
    ],
  ],
  [
    suave([
      [139, 246, 1],
      [160.4, 246, 1],
      [162.7, 249, 1],
      [162.7, 280, 1],
      [162.9, 297],
      [165.6, 306.7],
      [176.7, 312],
      [187.8, 306.7],
      [190.5, 297],
      [190.7, 280, 1],
      [190.7, 249, 1],
      [193, 246, 1],
      [214.6, 246, 1],
      [217, 249, 1],
      [217, 280, 1],
      [216.6, 298],
      [213, 315],
      [201.7, 330],
      [176.7, 336],
      [151.7, 330],
      [140.4, 315],
      [137, 298],
      [136.7, 280, 1],
      [136.7, 249, 1],
    ]),
    177,
    292,
    1,
    [
      [141, 250, 158, 250],
      [195, 250, 212, 250],
    ],
  ],
  [
    reta(
      [
        [227.3, 246],
        [256, 246],
        [270.7, 269.3],
        [285, 246],
        [312.7, 246],
        [285, 290],
        [285, 335.4],
        [255, 335.4],
        [255, 290],
      ],
      3.6,
    ),
    270,
    292,
    1,
    [
      [234, 249.6, 253, 249.6],
      [289, 249.6, 306, 249.6],
    ],
  ],
  [
    suave([
      [369.3, 259.3],
      [361.7, 250],
      [345, 244.6],
      [328.3, 248.3],
      [316.7, 260],
      [313.8, 271.7],
      [316.7, 283.3],
      [328.3, 295],
      [343.3, 301.7],
      [348.4, 308.3],
      [345, 313.4],
      [335, 313.4],
      [322.7, 309, 1],
      [317, 312],
      [312.3, 321.7, 1],
      [320, 330],
      [336.7, 335.6],
      [353.3, 333.6],
      [366.7, 325],
      [373.4, 310],
      [370, 293.3],
      [358.3, 281.7],
      [343.3, 273.3],
      [338.3, 268.3],
      [341.7, 265],
      [351.7, 265],
      [360, 268.4, 1],
      [366, 266],
    ]),
    343,
    292,
    1,
    [
      [318, 268, 322, 258, 332, 252],
      [315.4, 321, 318.6, 315.6, 322.6, 313.6],
    ],
  ],
];
/** palitos coloridos a 45 graus: ponta de cima, ponta de baixo, cor */
const PALITOS = [
  [[138, 45.7], [29.3, 156], '#ffcc52'],
  [[237, 29.3], [30.7, 236], '#0080e4'],
  [[307.3, 41], [45.7, 303], '#01acef'],
  [[329, 99], [107.3, 321], '#f86e56'],
  [[379, 132], [154, 357], '#ffcc52'],
  [[391, 202], [246, 347], '#fb2178'],
];
const TRACOS = [
  [24.7, 36, 0.66],
  [199, 20, 1.5],
  [380, 30.7, -0.45],
  [10.7, 177, -0.1],
  [395, 173, 0.06],
  [25, 343, -0.45],
  [202.7, 363, 1.5],
  [385.7, 338.7, 0.6],
];

/** miolo do volume: fecha as frestas entre as letras quando todas já estão no lugar */
const MIOLO = [
  poli([
    [86, 86],
    [126, 66],
    [143, 70],
    [171, 200],
    [214, 164],
    [236, 150],
    [272, 100],
    [307, 56],
    [320, 200],
    [320, 243],
    [70, 243],
  ]),
  poli([
    [60, 240],
    [366, 240],
    [343, 266],
    [330, 298],
    [313, 322],
    [285, 291],
    [285, 332],
    [256, 329],
    [216, 290],
    [212, 312],
    [177, 330],
    [141, 312],
    [137, 308],
    [124, 325],
    [66, 312],
  ]),
];
/** desenha as letras. anim(i) devolve {dx, dy, esc, ang, alfa} (em medidas do logo) ou null (ainda não apareceu) */
function camadas(g, anim, passos = 14) {
  const todas = LETRAS.map((l, i) => [l, anim ? anim(i) : {}]).filter((q) => q[1]);
  const em = (l, m, f) => {
    g.save();
    if (m.alfa != null) g.globalAlpha *= m.alfa;
    g.translate(l[1] + (m.dx ?? 0), l[2] + (m.dy ?? 0));
    if (m.ang) g.rotate(m.ang);
    g.scale(m.escX ?? m.esc ?? 1, m.esc ?? 1);
    g.translate(-l[1], -l[2]);
    f();
    g.restore();
  };
  const volume = (l, f) => {
    for (let k = passos; k >= 0; k--) {
      const e = 1 - (FUNDO * k) / passos;
      g.save();
      g.translate(FUGA[0], FUGA[1]);
      g.scale(e, e);
      g.translate(-FUGA[0], -FUGA[1]);
      f(e);
      g.restore();
    }
  };
  g.lineJoin = 'round';
  const roxo = grad(g, 0, 47, 0, 330, [
    [0, '#0a7ba6'],
    [0.38, '#40539a'],
    [0.66, '#8f1d8a'],
    [0.84, '#b8007e'],
    [1, '#a80078'],
  ]);
  for (const [l, m] of todas)
    em(l, m, () =>
      volume(l, (e) => {
        g.strokeStyle = '#1b0a44';
        g.lineWidth = 17 / e;
        g.stroke(l[0]);
      }),
    );
  for (const [l, m] of todas)
    em(l, m, () =>
      volume(l, (e) => {
        g.strokeStyle = '#ffffff';
        g.lineWidth = 12 / e;
        g.stroke(l[0]);
      }),
    );
  if (!anim) {
    g.fillStyle = roxo;
    for (const c of MIOLO) g.fill(c);
  }
  for (const [l, m] of todas)
    em(l, m, () =>
      volume(l, () => {
        g.fillStyle = roxo;
        g.fill(l[0]);
      }),
    );
  for (const [l, m] of todas)
    em(l, m, () => {
      const az = !l[3];
      g.fillStyle = az
        ? grad(g, 0, 47, 0, 242, [
            [0, '#86eaee'],
            [0.5, '#5fe1e6'],
            [1, '#38dade'],
          ])
        : grad(g, 0, 244, 0, 336, [
            [0, '#ff7cc4'],
            [0.45, '#fb58b0'],
            [1, '#f83aa2'],
          ]);
      g.fill(l[0]);
      g.lineWidth = 2;
      g.strokeStyle = az ? '#22d2da' : '#ff3a9e';
      g.stroke(l[0]);
      for (const b of l[4]) {
        const c = new Path2D();
        c.moveTo(b[0], b[1]);
        if (b.length === 6) c.quadraticCurveTo(b[2] - 1.5, b[3] - 1, b[4], b[5]);
        else c.lineTo(b[2], b[3]);
        g.lineCap = 'round';
        g.lineWidth = 2.6;
        g.strokeStyle = 'rgba(255,255,255,.55)';
        g.stroke(c);
      }
      if (l === LETRAS[1]) {
        g.fillStyle = '#ffffff';
        g.fill(circ(171, 136.2, 29, 28));
        for (const [x, y] of [
          [159, 143.4],
          [184, 142],
        ]) {
          const o = new Path2D();
          capsula(o, [x, y - 3.6, 3.9], [x + 0.3, y + 3.6, 3.9]);
          g.fillStyle = '#23202c';
          g.fill(o);
          g.fillStyle = 'rgba(255,255,255,.8)';
          g.beginPath();
          g.arc(x - 1, y - 4.6, 1.1, 0, TAU);
          g.fill();
        }
      }
    });
}
const ESC = 2.3,
  PAD_L = 40;
const pronto = () =>
  fixo('logoPronto', Math.round((420 + PAD_L * 2) * ESC), Math.round((386 + PAD_L * 2) * ESC), (g) => {
    g.scale(ESC, ESC);
    g.translate(PAD_L, PAD_L);
    camadas(g, null, 60);
  });

/** logo inteiro. palitos/tracos = 0..1 (aparecendo). (x, y) é o centro das letras */
export function logo(g, x, y, s, { anim = null, palitos = 0, tracos = 0, t = 0, giro = 0, lampejo = null } = {}) {
  g.save();
  g.translate(x, y);
  g.rotate(giro);
  g.scale(s, s);
  g.translate(-CX, -CY);
  PALITOS.forEach(([a, b, cor], i) => {
    const k = E.outBack(clamp(palitos * 2.2 - i * 0.2));
    if (k <= 0.01) return;
    const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2],
      f = k * (1 + 0.012 * Math.sin(t * 5 + i * 1.3)),
      p = (q) => [lerp(m[0], q[0], f), lerp(m[1], q[1], f), 28.8 * Math.min(1, k * 1.4)],
      c = new Path2D();
    capsula(c, p(a), p(b));
    g.lineWidth = 6;
    g.strokeStyle = '#1b0a44';
    g.stroke(c);
    g.fillStyle = cor;
    g.fill(c);
    g.save();
    g.clip(c);
    g.fillStyle = 'rgba(40,0,90,.16)';
    const q = new Path2D(),
      d = p(a),
      e = p(b);
    capsula(q, [d[0] + 13, d[1] + 13, d[2]], [e[0] + 13, e[1] + 13, e[2]]);
    g.fill(q);
    g.restore();
  });
  if (anim) camadas(g, anim);
  else g.drawImage(pronto(), -PAD_L, -PAD_L, 420 + PAD_L * 2, 386 + PAD_L * 2);
  if (lampejo != null && lampejo > 0 && lampejo < 1) {
    const px = lerp(-80, 520, lampejo);
    g.save();
    const c = new Path2D();
    for (const l of LETRAS) c.addPath(l[0]);
    g.clip(c);
    g.fillStyle = 'rgba(255,255,255,.62)';
    g.fill(
      poli([
        [px, 0],
        [px + 34, 0],
        [px - 76, 386],
        [px - 110, 386],
      ]),
    );
    g.fillStyle = 'rgba(255,255,255,.4)';
    g.fill(
      poli([
        [px + 48, 0],
        [px + 60, 0],
        [px - 50, 386],
        [px - 62, 386],
      ]),
    );
    g.restore();
  }
  if (tracos > 0)
    TRACOS.forEach(([a, b, r], i) => {
      const k = clamp(tracos * 1.6 - (i % 3) * 0.18),
        d = (0.5 + 0.5 * Math.sin(t * 7.85 + i * 2.1)) * 5,
        v = [(a - CX) / 230, (b - CY) / 230];
      if (k <= 0) return;
      const l = 7 * k,
        c = Math.cos(r) * l,
        e = Math.sin(r) * l;
      linha(
        g,
        [
          [a + v[0] * d - c, b + v[1] * d - e],
          [a + v[0] * d + c, b + v[1] * d + e],
        ],
        4.4,
        '#ffffff',
      );
    });
  g.restore();
}

/** faixa curva com o nome. k abre a faixa (0..1); letra(i) = 0..1 entrada de cada letra */
export function faixa(g, s, x, y, { k = 1, tam = 78, curva: cv = 34, t = 0, esp = 2, ang = 0 } = {}) {
  if (k <= 0) return;
  const larg = (medir(g, s, 'Titan', tam) + esp * s.length) / 2 + 70,
    L = larg * E.outBack(clamp(k * 1.5)),
    alt = tam * 0.74,
    arco = (u) => cv * (u * u - 0.5) + 3 * Math.sin(t * 2.6 + u * 3),
    N = 26;
  g.save();
  g.translate(x, y);
  g.rotate(ang);
  const borda = (dy, l = L) =>
    Array.from({ length: N + 1 }, (_, i) => {
      const u = (i / N) * 2 - 1;
      return [u * l, arco(u) + dy];
    });
  for (const d of [-1, 1]) {
    const x0 = d * (L - 62),
      y0 = arco(1) + 30,
      x1 = d * (L + 104),
      cauda = poli([
        [x0, y0 - alt],
        [x1, y0 - alt + 12],
        [x1 - d * 46, y0 + 6],
        [x1, y0 + alt + 8],
        [x0, y0 + alt],
      ]);
    g.lineJoin = 'round';
    g.lineWidth = 14;
    g.strokeStyle = TINTA;
    g.stroke(cauda);
    g.fillStyle = '#e8791c';
    g.fill(cauda);
    const dobra = poli([
      [x0, y0 + alt],
      [d * L, arco(1) + alt],
      [x0, arco(1) + alt - 6],
    ]);
    g.lineWidth = 8;
    g.stroke(dobra);
    g.fillStyle = '#7a2a10';
    g.fill(dobra);
  }
  const f = poli([...borda(-alt), ...borda(alt).reverse()]);
  g.lineJoin = 'round';
  g.lineWidth = 22;
  g.strokeStyle = TINTA;
  g.stroke(f);
  g.lineWidth = 10;
  g.strokeStyle = '#ffffff';
  g.stroke(f);
  g.fillStyle = grad(g, 0, -alt - cv / 2, 0, alt + cv / 2, [
    [0, '#ffe76a'],
    [0.5, '#ffd02e'],
    [1, '#ffab1c'],
  ]);
  g.fill(f);
  g.save();
  g.clip(f);
  g.strokeStyle = 'rgba(255,255,255,.75)';
  g.lineWidth = 7;
  g.stroke(poli(borda(-alt + 12), false));
  g.strokeStyle = 'rgba(190,80,0,.4)';
  g.lineWidth = 9;
  g.stroke(poli(borda(alt - 9), false));
  g.restore();
  const n = s.length;
  letras(g, s, 0, 4, { fonte: 'Titan', tam, esp, cor: '#5a168c', bordas: [[7, '#fff6cc']] }, (i) => {
    const e = E.outBack2(clamp((k * 1.9 - 0.45 - (i / n) * 0.7) * 3)),
      u = ((i + 0.5) / n) * 2 - 1;
    return e <= 0.01 ? null : { dy: arco(u * 0.93), ang: (2 * cv * u * 0.93) / L, esc: e };
  });
  g.restore();
}

/** selo "O FILME" em pedaço de película */
export function selo(g, s, x, y, k, { tam = 80, ang = -0.05, t = 0 } = {}) {
  if (k <= 0) return;
  const e = k < 1 ? lerp(2.6, 1, E.inQuad(k)) : 1,
    w = medir(g, s, 'Titan', tam) / 2 + 58,
    h = tam * 0.5 + 34;
  g.save();
  g.globalAlpha *= clamp(k * 2);
  g.translate(x, y);
  g.rotate(ang);
  g.scale(e, e);
  const c = arred(
    [
      [-w, -h],
      [w, -h],
      [w, h],
      [-w, h],
    ],
    14,
  );
  g.lineWidth = 18;
  g.lineJoin = 'round';
  g.strokeStyle = '#ffffff';
  g.stroke(c);
  g.lineWidth = 6;
  g.strokeStyle = TINTA;
  g.stroke(
    arred(
      [
        [-w - 9, -h - 9],
        [w + 9, -h - 9],
        [w + 9, h + 9],
        [-w - 9, h + 9],
      ],
      20,
    ),
  );
  g.fillStyle = grad(g, 0, -h, 0, h, [
    [0, '#2c1470'],
    [1, '#140638'],
  ]);
  g.fill(c);
  g.save();
  g.clip(c);
  const d = (t * 40) % 38;
  for (const q of [-1, 1])
    for (let i = -1; i < w / 19 + 1; i++) {
      g.fillStyle = '#ffffff';
      g.fill(
        arred(
          [
            [-w + i * 38 + d, q * (h - 16) - 7],
            [-w + i * 38 + d + 20, q * (h - 16) - 7],
            [-w + i * 38 + d + 20, q * (h - 16) + 7],
            [-w + i * 38 + d, q * (h - 16) + 7],
          ],
          4,
        ),
      );
    }
  g.restore();
  letreiro(g, s, 0, 3, {
    fonte: 'Titan',
    tam,
    grad: [
      [0, '#fff7c0'],
      [0.55, '#ffd23c'],
      [1, '#ff9a1c'],
    ],
    bordas: [[8, '#7a1c9c']],
  });
  g.restore();
}
