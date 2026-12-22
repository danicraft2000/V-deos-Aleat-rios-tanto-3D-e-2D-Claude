// Jujubas coloridas: corpo de ovo, rosto branco torto, braços compridos e pés pontudos (como no desenho rosa).
import { Path2D, TAU, TINTA, lerp, casco, cascoSuave, amostrar, arred, suave, sombraDe, luzDe, m3, v3, multi, hash } from './nucleo.js';
import { Vista, ik, cadeia, capsula, polig, peca, linha, membro, anel, peCorrida } from './boneco.js';

export const CORES_J = ['#C15D7F', '#FFC93C', '#22C7F2', '#5BD94C', '#FF7A2F', '#9B5CFF', '#FF4F9A', '#2F6BFF', '#FF4545', '#17D6B0'];

export const BASE_J = {
  raiz: [0, 0, 0],
  est: 1,
  incl: 0,
  lado: 0,
  giro: 0,
  olhar: 0,
  olharY: 0,
  bE: [-17, 78, 0],
  bD: [17, 78, 0],
  cotE: [-1, 0, -0.3],
  cotD: [1, 0, -0.3],
  pE: [-17, 0, 0],
  pD: [17, 0, 0],
  peE: [-1.3, 0],
  peD: [1.3, 0],
  olho: 'normal',
};
export const poseJ = (...ps) => Object.assign({}, BASE_J, ...ps);

/** visual de cada jujuba: cor, segunda cor, estampa, enfeite */
export function visualJ(i) {
  if (i === 0) return { cor: CORES_J[0], estampa: 'lisa' };
  const c = CORES_J[Math.floor(hash(i * 3 + 1) * CORES_J.length)],
    c2 = CORES_J[Math.floor(hash(i * 3 + 2) * CORES_J.length)];
  const e = ['lisa', 'lisa', 'metade', 'listras', 'bolas', 'barriga'][Math.floor(hash(i * 3 + 3) * 6)];
  const en = ['', '', '', 'festa', 'antena', 'laco', 'topete', 'orelhas'][Math.floor(hash(i * 7 + 5) * 8)];
  return { cor: c, cor2: c === c2 ? '#ffffff' : c2, estampa: e, enfeite: en };
}

export function corridaJ(f, { passada = 34, altura = 26, incl = 0.3 } = {}) {
  const [zE, yE, aE] = peCorrida(f, passada, altura),
    [zD, yD, aD] = peCorrida(f + 0.5, passada, altura),
    b = Math.sin(TAU * f);
  return {
    raiz: [0, -Math.abs(Math.sin(TAU * f + 0.6)) * 9, 0],
    incl,
    lado: b * 0.08,
    giro: b * 0.15,
    est: 1 + Math.cos(TAU * 2 * f) * 0.04,
    pE: [-14, yE, zE],
    pD: [14, yD, zD],
    peE: [-0.2, aE],
    peD: [0.2, aD],
    bE: [-26, 26 + b * 14, 34 * -b],
    bD: [26, 26 - b * 14, 34 * b],
    cotE: [-1, 0.3, -0.6],
    cotD: [1, 0.3, -0.6],
  };
}
export function puloJ(k) {
  // braços para cima
  return { bE: [-22, lerp(60, -78, k), 6], bD: [22, lerp(60, -78, k), 6], est: 1 + k * 0.06 };
}

const PERFIL = amostrar(
  [
    [-200, 1],
    [-197, 13],
    [-190, 21],
    [-178, 30],
    [-162, 37],
    [-145, 41.5],
    [-125, 43],
    [-106, 41],
    [-90, 36],
    [-76, 27],
    [-65, 15.5],
    [-58, 3],
  ],
  24,
);
const ROSTO = [
  [-1, -0.15],
  [-0.835, -0.72],
  [-0.48, -0.98],
  [-0.066, -1],
  [0.37, -0.8],
  [0.8, -0.58],
  [1, -0.05],
  [0.92, 0.5],
  [0.59, 0.9],
  [-0.1, 1],
  [-0.48, 0.857],
  [-0.8, 0.38],
];

