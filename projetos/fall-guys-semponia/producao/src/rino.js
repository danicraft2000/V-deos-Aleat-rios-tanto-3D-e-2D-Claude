// Robô Rino Mal: corpo rosa e amarelo em gomos, esteiras, antena e chifre listrado.
// Coordenadas da imagem de referência (vista de lado, virado para a direita); o chão fica em y = 0.
import { Path2D, TAU, TINTA, lerp, suave, circ, arred, sombraDe, hash } from './nucleo.js';
import { peca, linha, capsula } from './boneco.js';

const R = { rosa: '#FF5CC8', claro: '#FF9BE0', escuro: '#C11F8F', amar: '#FFBB45', metal: '#A9A4E6', metalE: '#6d5f9a', bola: '#FFF07B' };
const O = (l) => l.map((p) => [p[0] - 100, p[1] - 233, p[2]]);

/** faixas de cor dentro de um gomo */
function gomo(g, c, o, faixas) {
  g.lineWidth = o.lw * 2;
  g.strokeStyle = o.tinta;
  g.lineJoin = 'round';
  g.stroke(c);
  g.save();
  g.clip(c);
  g.fillStyle = o.f(R.rosa);
  g.fillRect(-150, -170, 320, 200);
  for (const [cam, cor] of faixas) {
    g.fillStyle = o.f(cor);
    g.fill(cam);
  }
  // sombra de anime por cima das cores
  g.fillStyle = 'rgba(60,0,90,.34)';
  const m = new Path2D();
  m.rect(-400, -400, 800, 800);
  m.addPath(c, { a: 1, b: 0, c: 0, d: 1, e: o.L[0] * 6, f: o.L[1] * 8 });
  g.fill(m, 'evenodd');
  g.fillStyle = 'rgba(255,255,255,.30)';
  g.beginPath();
  g.restore();
}

/**
 * o = {x, y, s, dir, t, roda (giro), incl, cab (inclina a cabeça), olho: 'normal'|'hack', boca (abre), sacode, luz, tom}
 */
