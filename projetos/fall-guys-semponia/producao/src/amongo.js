// AMONGO (o cheater): corpo laranja, visor azul, sorriso serrilhado, mochila e o bloco amarelo na cabeça.
// Proporções medidas no desenho original (270 unidades de altura).
import { Path2D, TAU, TINTA, lerp, casco, cascoSuave, amostrar, arred, suave, misturar, sombraDe, m3, v3, multi, ruido } from './nucleo.js';
import { Vista, ik, cadeia, capsula, peca, linha, membro, anel, mao } from './boneco.js';

export const COR_A = { corpo: '#FF8903', visor: '#02BDFF', bloco: '#FFE103' };

export const BASE_A = {
  raiz: [0, 0, 0],
  est: 1,
  incl: 0,
  lado: 0,
  olhar: 0, // giro do visor além do corpo
  pE: [-44, 0, 0],
  pD: [38, 0, 0],
  bE: null,
  bD: null, // mãos: posição a partir do ombro; null = punho no corpo (como no desenho)
  cotE: [-1, 0.6, -0.3],
  cotD: [1, 0.6, -0.3],
  maoE: 'punhoA',
  maoD: 'punhoA',
  angE: 0,
  angD: 0,
  rosto: { olho: 'mau', boca: 'serrada', abre: 0.5, px: 0, py: 0 },
  bloco: 0,
};
export const poseA = (...ps) =>
  ps.reduce((a, b) => {
    const o = { ...a };
    for (const k in b) o[k] = b[k] && typeof b[k] === 'object' && !Array.isArray(b[k]) && a[k] ? { ...a[k], ...b[k] } : b[k];
    return o;
  }, BASE_A);
export const entreA = (a, b, k) => misturar(a, b, k);

export function andarA(f, passada = 34, altura = 26) {
  const p = (q) => {
    q = ((q % 1) + 1) % 1;
    return q < 0.5 ? [lerp(passada, -passada, q * 2), 0] : [lerp(-passada, passada, q * 2 - 1), -altura * Math.sin(Math.PI * (q * 2 - 1))];
  };
  const [zE, yE] = p(f),
    [zD, yD] = p(f + 0.5);
  return { pE: [-44, yE, zE], pD: [38, yD, zD], raiz: [0, -Math.abs(Math.sin(TAU * f)) * 7, 0], lado: Math.sin(TAU * f) * 0.05 };
}

const PERFIL = amostrar(
  [
    [-270, 2],
    [-267, 22],
    [-260, 38],
    [-248, 53],
    [-230, 66],
    [-208, 75],
    [-182, 80],
    [-140, 80.5],
    [-104, 79],
    [-76, 74],
    [-60, 62],
  ],
  24,
);
const FI = 1.1; // abertura do visor em ângulo

/** punho gordinho do desenho original */
function punhoA(g, x, y, ang, e, lado, o) {
  g.save();
  g.translate(x, y);
  g.rotate(ang);
  g.scale(e, e * lado);
  const p = [
    [-29, 4],
    [-24, -14],
    [-10, -25],
    [6, -27],
    [18, -22.5],
    [23, -17],
    [26, -9, 0],
    [29.5, -3.5],
    [26.5, 2],
    [28, 9],
    [29.5, 15],
    [25, 26],
    [14, 31],
    [6, 28.5],
    [2, 26],
    [-4, 33],
    [-15, 31.5],
    [-23, 25],
    [-29, 19],
  ];
  const c = suave(p);
  const ca = Math.cos(-ang),
    sa = Math.sin(-ang),
    L = o.luz;
  peca(g, c, { ...o, luz: [L[0] * ca - L[1] * sa, (L[0] * sa + L[1] * ca) * lado], lw: o.lw / e });
  const lw = (o.lw / e) * 0.95;
  linha(
    g,
    [
      [18.5, -22.5],
      [21, -16.5],
      [15, -17.5],
    ],
    lw,
    o.tinta,
  );
  linha(
    g,
    [
      [26, 2],
      [16.5, 2.4],
    ],
    lw,
    o.tinta,
  );
  linha(
    g,
    [
      [5, 27.5],
      [2.5, 18.5],
      [1.6, 25],
    ],
    lw,
    o.tinta,
  );
  g.restore();
}