export function jujuba(g, P, vis = {}, op = {}) {
  const {
    x = 0,
    y = 0,
    s = 1,
    yaw = 0,
    pitch = 0,
    roll = 0,
    persp = 1000,
    piv = [0, -110, 0],
    luz = [-0.62, -0.78],
    tom = null,
    simples = false,
  } = op;
  const f = tom ?? ((c) => c),
    cor = vis.cor ?? CORES_J[0];
  const lw = op.lw ?? 2.3,
    tinta = op.tinta ?? TINTA;
  g.save();
  g.translate(x, y);
  g.scale(s * (op.sx ?? 1), s * (op.sy ?? 1));
  const V = new Vista({ yaw, pitch, roll, persp, piv });
  const est = P.est ?? 1,
    lg = 1 / Math.sqrt(est);
  const M = multi(m3.ry(P.giro), m3.rx(P.incl), m3.rz(P.lado)),
    pe = v3.add(P.raiz, [0, -62, 0]);
  const T = (p) => v3.add(pe, m3.ap(M, [p[0] * lg, (p[1] + 62) * est, p[2] * lg]));
  const op1 = { cor: f(cor), som: f(sombraDe(cor, 0.42)), lw, tinta };
  // pernas
  const perna = (i) => {
    const p = i ? P.pD : P.pE,
      an = i ? P.peD : P.peE,
      k = i ? 1 : -1;
    const Q = V.v(T([k * 15, -66, 0])),
      A = V.v([p[0], p[1] - 17, p[2]]),
      J = ik(Q, A, 23, 23, m3.ap(V.R, [k * 0.3, 0, 1]));
    const Mp = multi(m3.ry(an[0]), m3.rx(-an[1])),
      pt = [];
    for (const [z, w, h] of [
      [-8, 5, 13],
      [-3, 8, 20],
      [6, 9, 19],
      [16, 8.5, 13],
      [28, 6, 8],
      [40, 2.5, 4.5],
      [46, 0.6, 2],
    ])
      for (const [a, b] of [
        [-w, 17],
        [w, 17],
        [-w * 0.8, 17 - h * 0.7],
        [w * 0.8, 17 - h * 0.7],
        [0, 17 - h],
      ])
        pt.push(V.p(v3.add([p[0], p[1] - 17, p[2]], m3.ap(Mp, [a, b, z]))));
    const c = cadeia(membro(V, Q, J, A, 8.6, 7.4, 7.4, 5));
    polig(c, casco(pt));
    peca(g, c, { ...op1, luz: [luz[0] * 5, luz[1] * 4] });
  };
  const braco = (i) => {
    const h = i ? P.bD : P.bE,
      k = i ? 1 : -1,
      S0 = [k * 36, -138, 0];
    const S = V.v(T(S0)),
      H = Array.isArray(h) ? V.v(T(v3.add(S0, h))) : h.tela ? [h.tela[0], h.tela[1], h.z ?? 20] : V.v(h.corpo);
    const J = ik(S, H, 41, 41, m3.ap(V.R, m3.ap(M, i ? P.cotD : P.cotE)));
    return { z: (J[2] + H[2] * 1.4) / 2.4, d: () => peca(g, cadeia(membro(V, S, J, H, 9.5, 11, 12, 6)), { ...op1, luz: [luz[0] * 6, luz[1] * 5] }) };
  };
  const zc = V.v(T([0, -120, 0]))[2];
  const pz = [
    [V.v(P.pE)[2], 0],
    [V.v(P.pD)[2], 1],
  ].sort((a, b) => a[0] - b[0]);
  const bs = [braco(0), braco(1)].sort((a, b) => a.z - b.z);
  bs.filter((b) => b.z < zc - 3).forEach((b) => b.d());
  pz.forEach(([, i]) => perna(i));
  // corpo
  const an = PERFIL.map(([py, r]) =>
    anel(V, V.v(T([0, py, 0])), m3.ap(V.R, m3.ap(M, [r * lg, 0, 0])), m3.ap(V.R, m3.ap(M, [0, 0, r * lg])), simples ? 12 : 18, 2),
  );
  const c = cascoSuave(an.flat(), simples ? 30 : 46);
  const luzC = [luz[0] * 12, luz[1] * 9];
  // estampa pintada na superfície
  const og = P.olhar ?? 0,
    oy = P.olharY ?? 0;
  const raio = (yy) => {
    for (let i = 1; i < PERFIL.length; i++)
      if (yy <= PERFIL[i][0]) return lerp(PERFIL[i - 1][1], PERFIL[i][1], (yy - PERFIL[i - 1][0]) / (PERFIL[i][0] - PERFIL[i - 1][0]));
    return 4;
  };
  const sup = (fi, yy, k = 1.01) => {
    const r = raio(yy) * k;
    const tot = fi + yaw + P.giro;
    if (Math.abs(tot) > 1.5) fi = Math.sign(tot) * 1.5 - yaw - P.giro;
    return V.p(T([Math.sin(fi) * r, yy, Math.cos(fi) * r]));
  };
  if (vis.estampa && vis.estampa !== 'lisa' && !simples) {
    g.lineWidth = lw * 2;
    g.strokeStyle = tinta;
    g.lineJoin = 'round';
    g.stroke(c);
    g.fillStyle = f(cor);
    g.fill(c);
    g.save();
    g.clip(c);
    g.fillStyle = f(vis.cor2 ?? '#fff');
    const faixa = (y0, y1) => {
      const A = [],
        B = [];
      for (let i = -9; i <= 9; i++) {
        const a = -yaw - P.giro + (i / 9) * 1.5;
        A.push(sup(a, y0, 1.06));
        B.push(sup(a, y1, 1.06));
      }
      g.beginPath();
      A.concat(B.reverse()).forEach((q, i) => (i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])));
      g.closePath();
      g.fill();
    };
    if (vis.estampa === 'metade') faixa(-104, -58);
    else if (vis.estampa === 'listras') {
      faixa(-112, -100);
      faixa(-88, -76);
      faixa(-190, -181);
    } else if (vis.estampa === 'barriga') {
      const q = sup(0, -92),
        a = sup(0.55, -92),
        b = sup(0, -70);
      g.beginPath();
      g.ellipse(q[0], q[1], Math.abs(a[0] - q[0]) + 1, Math.abs(b[1] - q[1]) + 6, 0, 0, TAU);
      g.fill();
    } else if (vis.estampa === 'bolas')
      for (let i = 0; i < 9; i++) {
        const a = hash(i + 5) * TAU,
          yy = -72 - hash(i + 9) * 110;
        if (Math.cos(a + yaw) > 0.05) {
          const q = sup(a, yy);
          g.beginPath();
          g.arc(q[0], q[1], 5.4, 0, TAU);
          g.fill();
        }
      }
    // sombra por cima da estampa
    g.fillStyle = 'rgba(40,0,70,.30)';
    const m = new Path2D();
    m.rect(-900, -900, 1800, 1800);
    m.addPath(c, { a: 1, b: 0, c: 0, d: 1, e: luzC[0], f: luzC[1] });
    g.fill(m, 'evenodd');
    g.restore();
  } else peca(g, c, { ...op1, luz: luzC });
  // brilho
  g.save();
  g.globalAlpha *= 0.5;
  g.fillStyle = f(luzDe(cor, 0.75));
  const h0 = sup(-yaw - P.giro + luz[0] * 1.0, -182),
    h1 = sup(-yaw - P.giro + luz[0] * 1.35, -160);
  const cc = new Path2D();
  capsula(cc, [h0[0], h0[1], 3.6], [h1[0], h1[1], 2.6]);
  g.fill(cc);
  g.restore();
  // rosto
  if (Math.cos(yaw + og + P.giro) > -0.3) {
    const F = (a, b) => sup(a * 0.78 + og, -151 + b * 27 + oy * 10);
    const rp = suave(
      ROSTO.map(([a, b]) => F(a, b)),
      true,
      0.21,
    );
    g.fillStyle = f('#fdfbf8');
    g.fill(rp);
    g.save();
    g.clip(rp);
    g.fillStyle = f('#cfc6e4');
    const m = new Path2D();
    m.rect(-900, -900, 1800, 1800);
    m.addPath(rp, { a: 1, b: 0, c: 0, d: 1, e: luz[0] * 4, f: luz[1] * 4 });
    g.fill(m, 'evenodd');
    g.restore();
    g.lineWidth = lw;
    g.strokeStyle = tinta;
    g.stroke(rp);
    for (const k of [-1, 1]) {
      const q = F(k * 0.25 - 0.04, -0.14),
        a = F(k * 0.25 + 0.12, -0.14),
        rx = Math.max(0.8, Math.abs(a[0] - q[0])),
        e = q[2];
      g.fillStyle = tinta;
      if (P.olho === 'feliz') {
        g.beginPath();
        g.moveTo(q[0] - rx * 1.25, q[1] + 3 * e);
        g.quadraticCurveTo(q[0], q[1] - 11 * e, q[0] + rx * 1.25, q[1] + 3 * e);
        g.lineWidth = lw * 1.5;
        g.strokeStyle = tinta;
        g.lineCap = 'round';
        g.stroke();
      } else if (P.olho === 'pisca')
        linha(
          g,
          [
            [q[0] - rx, q[1]],
            [q[0] + rx, q[1]],
          ],
          lw * 1.3,
          tinta,
        );
      else {
        const gd = P.olho === 'susto' ? 1.25 : 1;
        g.beginPath();
        g.ellipse(q[0], q[1], rx * gd, 9.6 * e * gd, 0, 0, TAU);
        g.fill();
        g.fillStyle = 'rgba(255,255,255,.9)';
        g.beginPath();
        g.arc(q[0] - rx * 0.2, q[1] - 4.6 * e, 1.25 * e, 0, TAU);
        g.fill();
        if (P.olho === 'triste' || P.olho === 'bravo') {
          const u = P.olho === 'triste' ? -1 : 1;
          g.save();
          g.clip(rp);
          g.fillStyle = f('#fdfbf8');
          g.beginPath();
          g.moveTo(q[0] - rx * 1.8, q[1] - 12 * e);
          g.lineTo(q[0] + rx * 1.8, q[1] - 12 * e);
          g.lineTo(q[0] + rx * 1.8, q[1] - (4 - k * u * -3.4) * e);
          g.lineTo(q[0] - rx * 1.8, q[1] - (4 + k * u * -3.4) * e);
          g.closePath();
          g.fill();
          linha(
            g,
            [
              [q[0] - rx * 1.7, q[1] - (4 + k * u * -3.4) * e],
              [q[0] + rx * 1.7, q[1] - (4 - k * u * -3.4) * e],
            ],
            lw,
            tinta,
          );
          g.restore();
        }
      }
    }
  }
  // enfeites
  const topo = V.p(T([0, -199, 0])),
    up = V.p(T([0, -232, 0])),
    ta = Math.atan2(up[1] - topo[1], up[0] - topo[0]) + Math.PI / 2;
  if (vis.enfeite) {
    g.save();
    g.translate(topo[0], topo[1]);
    g.rotate(ta);
    if (vis.enfeite === 'festa') {
      peca(
        g,
        arred(
          [
            [-17, 6],
            [17, 6],
            [0, -36],
          ],
          2,
        ),
        { cor: f('#ff4fa0'), som: f('#a41a78'), luz: [-4, -2], lw, tinta },
      );
      for (const [a, b] of [
        [-6, -3],
        [5, -10],
        [-1, -20],
      ]) {
        g.fillStyle = f('#fff35c');
        g.beginPath();
        g.arc(a, b, 3, 0, TAU);
        g.fill();
      }
      g.fillStyle = f('#ffe03c');
      g.beginPath();
      g.arc(0, -37, 5, 0, TAU);
      g.fill();
      g.lineWidth = lw * 0.8;
      g.strokeStyle = tinta;
      g.stroke();
    }
    if (vis.enfeite === 'antena')
      for (const k of [-1, 1]) {
        linha(
          g,
          [
            [k * 7, 4],
            [k * 13, -16],
            [k * 16, -26],
          ],
          lw * 1.5,
          tinta,
        );
        g.fillStyle = f(vis.cor2 ?? '#ffe03c');
        g.beginPath();
        g.arc(k * 16, -28, 5.5, 0, TAU);
        g.fill();
        g.lineWidth = lw;
        g.strokeStyle = tinta;
        g.stroke();
      }
    if (vis.enfeite === 'topete') {
      const p = new Path2D();
      capsula(p, [-4, 2, 7], [-2, -12, 6]);
      capsula(p, [-2, -12, 6], [9, -18, 3]);
      peca(g, p, { cor: f(vis.cor2 ?? '#fff'), som: f(sombraDe(vis.cor2 ?? '#ffffff')), luz: [-2, -3], lw, tinta });
    }
    if (vis.enfeite === 'orelhas')
      for (const k of [-1, 1]) {
        const p = new Path2D();
        capsula(p, [k * 12, 4, 7], [k * 19, -28, 6]);
        peca(g, p, { cor: f(cor), som: f(sombraDe(cor)), luz: [-3, -3], lw, tinta });
        g.fillStyle = f('#ffd6e8');
        g.beginPath();
        g.ellipse(k * 16.5, -16, 2.6, 11, k * 0.2, 0, TAU);
        g.fill();
      }
    if (vis.enfeite === 'laco') {
      g.translate(0, 3);
      for (const k of [-1, 1])
        peca(
          g,
          arred(
            [
              [0, 0],
              [k * 20, -11],
              [k * 20, 11],
            ],
            3,
          ),
          { cor: f('#ff3d6e'), som: f('#a0104c'), luz: [-2, -3], lw, tinta },
        );
      g.fillStyle = f('#ff6f96');
      g.beginPath();
      g.arc(0, 0, 5, 0, TAU);
      g.fill();
      g.lineWidth = lw;
      g.strokeStyle = tinta;
      g.stroke();
    }
    g.restore();
  }
  bs.filter((b) => b.z >= zc - 3).forEach((b) => b.d());
  g.restore();
}
