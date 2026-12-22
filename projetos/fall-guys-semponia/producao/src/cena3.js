// Câmera em perspectiva para cenários de anime: tudo tem posição 3D, mas é pintado em 2D com contorno e sombra chapada.
// Mundo: x para a direita, y para cima, z para o fundo. 1 unidade = 100 unidades de boneco (o DANICRAFT tem ~3).
import { W, H, TAU, RAD, Path2D, TINTA, clamp, lerp, smooth, casco, arred, mc, sombraDe, luzDe, rgb, m3, v3, multi } from './nucleo.js';
import { nuvem } from './fx.js';
import { capsula } from './boneco.js';

const UP = [0, 1, 0];
/** direção no chão a partir do ângulo (0 = para o fundo, 90° = direita) */
export const rumo = (a) => [Math.sin(a), 0, Math.cos(a)];
export const giroW = (ry = 0, rx = 0, rz = 0) => multi(m3.ry(ry), m3.rx(rx), m3.rz(rz));

export class Cena {
  /** o = {pos, alvo, fov (graus, vertical), roll, perto, luz, nevoa:{cor,z0,z1,max}, dx, dy (tremida em px)} */
  constructor(g, o) {
    this.g = g;
    this.o = o;
    this.pos = o.pos;
    this.fov = o.fov ?? 45;
    this.F = H / 2 / Math.tan((this.fov * RAD) / 2);
    this.f = v3.norm(v3.sub(o.alvo, o.pos));
    this.r = v3.norm(v3.cross(UP, this.f));
    this.u = v3.cross(this.f, this.r);
    this.roll = o.roll ?? 0;
    this.cr = Math.cos(this.roll);
    this.sr = Math.sin(this.roll);
    this.perto = o.perto ?? 0.3;
    this.luz = v3.norm(o.luz ?? [-0.5, 0.85, -0.42]);
    this.nev = o.nevoa ?? null;
    this.cx = W / 2 + (o.dx ?? 0);
    this.cy = H / 2 + (o.dy ?? 0);
    this.fila = [];
    // luz vista pela câmera, para os bonecos
    const lx = v3.dot(this.luz, this.r),
      ly = -v3.dot(this.luz, this.u),
      ll = Math.hypot(lx, ly) || 1;
    this.luz2 = [lx / ll, Math.min(-0.45, ly / ll)];
  }
  v(p) {
    const d = v3.sub(p, this.pos);
    return [v3.dot(d, this.r), v3.dot(d, this.u), v3.dot(d, this.f)];
  }
  s(q) {
    const k = this.F / q[2],
      x = q[0] * k,
      y = -q[1] * k;
    return [this.cx + x * this.cr - y * this.sr, this.cy + x * this.sr + y * this.cr, k];
  }
  /** ponto do mundo na tela: [x, y, pixels por unidade, distância] ou null se estiver atrás */
  p(p) {
    const q = this.v(p);
    if (q[2] < this.perto) return null;
    const r = this.s(q);
    r.push(q[2]);
    return r;
  }
  dist(p) {
    return v3.len(v3.sub(p, this.pos));
  }
  prof(p) {
    return this.v(p)[2];
  }
  corta(vs) {
    const n = this.perto,
      r = [];
    for (let i = 0; i < vs.length; i++) {
      const a = vs[i],
        b = vs[(i + 1) % vs.length],
        ia = a[2] >= n,
        ib = b[2] >= n;
      if (ia) r.push(a);
      if (ia !== ib) r.push(v3.lerp(a, b, (n - a[2]) / (b[2] - a[2])));
    }
    return r;
  }
  /** lista de pontos 3D -> polígono 2D (com corte no plano perto) */
  pol(pts) {
    return this.corta(pts.map((p) => this.v(p))).map((q) => this.s(q));
  }
  caminho(pts) {
    const q = this.pol(pts),
      c = new Path2D();
    if (q.length < 3) return null;
    q.forEach((p, i) => (i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])));
    c.closePath();
    return c;
  }
  neb(c, z) {
    if (!this.nev) return c;
    const { cor, z0, z1, max = 0.85 } = this.nev,
      k = smooth((z - z0) / (z1 - z0)) * max;
    return k <= 0.003 ? c : mc(c, cor, k);
  }
  /** cor de uma face conforme a luz (chapada, com passagem curta) */
  tomFace(n, cor, topo, som) {
    const k = v3.dot(n, this.luz);
    const a = som ?? sombraDe(cor, 0.34),
      b = topo ?? luzDe(cor, 0.2);
    return k > 0.62 ? b : k > 0.42 ? mc(cor, b, smooth((k - 0.42) / 0.2)) : k > 0.02 ? mc(a, cor, smooth((k - 0.02) / 0.3)) : a;
  }
  larg(z, k = 1) {
    return clamp((this.F / z) * 0.034 * k, 0.8, 8.5 * k);
  }
  add(z, f, bias = 0) {
    this.fila.push({ z: z - bias, f });
  }
  desenhar() {
    this.fila.sort((a, b) => b.z - a.z).forEach((q) => q.f(this.g));
    this.fila = [];
  }

  // ------------------------------------------------------------------ pinturas imediatas
  /** polígono 3D chapado */
  face(pts, cor, { lw = 0, tinta = TINTA, alfa = 1 } = {}) {
    const c = this.caminho(pts);
    if (!c) return null;
    const g = this.g;
    if (alfa < 1) {
      g.save();
      g.globalAlpha *= alfa;
    }
    g.fillStyle = cor;
    g.fill(c);
    if (lw) {
      g.lineWidth = lw;
      g.strokeStyle = tinta;
      g.lineJoin = 'round';
      g.stroke(c);
    }
    if (alfa < 1) g.restore();
    return c;
  }
  linha3(pts, lw, cor = TINTA) {
    const g = this.g;
    for (let i = 0; i < pts.length - 1; i++) {
      let a = this.v(pts[i]),
        b = this.v(pts[i + 1]);
      if (a[2] < this.perto && b[2] < this.perto) continue;
      if (a[2] < this.perto) a = v3.lerp(a, b, (this.perto - a[2]) / (b[2] - a[2]));
      if (b[2] < this.perto) b = v3.lerp(b, a, (this.perto - b[2]) / (a[2] - b[2]));
      const p = this.s(a),
        q = this.s(b);
      g.beginPath();
      g.moveTo(p[0], p[1]);
      g.lineTo(q[0], q[1]);
      g.lineWidth = typeof lw === 'function' ? lw((a[2] + b[2]) / 2) : lw;
      g.strokeStyle = cor;
      g.lineCap = 'round';
      g.stroke();
    }
  }
  /** anel/disco no plano y */
  roda(c, r, n = r > 4 ? 72 : 36, a0 = 0, a1 = TAU, M = null) {
    const p = [];
    for (let i = 0; i <= n; i++) {
      const a = lerp(a0, a1, i / n),
        q = [Math.sin(a) * r, 0, Math.cos(a) * r];
      p.push(v3.add(c, M ? m3.ap(M, q) : q));
    }
    return p;
  }
  disco(c, r, cor, op) {
    return this.face(this.roda(c, r).slice(0, -1), cor, op);
  }
  setor(c, r0, r1, a0, a1, cor, op, M = null) {
    const n = Math.max(2, Math.ceil(Math.abs(a1 - a0) / 0.09));
    return this.face([...this.roda(c, r1, n, a0, a1, M), ...this.roda(c, r0, n, a0, a1, M).reverse()], cor, op);
  }
  sombra(p, r, alfa = 0.3, cor = '#2a0a55') {
    const c = this.caminho(this.roda(p, r, 22).slice(0, -1));
    if (!c) return;
    this.g.save();
    this.g.globalAlpha *= alfa;
    this.g.fillStyle = cor;
    this.g.fill(c);
    this.g.restore();
  }

  /**
   * Caixa. o = {c: centro da base, t: [larg, alt, prof], M (giro), cor, topo, som, pad(face, q, cena), r (cantos), lw, semLinha}
   * q(u,v) devolve o ponto 3D da face; faces: topo, frente, tras, esq, dir, base
   */
  caixa(o) {
    const { c, t, M = null, cor, topo, som, pad, r = 0.1, lw = 1, tinta = TINTA, alfa = 1 } = o,
      g = this.g;
    const V = (i, j, k) => {
      const q = [(i * t[0]) / 2, j * t[1], (k * t[2]) / 2];
      return v3.add(c, M ? m3.ap(M, q) : q);
    };
    const cor8 = [];
    for (const j of [0, 1]) for (const i of [-1, 1]) for (const k of [-1, 1]) cor8.push(V(i, j, k));
    const vs = cor8.map((p) => this.v(p)),
      zs = vs.map((q) => q[2]);
    if (Math.max(...zs) < this.perto) return;
    const zm = Math.max(this.perto, (Math.min(...zs) + Math.max(...zs)) / 2),
      inteiro = Math.min(...zs) >= this.perto,
      L = this.larg(zm, lw);
    const F = [
      [
        'topo',
        [0, 1, 0],
        [
          [-1, 1, -1],
          [1, 1, -1],
          [1, 1, 1],
          [-1, 1, 1],
        ],
      ],
      [
        'frente',
        [0, 0, -1],
        [
          [-1, 1, -1],
          [1, 1, -1],
          [1, 0, -1],
          [-1, 0, -1],
        ],
      ],
      [
        'tras',
        [0, 0, 1],
        [
          [1, 1, 1],
          [-1, 1, 1],
          [-1, 0, 1],
          [1, 0, 1],
        ],
      ],
      [
        'esq',
        [-1, 0, 0],
        [
          [-1, 1, 1],
          [-1, 1, -1],
          [-1, 0, -1],
          [-1, 0, 1],
        ],
      ],
      [
        'dir',
        [1, 0, 0],
        [
          [1, 1, -1],
          [1, 1, 1],
          [1, 0, 1],
          [1, 0, -1],
        ],
      ],
      [
        'base',
        [0, -1, 0],
        [
          [-1, 0, -1],
          [1, 0, -1],
          [1, 0, 1],
          [-1, 0, 1],
        ],
      ],
    ];
    g.save();
    if (alfa < 1) g.globalAlpha *= alfa;
    let hull = null;
    if (inteiro) {
      hull = arred(
        casco(
          vs.map((q) => {
            const s = this.s(q);
            return [s[0], s[1]];
          }),
        ),
        Math.min(60, (r * this.F) / zm),
      );
      if (lw) {
        g.lineWidth = L * 2;
        g.strokeStyle = tinta;
        g.lineJoin = 'round';
        g.stroke(hull);
      }
      g.clip(hull);
    }
    for (const [nome, n, q] of F) {
      const nn = M ? m3.ap(M, n) : n,
        P = q.map((a) => V(...a)),
        m = v3.mul(v3.add(P[0], P[2]), 0.5);
      if (v3.dot(nn, v3.sub(this.pos, m)) <= 0) continue;
      const cf = this.neb(o[nome] ?? this.tomFace(nn, cor, topo, som), zm);
      const cam = this.face(P, cf, { lw: lw ? L * (inteiro ? 0.6 : 1.4) : 0, tinta });
      if (!cam) continue;
      if (pad) {
        g.save();
        g.clip(cam);
        pad(nome, (u, v) => v3.add(P[0], v3.add(v3.mul(v3.sub(P[1], P[0]), u), v3.mul(v3.sub(P[3], P[0]), v))), this, { n: nn, cor: cf, zm });
        g.restore();
        if (lw) {
          g.lineWidth = L * 0.6;
          g.strokeStyle = tinta;
          g.lineJoin = 'round';
          g.stroke(cam);
        }
      }
    }
    g.restore();
  }
  /** cilindro/tronco em pé: o = {c (centro da base), r, r2 (em cima), h, cor, topo, M, padTopo(cena), lados: n faixas} */
  cil(o) {
    const { c, r, r2 = r, h, cor, topo, som, M = null, lw = 1, n = r > 4 ? 72 : 32, padTopo, padLado, tinta = TINTA } = o,
      g = this.g;
    const a = this.roda(c, r, n, 0, TAU, M).slice(0, -1),
      ci = v3.add(c, M ? m3.ap(M, [0, h, 0]) : [0, h, 0]),
      b = this.roda(ci, r2, n, 0, TAU, M).slice(0, -1);
    const va = a.map((p) => this.v(p)),
      vb = b.map((p) => this.v(p)),
      zs = va.concat(vb).map((q) => q[2]);
    if (Math.max(...zs) < this.perto) return;
    const zm = Math.max(this.perto, (Math.min(...zs) + Math.max(...zs)) / 2),
      inteiro = Math.min(...zs) >= this.perto,
      L = this.larg(zm, lw),
      up = M ? m3.ap(M, [0, 1, 0]) : UP;
    g.save();
    if (inteiro) {
      const hull = arred(
        casco(
          va.concat(vb).map((q) => {
            const s = this.s(q);
            return [s[0], s[1]];
          }),
        ),
        (0.02 * this.F) / zm,
      );
      if (lw) {
        g.lineWidth = L * 2;
        g.strokeStyle = tinta;
        g.lineJoin = 'round';
        g.stroke(hull);
      }
      g.clip(hull);
    }
    const A = (i) => (i / n) * TAU;
    for (let i = 0; i < n; i++) {
      const j = (i + 1) % n,
        am = A(i + 0.5),
        nn = M ? m3.ap(M, rumo(am)) : rumo(am),
        m = v3.mul(v3.add(a[i], b[j]), 0.5);
      if (v3.dot(nn, v3.sub(this.pos, m)) <= -0.02 * r) continue;
      let cf = this.neb(typeof cor === 'function' ? this.tomFace(nn, cor(i, n)) : this.tomFace(nn, cor, cor, som), zm);
      const ca = this.caminho([a[i], a[j], b[j], b[i]]);
      if (!ca) continue;
      g.fillStyle = cf;
      g.fill(ca);
      g.lineWidth = 1.2;
      g.strokeStyle = cf;
      g.stroke(ca);
      if (padLado)
        padLado(i, n, (v0, v1, cor2) => {
          const q = this.caminho([v3.lerp(a[i], b[i], v0), v3.lerp(a[j], b[j], v0), v3.lerp(a[j], b[j], v1), v3.lerp(a[i], b[i], v1)]);
          if (q) {
            const c2 = this.neb(this.tomFace(nn, cor2, cor2), zm);
            g.fillStyle = c2;
            g.fill(q);
            g.lineWidth = 1;
            g.strokeStyle = c2;
            g.stroke(q);
          }
        });
    }
    for (const [cc, pts, nn, ct] of [
      [ci, b, up, topo],
      [c, a, v3.mul(up, -1), sombraDe(typeof cor === 'function' ? cor(0, n) : cor, 0.45)],
    ]) {
      if (v3.dot(nn, v3.sub(this.pos, cc)) <= 0) continue;
      const cf = this.neb(ct ?? this.tomFace(nn, typeof cor === 'function' ? cor(0, n) : cor), zm),
        cam = this.face(pts, cf, {});
      if (cam && nn === up && padTopo) {
        g.save();
        g.clip(cam);
        padTopo(this, ci);
        g.restore();
      }
      if (cam && lw) {
        g.lineWidth = L * 0.8;
        g.strokeStyle = tinta;
        g.stroke(cam);
      }
    }
    g.restore();
  }
  /** bola com sombra chapada; pinta(g, r) desenha estampa na bola (centro 0,0) */
  bola(p, r, cor, { pinta = null, lw = 1, tinta = TINTA, som, bri = true } = {}) {
    const q = this.p(p);
    if (!q) return;
    const g = this.g,
      R = r * q[2],
      L = this.larg(q[3], lw),
      z = q[3],
      l = this.luz2;
    g.save();
    g.translate(q[0], q[1]);
    if (lw) {
      g.fillStyle = tinta;
      g.beginPath();
      g.arc(0, 0, R + L, 0, TAU);
      g.fill();
    }
    g.beginPath();
    g.arc(0, 0, R, 0, TAU);
    g.clip();
    g.fillStyle = this.neb(cor, z);
    g.fillRect(-R, -R, 2 * R, 2 * R);
    if (pinta) pinta(g, R, (c) => this.neb(c, z));
    g.fillStyle = 'rgba(50,0,90,.30)';
    const m = new Path2D();
    m.rect(-R * 2, -R * 2, R * 4, R * 4);
    m.arc(l[0] * R * 0.24, l[1] * R * 0.24, R * 0.93, 0, TAU);
    if (som !== false) g.fill(m, 'evenodd');
    if (bri) {
      g.fillStyle = 'rgba(255,255,255,.62)';
      g.beginPath();
      g.ellipse(l[0] * R * 0.52, l[1] * R * 0.55, R * 0.2, R * 0.11, Math.atan2(l[1], l[0]) + Math.PI / 2, 0, TAU);
      g.fill();
    }
    g.restore();
  }
  /** tubo inflável entre dois pontos; cor2 + n = listras */
  tubo(a, b, r, cor, { cor2 = null, n = 1, lw = 1, tinta = TINTA, desl = 0 } = {}) {
    let A = this.v(a),
      B = this.v(b);
    if (A[2] < this.perto && B[2] < this.perto) return;
    if (A[2] < this.perto) A = v3.lerp(A, B, (this.perto - A[2]) / (B[2] - A[2]));
    if (B[2] < this.perto) B = v3.lerp(B, A, (this.perto - B[2]) / (A[2] - B[2]));
    const g = this.g,
      zm = (A[2] + B[2]) / 2,
      L = this.larg(zm, lw),
      l = this.luz2,
      S = (k) => {
        const q = v3.lerp(A, B, k),
          s = this.s(q);
        return [s[0], s[1], r * s[2]];
      },
      tudo = new Path2D();
    capsula(tudo, S(0), S(1));
    g.save();
    g.lineWidth = L * 2;
    g.strokeStyle = tinta;
    g.lineJoin = 'round';
    g.stroke(tudo);
    g.clip(tudo);
    g.fillStyle = this.neb(cor, zm);
    g.fill(tudo);
    if (cor2) {
      g.fillStyle = this.neb(cor2, zm);
      const p0 = S(0),
        p1 = S(1),
        ax = p1[0] - p0[0],
        ay = p1[1] - p0[1],
        ll = Math.hypot(ax, ay) || 1,
        nx = -ay / ll,
        ny = ax / ll,
        inc = 0.35;
      for (let i = -2; i < n + 2; i++) {
        if (((i % 2) + 2) % 2) continue;
        const q0 = S(clamp((i + desl * 2) / n, 0, 1)),
          q1 = S(clamp((i + 1 + desl * 2) / n, 0, 1));
        if (q0 === q1) continue;
        g.beginPath();
        for (const [q, s] of [
          [q0, 1],
          [q1, 1],
          [q1, -1],
          [q0, -1],
        ])
          g.lineTo(q[0] + nx * q[2] * 1.3 * s + (ax / ll) * q[2] * inc * s, q[1] + ny * q[2] * 1.3 * s + (ay / ll) * q[2] * inc * s);
        g.closePath();
        g.fill();
      }
    }
    const m = new Path2D(),
      Rm = Math.max(S(0)[2], S(1)[2]);
    m.rect(-4000, -4000, 12000, 12000);
    const c2 = new Path2D(),
      s0 = S(0),
      s1 = S(1);
    capsula(c2, [s0[0] + l[0] * s0[2] * 0.42, s0[1] + l[1] * s0[2] * 0.42, s0[2]], [s1[0] + l[0] * s1[2] * 0.42, s1[1] + l[1] * s1[2] * 0.42, s1[2]]);
    m.addPath(c2);
    g.fillStyle = 'rgba(50,0,90,.30)';
    g.fill(m, 'evenodd');
    if (Rm > 5) {
      g.fillStyle = 'rgba(255,255,255,.35)';
      const c3 = new Path2D();
      capsula(
        c3,
        [s0[0] + l[0] * s0[2] * 0.5, s0[1] + l[1] * s0[2] * 0.5, s0[2] * 0.13],
        [s1[0] + l[0] * s1[2] * 0.5, s1[1] + l[1] * s1[2] * 0.5, s1[2] * 0.13],
      );
      g.fill(c3);
    }
    g.restore();
  }
  /** imagem plana num quadrilátero do mundo: q = [esq-cima, dir-cima, dir-baixo, esq-baixo], com perspectiva certa */
  placa(q, img, { n = 24, lw = 1.2, tinta = TINTA, alfa = 1 } = {}) {
    const vs = q.map((p) => this.v(p));
    if (Math.min(...vs.map((a) => a[2])) < this.perto) return;
    const g = this.g,
      iw = img.width,
      ih = img.height;
    g.save();
    if (alfa < 1) g.globalAlpha *= alfa;
    const c = this.caminho(q);
    if (lw && c) {
      g.lineWidth = this.larg(vs[0][2], lw) * 2;
      g.strokeStyle = tinta;
      g.lineJoin = 'round';
      g.stroke(c);
    }
    for (let i = 0; i < n; i++) {
      const a = i / n,
        b = (i + 1) / n,
        t0 = this.s(v3.lerp(vs[0], vs[1], a)),
        t1 = this.s(v3.lerp(vs[0], vs[1], b)),
        b0 = this.s(v3.lerp(vs[3], vs[2], a));
      const w = t1[0] - t0[0],
        h = b0[1] - t0[1];
      if (Math.abs(w) < 0.01) continue;
      g.save();
      g.transform(w / (iw / n), (t1[1] - t0[1]) / (iw / n), (b0[0] - t0[0]) / ih, h / ih, t0[0], t0[1]);
      g.drawImage(img, a * iw, 0, Math.min(iw / n + 1.5, iw - a * iw), ih, 0, 0, Math.min(iw / n + 1.5, iw - a * iw), ih);
      g.restore();
    }
    g.restore();
  }
  /** nuvem em pé virada para a câmera */
  nuvem(p, e, sem, op = {}) {
    const q = this.p(p);
    if (!q) return;
    this.g.save();
    nuvem(this.g, q[0], q[1], (e * q[2]) / 200, sem, op);
    this.g.restore();
  }

  // ------------------------------------------------------------------ bonecos
  /**
   * Calcula onde e como um boneco aparece. pos = pés no mundo, dir = para onde olha (0 = fundo, 90° = direita da tela), e = tamanho
   */
  lugar(pos, dir, e = 1) {
    const q = this.p(pos);
    if (!q) return null;
    const d = v3.sub(pos, this.pos),
      az = Math.atan2(v3.dot(d, [1, 0, 0]), v3.dot(d, [0, 0, 1])),
      alt = Math.atan2(this.pos[1] - pos[1] - 1.4 * e, Math.hypot(d[0], d[2]));
    return {
      x: q[0],
      y: q[1],
      s: (q[2] / 100) * e,
      yaw: Math.PI - (dir - az),
      pitch: alt,
      roll: this.roll,
      persp: Math.max(420, (q[3] * 100) / e),
      z: q[3],
      luz: this.luz2,
    };
  }
  /** põe um boneco na fila: f(g, op) recebe {x,y,s,yaw,pitch,...} */
  boneco(pos, dir, f, { e = 1, bias = 0, sombra = 0.55, chao = null, alfa = 0.3, ...op } = {}) {
    const l = this.lugar(pos, dir, e);
    if (!l) return null;
    if (sombra) {
      const y = chao ?? pos[1],
        a = clamp(1 - (pos[1] - y) / 7);
      this.add(
        this.prof([pos[0], y, pos[2]]),
        () => this.sombra([pos[0], y + 0.012, pos[2]], sombra * e * (0.55 + 0.45 * a), alfa * (0.35 + 0.65 * a)),
        0.25,
      );
    }
    const nev = this.nev ? (c) => this.neb(c, l.z) : null;
    this.add(l.z, (g) => f(g, { ...l, tom: nev, ...op }), bias + 0.3);
    return l;
  }
}