/** rosto no visor. F(a,b) leva coordenadas do visor (-1..1) para a tela */
export function rostoA(g, F, r, o, lado = 1) {
  const lw = o.lw,
    tinta = o.tintaRosto ?? '#0b0710',
    X = (a) => a * lado;
  const P = (a, b) => F(X(a), b);
  const cam = (pts, k = 1 / 6) =>
    suave(
      pts.map((q) => {
        const z = P(q[0], q[1]);
        return q[2] ? [z[0], z[1], 1] : [z[0], z[1]];
      }),
      true,
      k,
    );
  const branco = o.branco ?? '#ffffff';
  // ---- olhos
  const olho = r.olho ?? 'mau',
    dx = r.px ?? 0,
    dy = r.py ?? 0;
  if (olho === 'mau' || olho === 'furia') {
    for (const s of [-1, 1]) {
      const cx = 0.02 + s * 0.165 + dx * 0.12,
        cy = -0.06 + dy * 0.1;
      const c = cam([
        [cx - s * 0.115, cy - 0.12, 1],
        [cx + s * 0.125, cy - 0.27, 1],
        [cx + s * 0.145, cy + 0.02],
        [cx + s * 0.05, cy + 0.23],
        [cx - s * 0.06, cy + 0.2],
        [cx - s * 0.125, cy + 0.02],
      ]);
      if (olho === 'furia') {
        g.fillStyle = '#ff1530';
        g.fill(c);
        g.lineWidth = lw * 0.7;
        g.strokeStyle = tinta;
        g.stroke(c);
      } else {
        g.fillStyle = tinta;
        g.fill(c);
      }
      const b = new Path2D(),
        q = [P(cx - s * 0.13, cy - 0.1), P(cx + s * 0.05, cy - 0.23), P(cx + s * 0.22, cy - 0.44), P(cx + s * 0.4, cy - 0.38)];
      b.moveTo(q[0][0], q[0][1]);
      b.bezierCurveTo(q[1][0], q[1][1], q[2][0], q[2][1], q[3][0], q[3][1]);
      g.lineWidth = lw * 1.35;
      g.strokeStyle = tinta;
      g.lineCap = 'round';
      g.stroke(b);
      linha(g, [P(cx - s * 0.1, cy - 0.08), P(cx - s * 0.09, cy - 0.36)], lw * 0.9, tinta);
    }
  } else if (olho === 'susto') {
    for (const s of [-1, 1]) {
      const c = P(0.02 + s * 0.2, -0.12),
        a = P(0.02 + s * 0.2 + 0.17, -0.12),
        b = P(0.02 + s * 0.2, 0.16);
      const rx = Math.abs(a[0] - c[0]),
        ry = Math.abs(b[1] - c[1]);
      g.beginPath();
      g.ellipse(c[0], c[1], rx, ry, 0, 0, TAU);
      g.fillStyle = branco;
      g.fill();
      g.lineWidth = lw;
      g.strokeStyle = tinta;
      g.stroke();
      g.beginPath();
      g.arc(c[0] + dx * rx * 0.4, c[1] + dy * ry * 0.4, rx * 0.24, 0, TAU);
      g.fillStyle = tinta;
      g.fill();
      linha(g, [P(0.02 + s * 0.08, -0.62), P(0.02 + s * 0.36, -0.5)], lw * 1.3, tinta);
    }
  } else if (olho === 'riso') {
    for (const s of [-1, 1]) {
      const a = P(0.02 + s * 0.36, 0.0),
        m = P(0.02 + s * 0.2, -0.42),
        b = P(0.02 + s * 0.06, -0.02);
      g.beginPath();
      g.moveTo(a[0], a[1]);
      g.quadraticCurveTo(m[0], m[1], b[0], b[1]);
      g.lineWidth = lw * 1.6;
      g.strokeStyle = tinta;
      g.lineCap = 'round';
      g.stroke();
      linha(g, [P(0.02 + s * 0.08, -0.3), P(0.02 + s * 0.36, -0.5)], lw * 1.3, tinta);
    }
  } else if (olho === 'x') {
    for (const s of [-1, 1])
      for (const d of [-1, 1]) linha(g, [P(0.02 + s * 0.2 - 0.12, -0.08 - 0.17 * d), P(0.02 + s * 0.2 + 0.12, -0.08 + 0.17 * d)], lw * 1.5, tinta);
  }
  // ---- boca
  const boca = r.boca ?? 'serrada',
    ab = r.abre ?? 0.5;
  const zig = (fora, dentro, n, k0 = 0.03, k1 = 0.97) => {
    // dentes: linha em zigue-zague entre a borda de fora e a de dentro
    const em = (l, u) => {
      const m = (l.length - 1) * u,
        i = Math.min(l.length - 2, Math.floor(m)),
        f = m - i;
      return P(lerp(l[i][0], l[i + 1][0], f), lerp(l[i][1], l[i + 1][1], f));
    };
    const pts = [];
    for (let i = 0; i <= n; i++) pts.push(em(i % 2 ? fora : dentro, lerp(k0, k1, i / n)));
    linha(g, pts, lw * 0.85, tinta);
  };
  if (boca === 'serrada') {
    const fora = [
      [-0.5, -0.21],
      [-0.62, -0.04],
      [-0.69, 0.18],
      [-0.695, 0.42],
      [-0.65, 0.68],
      [-0.52, 0.87],
      [-0.34, 0.95],
      [-0.12, 0.94],
      [0.06, 0.83],
      [0.17, 0.68],
    ];
    const den = [
      [-0.44, -0.19],
      [-0.43, 0.03],
      [-0.36, 0.22],
      [-0.25, 0.4],
      [-0.1, 0.53],
      [0.04, 0.575],
      [0.17, 0.575],
    ];
    const c = cam([...fora, [0.19, 0.6], ...den.slice(0, -1).reverse()]);
    g.fillStyle = branco;
    g.fill(c);
    g.lineWidth = lw * 1.05;
    g.strokeStyle = tinta;
    g.lineJoin = 'round';
    g.stroke(c);
    zig(fora, den, 11);
  } else if (boca === 'risada') {
    const h = 0.3 + ab * 0.42;
    const cima = [
      [-0.66, 0.12],
      [-0.42, 0.24],
      [-0.1, 0.3],
      [0.24, 0.26],
      [0.5, 0.12],
    ];
    const c = cam([
      [-0.66, 0.1, 1],
      ...cima.slice(1, -1),
      [0.5, 0.1, 1],
      [0.44, 0.2 + h * 0.7],
      [0.18, 0.24 + h],
      [-0.2, 0.26 + h * 1.05],
      [-0.52, 0.2 + h * 0.74],
    ]);
    g.fillStyle = '#2b0418';
    g.fill(c);
    g.save();
    g.clip(c);
    const l = P(-0.05, 0.36 + h),
      lx = P(0.25, 0.36 + h),
      ly = P(-0.05, 0.36 + h * 1.35);
    g.beginPath();
    g.ellipse(l[0], l[1], Math.abs(lx[0] - l[0]), Math.abs(ly[1] - l[1]) + lw * 3, 0, 0, TAU);
    g.fillStyle = '#c2204a';
    g.fill();
    // presas de cima e de baixo
    const dente = (a0, a1, b0, dir, tam) => {
      const p = [P(a0, b0), P(a1, b0), P((a0 + a1) / 2, b0 + dir * tam)];
      g.beginPath();
      p.forEach((q, i) => (i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])));
      g.closePath();
      g.fillStyle = branco;
      g.fill();
      g.lineWidth = lw * 0.7;
      g.strokeStyle = tinta;
      g.stroke();
    };
    for (let i = 0; i < 7; i++) {
      const a = -0.66 + i * 0.166;
      const y = 0.1 + 0.2 * (1 - ((i - 3) / 3.6) ** 2);
      dente(a, a + 0.166, y, 1, 0.12 + h * 0.18);
    }
    for (let i = 0; i < 6; i++) {
      const a = -0.52 + i * 0.16;
      const y = 0.3 + h * (1 - ((i - 2.5) / 3.4) ** 2 * 0.5);
      dente(a, a + 0.16, y, -1, 0.1 + h * 0.14);
    }
    g.restore();
    g.lineWidth = lw * 1.1;
    g.strokeStyle = tinta;
    g.lineJoin = 'round';
    g.stroke(c);
  } else if (boca === 'raiva') {
    const c = cam([
      [-0.5, 0.42, 1],
      [-0.2, 0.3],
      [0.15, 0.3],
      [0.45, 0.42, 1],
      [0.42, 0.72, 1],
      [0.15, 0.66],
      [-0.2, 0.66],
      [-0.46, 0.74, 1],
    ]);
    g.fillStyle = branco;
    g.fill(c);
    g.lineWidth = lw * 1.1;
    g.strokeStyle = tinta;
    g.stroke(c);
    const pts = [];
    for (let i = 0; i <= 10; i++) pts.push(P(-0.48 + i * 0.093, i % 2 ? 0.44 : 0.6));
    linha(g, pts, lw * 0.85, tinta);
  } else if (boca === 'susto') {
    const c = new Path2D();
    for (let i = 0; i <= 6; i++) {
      const q = P(-0.4 + i * 0.13, 0.5 + (i % 2 ? 0.1 : -0.06) + ruido(o.t * 12, i) * 0.03);
      i ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1]);
    }
    g.lineWidth = lw * 1.5;
    g.strokeStyle = tinta;
    g.lineCap = 'round';
    g.lineJoin = 'round';
    g.stroke(c);
  }
}

