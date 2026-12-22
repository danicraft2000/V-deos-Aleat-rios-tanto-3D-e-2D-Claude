// Base dos bonecos: esqueleto em 3D (gira em qualquer ângulo) desenhado com traço 2D.
// Unidades: a cabeça do DANICRAFT2000 tem 100 de largura. y cresce para baixo, z cresce na direção de quem vê.
import { Path2D, TAU, TINTA, clamp, lerp, casco, m3, v3, multi } from './nucleo.js';

/** projeta pontos 3D do boneco para a tela (em unidades do boneco) */
export class Vista {
  constructor({ yaw = 0, pitch = 0, roll = 0, persp = 1100, piv = [0, 0, 0] } = {}) {
    this.R = multi(m3.rz(roll), m3.rx(pitch), m3.ry(yaw));
    this.persp = persp;
    this.piv = piv;
  }
  /** corpo -> vista (sem perspectiva) */
  v(p) {
    return v3.add(m3.ap(this.R, v3.sub(p, this.piv)), this.piv);
  }
  /** vista -> tela: [x, y, escala, z] */
  t(q) {
    const e = this.persp / Math.max(this.persp * 0.12, this.persp - q[2]);
    return [this.piv[0] + (q[0] - this.piv[0]) * e, this.piv[1] + (q[1] - this.piv[1]) * e, e, q[2]];
  }
  p(p) {
    return this.t(this.v(p));
  }
}

/** cinemática inversa de dois ossos; estica se o alvo estiver longe (estilo cartoon) */
export function ik(a, b, l1, l2, dica, maxEst = 3) {
  const d = v3.sub(b, a);
  let L = v3.len(d) || 1e-3;
  const mx = (l1 + l2) * 0.998;
  if (L > mx) {
    const k = Math.min(maxEst, L / mx);
    l1 *= k;
    l2 *= k;
  }
  const n = v3.mul(d, 1 / L);
  L = Math.min(L, l1 + l2);
  const x = clamp((l1 * l1 - l2 * l2 + L * L) / (2 * L), -l1, l1);
  const h = Math.sqrt(Math.max(0, l1 * l1 - x * x));
  let q = v3.sub(dica, v3.mul(n, v3.dot(dica, n)));
  if (v3.len(q) < 1e-3) q = [n[1], -n[0], 0];
  q = v3.norm(q);
  return v3.add(a, v3.add(v3.mul(n, x), v3.mul(q, h)));
}

/** cápsula entre dois círculos [x,y,r] (sempre no mesmo sentido, para somar formas) */
export function capsula(p, a, b) {
  const dx = b[0] - a[0],
    dy = b[1] - a[1],
    d = Math.hypot(dx, dy);
  if (d <= Math.abs(a[2] - b[2]) + 1e-3) {
    const c = a[2] > b[2] ? a : b;
    p.moveTo(c[0] + c[2], c[1]);
    p.arc(c[0], c[1], c[2], 0, TAU);
    p.closePath();
    return p;
  }
  const th = Math.atan2(dy, dx),
    ph = Math.acos(clamp((a[2] - b[2]) / d, -1, 1));
  p.moveTo(a[0] + Math.cos(th + ph) * a[2], a[1] + Math.sin(th + ph) * a[2]);
  p.arc(a[0], a[1], a[2], th + ph, th - ph + TAU, false);
  p.arc(b[0], b[1], b[2], th - ph, th + ph, false);
  p.closePath();
  return p;
}
/** corrente de cápsulas: [[x,y,r], ...] */
export function cadeia(pts, p = new Path2D()) {
  for (let i = 0; i < pts.length - 1; i++) capsula(p, pts[i], pts[i + 1]);
  return p;
}
export function polig(p, pts) {
  pts.forEach((q, i) => (i ? p.lineTo(q[0], q[1]) : p.moveTo(q[0], q[1])));
  p.closePath();
  return p;
}

/**
 * Peça somada: contorno só por fora + sombra de anime.
 * o = {cor, som, luz:[dx,dy] (deslocamento), lw, tinta, bri, briD}
 */