export function rino(g, op = {}) {
  const {
    x = 0,
    y = 0,
    s = 3,
    dir = 1,
    roda = 0,
    incl = 0,
    cab = 0,
    olho = 'normal',
    luz = [-0.62, -0.78],
    tom = null,
    t = 0,
    sacode = 0,
    est = 1,
  } = op;
  const f = tom ?? ((c) => c),
    tinta = op.tinta ?? TINTA,
    lw = op.lw ?? 1.15,
    L = [luz[0] * dir, luz[1]];
  const o = { f, L, lw, tinta };
  const pc = (c, cor, k = 3) => peca(g, c, { cor: f(cor), som: f(sombraDe(cor, 0.45)), luz: [L[0] * k, L[1] * k], lw, tinta });
  const v = (i, a) => (sacode ? (hash(Math.floor(t * 40) * 7 + i) - 0.5) * a * sacode : 0);
  g.save();
  g.translate(x, y);
  g.scale(s * dir * est, s / est);
  g.rotate(-incl);
  // antena
  const ba = v(1, 6);
  linha(
    g,
    [
      [-70, -90],
      [-79, -103],
      [-82 + ba, -110],
    ],
    4.4,
    tinta,
  );
  linha(
    g,
    [
      [-70, -90],
      [-79, -103],
      [-82 + ba, -110],
    ],
    2.4,
    f(R.escuro),
  );
  pc(circ(-83 + ba * 1.3, -113, 9.6), R.bola, 2.4);
  // esteira de lá e corpo escuro entre os gomos
  pc(
    arred(
      O([
        [40, 206],
        [98, 206],
        [98, 230],
        [40, 230],
      ]),
      11,
    ),
    '#b07a2c',
    2,
  );
  pc(
    suave(
      O([
        [50, 140],
        [90, 126],
        [125, 136],
        [130, 180],
        [122, 206],
        [60, 208],
        [42, 190],
      ]),
    ),
    R.metalE,
    3,
  );
  const by = v(2, 2.4),
    my = v(3, 3),
    hy = v(4, 3);
  // gomo de trás
  g.save();
  g.translate(0, by);
  gomo(
    g,
    suave(
      O([
        [67, 126.5],
        [50, 127],
        [34, 138],
        [24.5, 158],
        [25, 180],
        [31, 200],
        [37, 208, 1],
        [70, 203, 1],
        [69, 165],
      ]),
    ),
    o,
    [
      [
        suave(
          O([
            [20, 190],
            [31, 168],
            [44, 161.5],
            [74, 160, 1],
            [74, 214, 1],
            [20, 214, 1],
          ]),
        ),
        R.amar,
      ],
      [
        suave(
          O([
            [20, 150],
            [40, 136],
            [74, 133],
            [74, 120],
            [20, 120],
          ]),
        ),
        R.claro,
      ],
    ],
  );
  g.restore();
  // gomo do meio
  g.save();
  g.translate(0, my);
  gomo(
    g,
    suave(
      O([
        [69.5, 168],
        [70, 135],
        [73, 120],
        [87, 115.5],
        [97, 113],
        [106, 109.8],
        [117, 114],
        [124, 124],
        [120.5, 142],
        [121, 190, 1],
        [106, 199],
        [88, 201],
        [71, 194, 1],
      ]),
    ),
    o,
    [
      [
        suave(
          O([
            [66, 163],
            [84, 165.5],
            [104, 161.5],
            [128, 162, 1],
            [128, 212, 1],
            [66, 212, 1],
          ]),
        ),
        R.amar,
      ],
      [
        suave(
          O([
            [66, 136],
            [84, 133],
            [100, 128],
            [128, 129],
            [128, 100],
            [66, 100],
          ]),
        ),
        R.claro,
      ],
    ],
  );
  g.restore();
  // esteira
  const est2 = arred(
    O([
      [33, 203.5],
      [94, 203.5],
      [94, 233],
      [33, 233],
    ]),
    14.5,
  );
  pc(est2, R.amar, 2.6);
  // gominhos da esteira girando
  g.save();
  g.clip(est2);
  g.lineWidth = 1.3;
  g.strokeStyle = f('#b56a12');
  for (let i = 0; i < 9; i++) {
    const u = (((i / 9 + roda * 0.6) % 1) + 1) % 1,
      xx = lerp(-67, -6, u);
    g.beginPath();
    g.moveTo(xx, -30);
    g.lineTo(xx, -26.4);
    g.moveTo(-73 - xx, -3.4);
    g.lineTo(-73 - xx, 0);
    g.stroke();
  }
  g.restore();
  pc(
    arred(
      O([
        [41, 211],
        [87, 211],
        [87, 227],
        [41, 227],
      ]),
      7.5,
    ),
    R.metal,
    1.6,
  );
  const rodinha = (cx, cy, r) => {
    pc(circ(cx - 100, cy - 233, r), R.rosa, 1.6);
    g.save();
    g.translate(cx - 100, cy - 233);
    g.rotate(roda * TAU);
    linha(
      g,
      [
        [-r * 0.5, 0],
        [r * 0.5, 0],
      ],
      1.5,
      f(R.escuro),
    );
    g.restore();
  };
  rodinha(48, 220.5, 6.2);
  rodinha(78, 218, 6.8);
  // cabeça
  g.save();
  g.translate(22, -55 + hy);
  g.rotate(cab);
  g.translate(-22, 55);
  // pescoço metálico
  pc(
    suave(
      O([
        [118, 138],
        [128, 128],
        [134, 170],
        [128, 196],
        [117, 192],
      ]),
    ),
    R.metalE,
    2,
  );
  // chifre
  const ch = suave(
    O([
      [156, 182, 1],
      [167, 178],
      [174, 164],
      [180.5, 148.5, 1],
      [186, 160],
      [187, 178],
      [181, 197],
      [166, 215.5, 1],
    ]),
  );
  g.lineWidth = lw * 2;
  g.strokeStyle = tinta;
  g.stroke(ch);
  g.save();
  g.clip(ch);
  g.fillStyle = f(R.amar);
  g.fillRect(40, -100, 70, 90);
  g.fillStyle = f(R.rosa);
  g.fill(
    suave(
      O([
        [166, 170, 1],
        [178, 172],
        [192, 170, 1],
        [192, 190, 1],
        [180, 187],
        [164, 176, 1],
      ]),
    ),
  );
  g.fillStyle = 'rgba(90,20,60,.30)';
  const mc = new Path2D();
  mc.rect(-300, -300, 600, 600);
  mc.addPath(ch, { a: 1, b: 0, c: 0, d: 1, e: L[0] * 4, f: L[1] * 4 });
  g.fill(mc, 'evenodd');
  g.restore();
  // focinho, mandíbula e crânio
  const bo = op.boca ?? 0;
  if (bo > 0.02) {
    pc(
      suave(
        O([
          [128, 205],
          [150, 214],
          [166, 214, 1],
          [160, 224 + bo * 9],
          [142, 226 + bo * 8],
          [128, 216],
        ]),
      ),
      R.escuro,
      2,
    );
  }
  pc(
    suave(
      O([
        [126, 124.5, 1],
        [146, 128],
        [160, 137],
        [162, 156],
        [158, 176],
        [166, 198],
        [165, 212, 1],
        [150, 222],
        [139, 220],
        [132, 206],
        [127, 192],
        [119, 188],
        [119, 160],
        [122, 140],
      ]),
    ),
    R.rosa,
    4.4,
  );
  g.save();
  g.globalAlpha *= 0.7;
  g.fillStyle = f(R.claro);
  g.fill(
    suave(
      O([
        [127, 127],
        [145, 131],
        [157, 139],
        [150, 143],
        [127, 139],
      ]),
    ),
  );
  g.restore();
  pc(
    suave(
      O([
        [121, 168],
        [131, 161],
        [142, 165],
        [146, 178],
        [140, 190],
        [127, 191],
        [119.5, 182],
      ]),
    ),
    '#f04fbb',
    3,
  );
  // narina soltando vapor é efeito; aqui só o buraco
  pc(circ(151 - 100, 205 - 233, 5, 7, 0.15), '#8c1669', 0);
  // orelha
  pc(
    suave(
      O([
        [146, 138, 1],
        [154, 124],
        [164, 119, 1],
        [168.5, 124],
        [166, 133],
        [158, 139, 1],
      ]),
    ),
    R.rosa,
    2,
  );
  g.fillStyle = f(R.escuro);
  g.fill(
    suave(
      O([
        [152, 135],
        [158, 126],
        [164, 123],
        [164, 130],
        [158, 136],
      ]),
    ),
  );
  // olho
  const ec = circ(146 - 100, 177 - 233, 6.8),
    hack = olho === 'hack';
  if (hack) {
    g.save();
    g.globalCompositeOperation = 'lighter';
    const gr = g.createRadialGradient(46, -56, 0, 46, -56, 26);
    gr.addColorStop(0, 'rgba(255,40,60,.95)');
    gr.addColorStop(1, 'rgba(255,0,40,0)');
    g.fillStyle = gr;
    g.fillRect(16, -86, 60, 60);
    g.restore();
  }
  g.fillStyle = hack ? '#ff2038' : f('#ffffff');
  g.fill(ec);
  g.lineWidth = lw;
  g.strokeStyle = tinta;
  g.stroke(ec);
  g.fillStyle = hack ? '#fff2b0' : tinta;
  g.fill(circ(147.8 - 100, 177 - 233, hack ? 2 : 2.7));
  if (!hack) {
    g.fillStyle = '#fff';
    g.fill(circ(147 - 100, 175.8 - 233, 0.9));
  }
  pc(
    suave(
      O([
        [135, 163, 1],
        [146, 168],
        [160, 180, 1],
        [161, 174],
        [150, 160],
        [138, 158, 1],
      ]),
    ),
    R.escuro,
    1.6,
  );
  g.restore();
  // ombro, perna da frente e rodinha
  pc(
    arred(
      O([
        [95, 201.5],
        [128, 201.5],
        [128, 233],
        [95, 233],
      ]),
      15.5,
    ),
    R.amar,
    2.6,
  );
  pc(
    suave(
      O([
        [98, 196, 1],
        [122, 196, 1],
        [121, 214],
        [118, 225],
        [110, 227],
        [101, 216],
      ]),
    ),
    R.escuro,
    2.4,
  );
  const om = new Path2D();
  capsula(om, [-6, -40, 6.4], [20, -41, 6]);
  pc(om, R.escuro, 2.6);
  rodinha(111, 216, 6.6);
  g.restore();
}