/** o = {x, y (chão), s, yaw, pitch, roll, luz, tom, t, brilhoRosto} */
export function amongo(g, P, op = {}) {
  const { x = 0, y = 0, s = 1, yaw = 0.25, pitch = 0, roll = 0, persp = 1200, piv = [0, -135, 0], luz = [-0.62, -0.78], tom = null, t = 0 } = op;
  const f = tom ?? ((c) => c);
  const o = { f, s: (c, k = 0.42) => f(sombraDe(c, k)), L: luz, lw: op.lw ?? 2.5, tinta: op.tinta ?? TINTA, t, branco: op.brancoRosto };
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
  const est = P.est ?? 1,
    lg = 1 / Math.sqrt(est);
  const Mt = multi(m3.rx(P.incl), m3.rz(P.lado)),
    pe = v3.add(P.raiz, [0, -56, 0]);
  const T = (p) => v3.add(pe, m3.ap(Mt, [p[0] * lg, (p[1] + 56) * est, p[2] * lg]));
  const lado = Math.sign(yaw + (P.olhar ?? 0) || 1);
  const ax = (r) => m3.ap(V.R, m3.ap(Mt, [r * lg, 0, 0])),
    az = (r) => m3.ap(V.R, m3.ap(Mt, [0, 0, r * lg * 0.8]));
  // mochila: sempre um pouco à mostra do lado de trás
  const ym = lado * Math.max(Math.abs(yaw), 1.12) - yaw;
  const cm = [-Math.sin(ym) * 96, -114, -Math.cos(ym) * 84];
  const Mm = m3.ry(ym);
  const cz = [];
  for (const dx of [-26, 26]) for (const dy of [-55, 55]) for (const dz of [-30, 30]) cz.push(V.p(T(v3.add(cm, m3.ap(Mm, [dz * 0.9, dy, dx])))));
  const moch = arred(casco(cz), 9);
  const oLar = { cor: f(COR_A.corpo), som: o.s(COR_A.corpo), luz: [luz[0] * 16, luz[1] * 8], lw: o.lw, tinta: o.tinta };
  const desMoch = () => peca(g, moch, { ...oLar, luz: [luz[0] * 8, luz[1] * 8] });
  // bloco amarelo na cabeça
  const cb = [lado * -56, -258 - (P.bloco ?? 0), -18],
    Rb = multi(m3.rz(lado * -0.42), m3.ry(0.2));
  const cb8 = [];
  for (const a of [-30, 30]) for (const b of [-31, 31]) for (const c of [-22, 22]) cb8.push(V.p(T(v3.add(cb, m3.ap(Rb, [a, b, c])))));
  const bloco = arred(casco(cb8), 13);
  const desBloco = () => peca(g, bloco, { cor: f(COR_A.bloco), som: f('#e08a00'), luz: [luz[0] * 9, luz[1] * 9], lw: o.lw, tinta: o.tinta });
  const Vm = V.v(T(cm))[2],
    Vc = V.v(T([0, -114, 0]))[2];
  if (Vm < Vc) desMoch();
  desBloco();
  // braços
  const ombro = (k) => V.v(T([k * 72, -138, 4]));
  const bracos = [-1, 1]
    .map((k) => {
      const h = k < 0 ? P.bE : P.bD;
      if (!h) return null;
      const S = ombro(k),
        Hd = Array.isArray(h) ? V.v(T(v3.add([k * 72, -138, 4], h))) : h.tela ? [h.tela[0], h.tela[1], h.z ?? 60] : V.v(h.corpo);
      const El = ik(S, Hd, 46, 46, m3.ap(V.R, k < 0 ? P.cotE : P.cotD), 6);
      return { k, S, El, Hd, z: (El[2] + Hd[2] * 1.5) / 2.5 };
    })
    .filter(Boolean);
  const desBraco = (b) => {
    const m = membro(V, b.S, b.El, b.Hd, 15, 14, 13.5),
      h = V.t(b.Hd),
      e2 = V.t(b.El),
      ang = Math.atan2(h[1] - e2[1], h[0] - e2[0]);
    peca(g, cadeia(m), { ...oLar, luz: [luz[0] * 8, luz[1] * 7] });
    const tipo = b.k < 0 ? P.maoE : P.maoD,
      ex = (b.k < 0 ? P.angE : P.angD) ?? 0,
      oh = { ...oLar, luz: [luz[0] * 8, luz[1] * 9], lw: o.lw };
    if (tipo === 'punhoA')
      punhoA(
        g,
        h[0] + Math.cos(ang) * 14 * h[2],
        h[1] + Math.sin(ang) * 14 * h[2],
        ang + ex + (b.k < 0 ? 0 : 0),
        h[2] * (P.maoEsc ?? 0.86),
        b.k < 0 ? 1 : -1,
        oh,
      );
    else mao(g, tipo, h[0], h[1], ang + ex, h[2] * 1.75 * (P.maoEsc ?? 1), b.k < 0 ? 1 : -1, { ...oh, lw: o.lw });
  };
  bracos.filter((b) => b.z < Vc - 10).forEach(desBraco);
  // corpo + pernas numa forma só
  const c = cascoSuave(
    PERFIL.flatMap(([py, r]) => anel(V, V.v(T([0, py, 0])), ax(r), az(r), 22, 2.15)),
    60,
  );
  for (const p of [P.pE, P.pD]) {
    const q = [Math.sign(p[0]) * 47, -112, 0],
      a = V.p(T(q)),
      b = V.p(v3.add([p[0], p[1] - 31, p[2]], [0, 0, 0])),
      d = V.p([p[0], p[1] - 29, p[2] + 5]);
    capsula(c, [a[0], a[1], 31 * a[2] * lg], [b[0], b[1], 30 * b[2]]);
    capsula(c, [b[0], b[1], 30 * b[2]], [d[0], d[1], 29 * d[2]]);
  }
  peca(g, c, oLar);
  // risca entre as pernas quando uma cobre a outra
  // visor
  const og = P.olhar ?? 0;
  const sup = (a, b, k = 1) => {
    // ponto na superfície do visor
    let fi = a * FI + og;
    const tot = fi + yaw;
    const lim = 1.42;
    if (Math.abs(tot) > lim) fi = Math.sign(tot) * lim - yaw;
    const yy = -190 + b * 56,
      r = 80.5 * k * (1 - 0.16 * Math.max(0, -b) ** 2.2);
    return V.p(T([Math.sin(fi) * r, yy, Math.cos(fi) * r * 0.82]));
  };
  const frente = Math.cos(yaw + og) > -0.25;
  if (frente) {
    const pv = [];
    for (let i = 0; i < 36; i++) {
      const a = (i / 36) * TAU,
        co = Math.cos(a),
        si = Math.sin(a),
        n = 2 / 2.35;
      pv.push(sup(Math.sign(co) * Math.abs(co) ** n, Math.sign(si) * Math.abs(si) ** n));
    }
    const vis = suave(pv.map((q) => [q[0], q[1]]));
    peca(g, vis, { cor: f(COR_A.visor), som: f('#0077c8'), luz: [luz[0] * 8, luz[1] * 9], lw: o.lw, tinta: o.tinta });
    g.save();
    g.clip(vis);
    // brilho do vidro
    g.globalAlpha *= 0.55;
    g.fillStyle = f('#b9f2ff');
    const h0 = sup(lado * -0.1 + 0.55, -0.6),
      h1 = sup(lado * -0.1 + 0.78, -0.2);
    const cc = new Path2D();
    capsula(cc, [h0[0], h0[1], 5.2], [h1[0], h1[1], 3.6]);
    g.fill(cc);
    g.restore();
    if (op.brilhoRosto) {
      g.save();
      g.globalCompositeOperation = 'lighter';
      const q = sup(0, 0);
      const gr = g.createRadialGradient(q[0], q[1], 0, q[0], q[1], 120);
      gr.addColorStop(0, `rgba(120,230,255,${0.7 * op.brilhoRosto})`);
      gr.addColorStop(1, 'rgba(0,80,200,0)');
      g.fillStyle = gr;
      g.fillRect(q[0] - 130, q[1] - 130, 260, 260);
      g.restore();
    }
    rostoA(g, sup, P.rosto, { ...o, tintaRosto: op.tintaRosto }, P.ladoBoca ?? lado);
  }
  if (Vm >= Vc) desMoch();
  // punho junto do corpo (pose do desenho)
  if (!P.bE && frente) {
    const q = V.p(T([lado * -50, -88, 58]));
    punhoA(g, q[0], q[1], lado > 0 ? 0 : Math.PI, 1.0, lado > 0 ? 1 : -1, { ...oLar, luz: [luz[0] * 8, luz[1] * 9], lw: o.lw });
  }
  bracos
    .filter((b) => b.z >= Vc - 10)
    .sort((a, b) => a.z - b.z)
    .forEach(desBraco);
  g.restore();
}

/** só olhos e sorriso brilhando no escuro */
export function rostoNoEscuro(g, x, y, s, r, alfa, op = {}) {
  g.save();
  g.translate(x, y);
  g.scale(s, s);
  g.globalAlpha *= alfa;
  const F = (a, b) => [a * 67, b * 56];
  rostoA(g, F, r, { lw: 2.6, tintaRosto: op.cor ?? '#25d0ff', branco: op.branco ?? '#dff8ff', t: op.t ?? 0 }, op.lado ?? 1);
  g.restore();
}