export function peca(g, c, o) {
  const { cor, som, luz = [-4, -4], lw = 2.4, tinta = TINTA, bri, briD = [3, 3] } = o;
  if (lw > 0) {
    g.lineWidth = lw * 2;
    g.strokeStyle = tinta;
    g.lineJoin = 'round';
    g.lineCap = 'round';
    g.stroke(c);
  }
  if (!som) {
    g.fillStyle = cor;
    g.fill(c);
    return;
  }
  g.fillStyle = som;
  g.fill(c);
  g.save();
  g.clip(c);
  if (bri) {
    g.save();
    g.translate(luz[0], luz[1]);
    g.fillStyle = bri;
    g.fill(c);
    g.restore();
    // miolo = interseção das duas cópias deslocadas
    g.save();
    g.translate(luz[0], luz[1]);
    g.clip(c);
    g.translate(briD[0] - luz[0] * 0, briD[1] - luz[1] * 0);
    g.fillStyle = cor;
    g.fill(c);
    g.restore();
  } else {
    g.translate(luz[0], luz[1]);
    g.fillStyle = cor;
    g.fill(c);
  }
  g.restore();
}
export function linha(g, pts, lw, cor = TINTA, fechado = false) {
  g.beginPath();
  pts.forEach((q, i) => (i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])));
  if (fechado) g.closePath();
  g.lineWidth = lw;
  g.strokeStyle = cor;
  g.lineCap = 'round';
  g.lineJoin = 'round';
  g.stroke();
}
export function curva(g, pts, lw, cor = TINTA) {
  g.beginPath();
  g.moveTo(pts[0][0], pts[0][1]);
  if (pts.length === 3) g.quadraticCurveTo(pts[1][0], pts[1][1], pts[2][0], pts[2][1]);
  else g.bezierCurveTo(pts[1][0], pts[1][1], pts[2][0], pts[2][1], pts[3][0], pts[3][1]);
  g.lineWidth = lw;
  g.strokeStyle = cor;
  g.lineCap = 'round';
  g.lineJoin = 'round';
  g.stroke();
}

/** membro em 3 juntas com dobra suave: devolve lista [x,y,r] já projetada */
export function membro(V, a, b, c, ra, rb, rc, n = 7, dobra = 0.5) {
  // a,b,c em coordenadas de vista; a dobra arredonda o cotovelo/joelho
  const pts = [];
  const p1 = v3.lerp(b, a, dobra * 0.5),
    p2 = v3.lerp(b, c, dobra * 0.5);
  const add = (p, r) => {
    const q = V.t(p);
    pts.push([q[0], q[1], r * q[2]]);
  };
  add(a, ra);
  for (let i = 0; i <= n - 2; i++) {
    const u = i / (n - 2),
      w = 1 - u;
    const p = [0, 1, 2].map((k) => w * w * p1[k] + 2 * w * u * b[k] + u * u * p2[k]);
    add(p, u < 0.5 ? lerp(lerp(ra, rb, 0.75), rb, u * 2) : lerp(rb, lerp(rb, rc, 0.25), (u - 0.5) * 2));
  }
  add(c, rc);
  return pts;
}

/** anel elíptico/quadrado em 3D (para tronco, chapéu...) */
export function anel(V, c, ax, az, n = 16, exp = 2.6) {
  const r = [];
  for (let i = 0; i < n; i++) {
    const a = (i / n) * TAU,
      co = Math.cos(a),
      se = Math.sin(a);
    const x = Math.sign(co) * Math.abs(co) ** (2 / exp),
      z = Math.sign(se) * Math.abs(se) ** (2 / exp);
    r.push(V.t(v3.add(c, v3.add(v3.mul(ax, x), v3.mul(az, z)))));
  }
  return r;
}
/** soma de cascos entre anéis seguidos */
export function pele(aneis, p = new Path2D()) {
  for (let i = 0; i < aneis.length - 1; i++) polig(p, casco(aneis[i].concat(aneis[i + 1])));
  return p;
}

/**
 * Mão de cartoon. (x,y) pulso, ang = direção dos dedos, e = escala, lado = ±1 (polegar)
 * tipos: bloco, punho, aberta, garra, apontar, joinha, vitoria
 */