/** céu preso ao giro da câmera: img com o horizonte na linha hz (fração da altura) */
export function fundoCeu(cn, img, { hz = 0.55, esc = 1, giro = 0 } = {}) {
  const g = cn.g,
    f = cn.f,
    az = Math.atan2(f[0], f[2]) - giro,
    el = Math.asin(clamp(f[1], -0.99, 0.99)),
    w = img.width * esc,
    h = img.height * esc;
  g.save();
  g.translate(cn.cx, cn.cy);
  g.rotate(cn.roll);
  const hy = cn.F * Math.tan(el) * 0.8,
    x = -az * cn.F * 0.6;
  let y = hy - h * hz;
  y = Math.min(-H * 0.62, Math.max(H * 0.62 - h, y));
  g.drawImage(img, clamp(x - w / 2, W * 0.62 - w, -W * 0.62), y, w, h);
  g.restore();
}

// ------------------------------------------------------------------ estampas de face
export const PAD = {
  /** listras retas: ao longo de u */
  listras:
    (n, cor, faces = null) =>
    (nome, q, cn, i) => {
      if (faces && !faces.includes(nome)) return;
      const c = cn.neb(cn.tomFace(i.n, cor), i.zm);
      for (let k = 0; k < n; k += 1) if (k % 2) cn.face([q(k / n, 0), q((k + 1) / n, 0), q((k + 1) / n, 1), q(k / n, 1)], c);
    },
  faixas:
    (n, cor, faces = null, desl = 0) =>
    (nome, q, cn, i) => {
      if (faces && !faces.includes(nome)) return;
      const c = cn.neb(cn.tomFace(i.n, cor), i.zm);
      for (let k = -1; k <= n; k += 1)
        if (((k % 2) + 2) % 2)
          cn.face([q(0, (k + desl * 2) / n), q(1, (k + desl * 2) / n), q(1, (k + 1 + desl * 2) / n), q(0, (k + 1 + desl * 2) / n)], c);
    },
  diagonal:
    (n, cor, faces = null, desl = 0, inc = 0.5) =>
    (nome, q, cn, i) => {
      if (faces && !faces.includes(nome)) return;
      const c = cn.neb(cn.tomFace(i.n, cor), i.zm),
        d = 1 / n;
      for (let k = -2; k < n + 1; k += 1)
        if (((k % 2) + 2) % 2) {
          const a = (k + desl * 2) * d;
          cn.face([q(a + inc * d * 2, 0), q(a + d + inc * d * 2, 0), q(a + d, 1), q(a, 1)], c);
        }
    },
  /** setas (chevrons) apontando no sentido de v */
  setas:
    (n, cor, faces = ['topo'], desl = 0, g2 = 0.5) =>
    (nome, q, cn, i) => {
      if (faces && !faces.includes(nome)) return;
      const c = cn.neb(cn.tomFace(i.n, cor), i.zm);
      for (let k = -1; k < n; k++) {
        const v = (k + desl) / n,
          h = g2 / n,
          p = 0.55 / n;
        cn.face([q(0.12, v), q(0.5, v + p), q(0.88, v), q(0.88, v + h), q(0.5, v + p + h), q(0.12, v + h)], c);
      }
    },
  xadrez:
    (a, b, cor, faces = null) =>
    (nome, q, cn, i) => {
      if (faces && !faces.includes(nome)) return;
      const c = cn.neb(cn.tomFace(i.n, cor), i.zm);
      for (let x = 0; x < a; x++)
        for (let y = 0; y < b; y++)
          if ((x + y) % 2) cn.face([q(x / a, y / b), q((x + 1) / a, y / b), q((x + 1) / a, (y + 1) / b), q(x / a, (y + 1) / b)], c);
    },
  bolas:
    (a, b, cor, faces = null, r = 0.3) =>
    (nome, q, cn, i) => {
      if (faces && !faces.includes(nome)) return;
      const c = cn.neb(cn.tomFace(i.n, cor), i.zm);
      for (let x = 0; x < a; x++)
        for (let y = 0; y < b; y++) {
          const p = [];
          for (let k = 0; k < 14; k++) {
            const w = (k / 14) * TAU;
            p.push(q((x + 0.5 + Math.cos(w) * r + (y % 2) * 0.0) / a, (y + 0.5 + Math.sin(w) * r) / b));
          }
          cn.face(p, c);
        }
    },
  borda:
    (e, cor, faces = null) =>
    (nome, q, cn, i) => {
      if (faces && !faces.includes(nome)) return;
      const c = cn.neb(cn.tomFace(i.n, cor), i.zm);
      for (const [a, b, d, f] of [
        [0, 0, 1, e],
        [0, 1 - e, 1, 1],
        [0, 0, e, 1],
        [1 - e, 0, 1, 1],
      ])
        cn.face([q(a, b), q(d, b), q(d, f), q(a, f)], c);
    },
  junta:
    (...ps) =>
    (...a) =>
      ps.forEach((p) => p(...a)),
};
export { rgb };