/** de frente, vindo para a câmera */
export function rinoFrente(g, op = {}) {
  const { x = 0, y = 0, s = 3, olho = 'normal', luz = [-0.62, -0.78], tom = null, t = 0, sacode = 0, cab = 0, abaixa = 0, roll = 0 } = op;
  const f = tom ?? ((c) => c),
    tinta = op.tinta ?? TINTA,
    lw = op.lw ?? 1.15,
    L = luz;
  const Q = (l) => l.map((p) => [p[0] - 248, p[1] - 233, p[2]]);
  const pc = (c, cor, k = 3) => peca(g, c, { cor: f(cor), som: f(sombraDe(cor, 0.45)), luz: [L[0] * k, L[1] * k], lw, tinta });
  const v = (i, a) => (sacode ? (hash(Math.floor(t * 40) * 7 + i) - 0.5) * a * sacode : 0);
  g.save();
  g.translate(x + v(9, 3) * s, y + v(8, 2) * s);
  g.scale(s, s);
  g.rotate(roll);
  // esteiras
  for (const k of [-1, 1]) {
    pc(
      arred(
        [
          [k * 9, -33],
          [k * 28, -33],
          [k * 28, 0],
          [k * 9, 0],
        ],
        6,
      ),
      R.amar,
      3,
    );
    g.lineWidth = 1.1;
    g.strokeStyle = f('#b56a12');
    for (let i = 0; i < 4; i++) {
      const yy = -30 + ((((i / 4 + (op.roda ?? 0)) % 1) + 1) % 1) * 30;
      g.beginPath();
      g.moveTo(k * 11, yy);
      g.lineTo(k * 26, yy);
      g.stroke();
    }
  }
  // corpo redondo
  const c = circ(0, -72, 52, 52);
  g.lineWidth = lw * 2;
  g.strokeStyle = tinta;
  g.stroke(c);
  g.save();
  g.clip(c);
  g.fillStyle = f(R.rosa);
  g.fillRect(-60, -130, 120, 120);
  g.fillStyle = f(R.claro);
  g.fill(
    suave(
      Q([
        [190, 150],
        [215, 128],
        [248, 120],
        [281, 128],
        [306, 150],
        [300, 100],
        [196, 100],
      ]),
    ),
  );
  g.fillStyle = f(R.amar);
  for (const k of [-1, 1])
    g.fill(
      suave([
        [k * 54, -78, 1],
        [k * 40, -72],
        [k * 30, -55],
        [k * 20, -20, 1],
        [k * 54, -20, 1],
      ]),
    );
  g.fillStyle = 'rgba(60,0,90,.34)';
  const m = new Path2D();
  m.rect(-300, -300, 600, 600);
  m.addPath(c, { a: 1, b: 0, c: 0, d: 1, e: L[0] * 9, f: L[1] * 9 });
  g.fill(m, 'evenodd');
  g.restore();
  // ombros
  for (const k of [-1, 1]) {
    const p = new Path2D();
    capsula(p, [k * 34, -40, 6], [k * 43, -40, 5.4]);
    pc(p, R.escuro, 2);
    pc(circ(k * 35, -17, 6.5, 9), R.rosa, 2);
  }
  g.save();
  g.translate(0, abaixa);
  g.rotate(cab);
  // cabeça
  for (const k of [-1, 1])
    pc(
      suave([
        [k * 17, -96, 1],
        [k * 22, -110],
        [k * 31, -112, 1],
        [k * 30, -102],
        [k * 24, -92, 1],
      ]),
      R.rosa,
      2,
    );
  pc(
    suave([
      [-27, -86],
      [-20, -94],
      [0, -97],
      [20, -94],
      [27, -86],
      [30, -66],
      [33, -58],
      [26, -40],
      [16, -22],
      [0, -15],
      [-16, -22],
      [-26, -40],
      [-33, -58],
      [-30, -66],
    ]),
    R.rosa,
    6,
  );
  for (const k of [-1, 1])
    pc(
      suave([
        [k * 40, -60],
        [k * 33, -72],
        [k * 24, -66],
        [k * 22, -50],
        [k * 31, -41],
        [k * 39, -48],
      ]),
      '#f04fbb',
      3,
    );
  // olhos
  for (const k of [-1, 1]) {
    const e = circ(k * 24, -57, 8, 6.4, k * 0.25),
      hack = olho === 'hack';
    if (hack) {
      g.save();
      g.globalCompositeOperation = 'lighter';
      const gr = g.createRadialGradient(k * 24, -57, 0, k * 24, -57, 24);
      gr.addColorStop(0, 'rgba(255,40,60,.95)');
      gr.addColorStop(1, 'rgba(255,0,40,0)');
      g.fillStyle = gr;
      g.fillRect(k * 24 - 26, -84, 52, 52);
      g.restore();
    }
    g.fillStyle = hack ? '#ff2038' : f('#fff');
    g.fill(e);
    g.lineWidth = lw;
    g.strokeStyle = tinta;
    g.stroke(e);
    g.fillStyle = hack ? '#fff2b0' : tinta;
    g.fill(circ(k * 21.5, -56, hack ? 1.8 : 2.5));
    pc(
      suave([
        [k * 36, -68, 1],
        [k * 26, -65],
        [k * 12, -51, 1],
        [k * 12, -58],
        [k * 24, -73],
        [k * 35, -76, 1],
      ]),
      R.escuro,
      1.6,
    );
  }
  // chifre
  pc(
    suave([
      [-20, -26],
      [-19, -40],
      [-8, -49],
      [8, -49],
      [19, -40],
      [20, -26],
      [10, -14],
      [-10, -14],
    ]),
    R.escuro,
    2,
  );
  const h = suave([
    [-17, -26],
    [-16, -46],
    [-9, -66],
    [0, -84.5, 1],
    [9, -66],
    [16, -46],
    [17, -26],
    [9, -17],
    [-9, -17],
  ]);
  g.lineWidth = lw * 2;
  g.strokeStyle = tinta;
  g.stroke(h);
  g.save();
  g.clip(h);
  g.fillStyle = f(R.amar);
  g.fillRect(-20, -90, 40, 80);
  g.fillStyle = f(R.rosa);
  g.fill(
    suave([
      [-20, -52, 1],
      [0, -58],
      [20, -52, 1],
      [20, -40, 1],
      [0, -45],
      [-20, -40, 1],
    ]),
  );
  g.fillStyle = 'rgba(90,20,60,.30)';
  const mh = new Path2D();
  mh.rect(-300, -300, 600, 600);
  mh.addPath(h, { a: 1, b: 0, c: 0, d: 1, e: L[0] * 6, f: L[1] * 4 });
  g.fill(mh, 'evenodd');
  g.fillStyle = 'rgba(255,255,255,.5)';
  g.fill(
    suave([
      [-6, -28],
      [-7, -44],
      [-2, -62],
      [-3, -44],
    ]),
  );
  g.restore();
  g.restore();
  g.restore();
}