export function mao(g, tipo, x, y, ang, e, lado, o) {
  g.save();
  g.translate(x, y);
  g.rotate(ang);
  g.scale(e, e * lado);
  const lw = ((o.lw ?? 2.4) / e) * (o.escalaLw ?? 1);
  // luz no espaço girado
  const ca = Math.cos(-ang),
    sa = Math.sin(-ang),
    L = o.luz ?? [-3, -3];
  const luz = [(L[0] * ca - L[1] * sa) / e, ((L[0] * sa + L[1] * ca) / e) * lado];
  const op = { cor: o.cor, som: o.som, luz, lw, tinta: o.tinta };
  const c = new Path2D();
  const dedo = (x0, y0, x1, y1, r0, r1 = r0) => capsula(c, [x0, y0, r0], [x1, y1, r1]);
  if (tipo === 'bloco') {
    polig(
      c,
      casco([
        [-3, -9.5],
        [-3, 9.5],
        [17, -10.5],
        [17, 10.5],
        [22, -8],
        [22, 8],
        [23.5, -4],
        [23.5, 4],
      ]),
    );
    peca(g, c, op);
  } else if (tipo === 'punho' || tipo === 'apontar' || tipo === 'joinha' || tipo === 'vitoria') {
    if (tipo === 'apontar') dedo(16, -7, 36, -8, 4.6, 4.2);
    if (tipo === 'vitoria') {
      dedo(16, -6, 37, -13, 4.4, 4);
      dedo(17, 0, 38, 4, 4.4, 4);
    }
    if (tipo === 'joinha') dedo(8, -8, 12, -27, 5.2, 5);
    capsula(c, [2, 0, 9], [8, 0, 11.5]);
    capsula(c, [12, -6.5, 7.6], [12, 7, 7.2]);
    capsula(c, [16, -6, 7], [16, 6.5, 6.8]);
    peca(g, c, op);
    // dedos dobrados
    for (const yy of [-3.6, 1.2, 6])
      linha(
        g,
        [
          [13.5, yy],
          [21.6, yy + 0.2],
        ],
        lw * 0.75,
        o.tinta,
      );
    if (tipo !== 'joinha') {
      const d = new Path2D();
      capsula(d, [5, -9.5, 4.8], [14.5, -7.8, 4.4]);
      peca(g, d, { ...op, lw: lw * 0.8 });
    }
  } else if (tipo === 'aberta' || tipo === 'garra') {
    const k = tipo === 'garra' ? 0.8 : 1;
    const ds =
      tipo === 'garra'
        ? [
            [-8, 6],
            [-2.6, 4],
            [3, 0],
            [8, -5],
          ]
        : [
            [-8.2, -12],
            [-3, -4.5],
            [2.6, 3.5],
            [7.6, 11.5],
          ];
    ds.forEach(([y0, dy], i) => dedo(12, y0 * 0.9, 12 + (i === 0 || i === 3 ? 17 : 20) * k, y0 + dy * 0.6, 4.5, 4.1));
    dedo(4, -7, 13, -19 * k, 5, 4.4);
    capsula(c, [2, 0, 8.6], [11, 0, 11]);
    peca(g, c, op);
    linha(
      g,
      [
        [15.5, -5.6],
        [11.5, -5],
      ],
      lw * 0.65,
      o.tinta,
    );
    linha(
      g,
      [
        [16.5, -0.2],
        [12, -0.2],
      ],
      lw * 0.65,
      o.tinta,
    );
    linha(
      g,
      [
        [15.6, 5.4],
        [11.8, 4.7],
      ],
      lw * 0.65,
      o.tinta,
    );
  } else if (tipo === 'agarra') {
    // quatro dedos por cima da borda (como no desenho do sofá)
    capsula(c, [0, 0, 10], [9, 1, 13]);
    [
      [17, -10, 5],
      [21, -3.4, 5.4],
      [21, 4, 5.4],
      [17, 11, 5],
    ].forEach(([dx, dy, r]) => dedo(8, dy * 0.8, dx + 6, dy, r + 0.4, r));
    peca(g, c, op);
    for (const yy of [-6.6, 0.3, 7.4])
      linha(
        g,
        [
          [12, yy * 0.9],
          [25, yy],
        ],
        lw * 0.8,
        o.tinta,
      );
  }
  g.restore();
}

/** ciclo do pé na corrida: devolve [z, y, inclinação] para a fase f (0..1) */
export function peCorrida(f, passada, altura, apoio = 0.36) {
  f = ((f % 1) + 1) % 1;
  if (f < apoio) {
    const u = f / apoio;
    return [lerp(passada, -passada, u), 0, lerp(-0.25, 0.55, u ** 1.6)];
  }
  const u = (f - apoio) / (1 - apoio);
  const z = lerp(-passada, passada, u < 0.5 ? 2 * u * u * 0.9 + u * 0.1 : 1 - ((2 - 2 * u) ** 2 / 2) * 0.9 - (1 - u) * 0.1);
  const y = -altura * Math.sin(Math.PI * u ** 0.8) ** 0.9;
  return [z, y, lerp(1.15, -0.35, Math.min(1, u * 1.35))];
}
