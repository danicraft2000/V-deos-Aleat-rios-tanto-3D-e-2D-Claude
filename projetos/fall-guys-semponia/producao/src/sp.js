// São Paulo ao entardecer e a fachada da casa do DANICRAFT2000.
import { TAU, TINTA, lerp, rng, hash, ruido2, mc, rgb, sombraDe, grad, gradR, suave, poli, arred, fixo, plano } from './nucleo.js';
import { nuvem } from './fx.js';
import { linha, peca, capsula } from './boneco.js';

const LW = 3000,
  LH = 1500,
  OX = 540,
  OY = 210; // camadas maiores que a tela: o ponto (0,0) da tela fica em (OX,OY)
const camada = (nome, f) =>
  fixo('sp_' + nome, LW, LH, (g) => {
    g.translate(OX, OY);
    f(g);
  });
const poe = (g, cam, prof, img) => plano(g, cam, prof, () => g.drawImage(img, -OX, -OY));

function janelas(
  g,
  x,
  y,
  w,
  h,
  nx,
  ny,
  { apagada = 'rgba(40,10,70,.5)', acesa = ['#ffe27a', '#ffc64a', '#fff3b8'], prob = 0.42, sem = 1, mx = 0.3, my = 0.38 } = {},
) {
  const cw = w / nx,
    ch = h / ny;
  for (let i = 0; i < nx; i++)
    for (let j = 0; j < ny; j++) {
      const q = hash(i * 131 + j * 17 + sem * 977);
      g.fillStyle = q < prob ? acesa[Math.floor(q * 997) % acesa.length] : apagada;
      g.fillRect(x + (i + mx / 2) * cw, y + (j + my / 2) * ch, cw * (1 - mx), ch * (1 - my));
    }
}
/** prédio comum: face, lado na sombra, janelas e coisas no telhado */
function predio(g, x, y1, w, h, cor, sem, { lw = 3, lado = 0.26, nx, ny, prob, tinta = TINTA, topo = true, sol = '#ff9a5a' } = {}) {
  const y = y1 - h,
    s = w * lado,
    q = rng(sem * 7 + 3);
  if (topo) {
    // caixa d'água, casa de máquinas e antena
    const bx = x + w * (0.2 + q() * 0.3),
      bw = w * (0.25 + q() * 0.2),
      bh = 14 + q() * 26;
    g.fillStyle = mc(cor, '#3a1650', 0.35);
    g.fillRect(bx, y - bh, bw, bh + 4);
    g.lineWidth = lw * 0.8;
    g.strokeStyle = tinta;
    g.strokeRect(bx, y - bh, bw, bh + 4);
    if (q() < 0.6) {
      const ax = bx + bw * q(),
        ah = 40 + q() * 70;
      linha(
        g,
        [
          [ax, y - bh],
          [ax, y - bh - ah],
        ],
        lw * 0.8,
        tinta,
      );
      linha(
        g,
        [
          [ax - 9, y - bh - ah * 0.7],
          [ax + 9, y - bh - ah * 0.7],
        ],
        lw * 0.6,
        tinta,
      );
    }
  }
  g.fillStyle = cor;
  g.fillRect(x, y, w, h);
  g.fillStyle = sombraDe(cor, 0.42);
  g.fillRect(x + w - s, y, s, h);
  g.fillStyle = rgb(sol, 0.55);
  g.fillRect(x, y, 5, h);
  g.fillRect(x, y, w - s, 5);
  const cx = nx ?? Math.max(2, Math.round((w - s) / 22)),
    cy = ny ?? Math.max(3, Math.round(h / 26));
  janelas(g, x + 9, y + 14, w - s - 14, h - 14, cx, cy, { sem, prob });
  g.save();
  g.globalAlpha *= 0.55;
  janelas(g, x + w - s + 3, y + 14, s - 6, h - 14, Math.max(1, Math.round(s / 20)), cy, { sem: sem + 50, prob: (prob ?? 0.42) * 0.7 });
  g.restore();
  g.lineWidth = lw;
  g.strokeStyle = tinta;
  g.lineJoin = 'round';
  g.strokeRect(x, y, w, h);
  linha(
    g,
    [
      [x + w - s, y],
      [x + w - s, y1],
    ],
    lw * 0.7,
    tinta,
  );
}
const cx = (g, x, y, w, h, cor, lw = 3) => {
  g.fillStyle = cor;
  g.fillRect(x, y, w, h);
  if (lw) {
    g.lineWidth = lw;
    g.strokeStyle = TINTA;
    g.lineJoin = 'round';
    g.strokeRect(x, y, w, h);
  }
};

/** Farol Santander (Altino Arantes), o "Banespão" */
function altino(g, x, y1) {
  const c = '#f3d9c8',
    s = '#b98aa6',
    T = (cx0, y, w, h) => {
      cx(g, cx0 - w / 2, y, w, h, c);
      g.fillStyle = s;
      g.fillRect(cx0 + w * 0.2, y + 1.5, w * 0.3 - 1.5, h - 3);
      g.fillStyle = 'rgba(255,150,80,.55)';
      g.fillRect(cx0 - w / 2 + 1.5, y + 1.5, 6, h - 3);
      const n = Math.max(3, Math.round(w / 13));
      for (let i = 1; i < n; i++) {
        g.fillStyle = 'rgba(80,30,90,.42)';
        g.fillRect(cx0 - w / 2 + (w * i) / n - 2.6, y + 12, 5.2, h - 12);
      }
      for (let j = 0; j < h / 22; j++)
        for (let i = 1; i < n; i++)
          if (hash(i * 7 + j * 13 + w) < 0.35) {
            g.fillStyle = '#ffe58a';
            g.fillRect(cx0 - w / 2 + (w * i) / n - 2.6, y + 18 + j * 22, 5.2, 9);
          }
      g.lineWidth = 3;
      g.strokeStyle = TINTA;
      g.strokeRect(cx0 - w / 2, y, w, h);
    };
  T(x - 74, y1 - 300, 74, 300);
  T(x + 74, y1 - 300, 74, 300);
  T(x, y1 - 420, 118, 420);
  T(x, y1 - 486, 86, 70);
  T(x, y1 - 528, 60, 44);
  T(x, y1 - 556, 38, 30);
  g.fillStyle = '#fff3b0';
  g.fillRect(x - 11, y1 - 578, 22, 22);
  g.lineWidth = 3;
  g.strokeStyle = TINTA;
  g.strokeRect(x - 11, y1 - 578, 22, 22);
  linha(
    g,
    [
      [x, y1 - 578],
      [x, y1 - 668],
    ],
    4,
    TINTA,
  );
}
function italia(g, x, y1) {
  const w = 118,
    h = 470,
    y = y1 - h,
    c = '#7b4a86';
  const p = arred(
    [
      [x - w / 2, y],
      [x + w / 2, y],
      [x + w / 2, y1],
      [x - w / 2, y1],
    ],
    [26, 26, 0.1, 0.1],
  );
  g.fillStyle = c;
  g.fill(p);
  g.save();
  g.clip(p);
  g.fillStyle = '#4c2a6a';
  g.fillRect(x + w * 0.18, y, w, h);
  for (let i = 0; i < 12; i++) {
    g.fillStyle = i < 8 ? '#b77a9a' : '#6a3f84';
    g.fillRect(x - w / 2 + 6 + i * 9.6, y + 40, 3.4, h);
  }
  for (let j = 0; j < 22; j++)
    for (let i = 0; i < 11; i++)
      if (hash(i * 11 + j * 29) < 0.34) {
        g.fillStyle = '#ffd66a';
        g.fillRect(x - w / 2 + 10 + i * 9.6, y + 50 + j * 19, 5.4, 9);
      }
  g.fillStyle = '#ffd98c';
  g.fillRect(x - w / 2, y + 16, w, 9);
  g.fillStyle = 'rgba(255,150,80,.6)';
  g.fillRect(x - w / 2, y, 6, h);
  g.restore();
  g.lineWidth = 3;
  g.strokeStyle = TINTA;
  g.stroke(p);
  cx(g, x - 26, y - 22, 52, 22, '#5a3476');
  linha(
    g,
    [
      [x + 8, y - 22],
      [x + 8, y - 92],
    ],
    3.4,
    TINTA,
  );
}
/** Copan: a onda de concreto do Niemeyer */
function copan(g, x, y1, w, h) {
  const n = 60,
    onda = (u) => Math.sin(u * TAU * 1.05 + 0.5),
    top = (u) => y1 - h - onda(u) * 17,
    P = (u, v) => [x + u * w, lerp(top(u), y1, v)];
  const c = [];
  for (let i = 0; i <= n; i++) c.push(P(i / n, 0));
  const corpo = poli([...c, [x + w, y1], [x, y1]]);
  g.fillStyle = '#d9a9b4';
  g.fill(corpo);
  g.save();
  g.clip(corpo);
  for (let i = 0; i < n; i++) {
    const u = i / n,
      d = Math.cos(u * TAU * 1.05 + 0.5);
    g.fillStyle = d > 0 ? rgb('#ffc9a0', 0.55 * d) : rgb('#5a2a78', -0.62 * d);
    g.fillRect(x + u * w, y1 - h - 30, w / n + 1, h + 30);
  }
  const an = 17;
  for (let j = 0; j < an; j++) {
    const v0 = (j + 0.45) / an,
      v1 = (j + 0.98) / an,
      a = [],
      b = [];
    for (let i = 0; i <= n; i++) {
      a.push(P(i / n, v0));
      b.push(P(i / n, v1));
    }
    g.fillStyle = 'rgba(70,24,90,.62)';
    g.fill(poli([...a, ...b.reverse()]));
    for (let i = 0; i < 42; i++)
      if (hash(i * 3 + j * 41) < 0.3) {
        const p = P((i + 0.2) / 42, v0 + 0.012),
          q = P((i + 0.75) / 42, v1 - 0.01);
        g.fillStyle = '#ffdc78';
        g.fillRect(p[0], p[1], q[0] - p[0], q[1] - p[1]);
      }
  }
  g.restore();
  g.lineWidth = 3.4;
  g.strokeStyle = TINTA;
  g.lineJoin = 'round';
  g.stroke(corpo);
}
function masp(g, x, y1) {
  const w = 470,
    h = 150,
    y = y1 - 206;
  cx(g, x + 34, y1 - 30, w - 68, 30, '#6b3a72'); // subsolo
  cx(g, x + 20, y + 26, w - 40, h - 44, '#7fb6c9');
  g.fillStyle = '#3d6f96';
  g.fillRect(x + 22, y + 76, w - 44, h - 96);
  for (let i = 1; i < 24; i++)
    linha(
      g,
      [
        [x + 20 + (i * (w - 40)) / 24, y + 27],
        [x + 20 + (i * (w - 40)) / 24, y + h - 19],
      ],
      1.6,
      'rgba(20,8,40,.6)',
    );
  for (let i = 0; i < 24; i++)
    if (hash(i * 5 + 2) < 0.55) {
      g.fillStyle = 'rgba(255,226,130,.85)';
      g.fillRect(x + 23 + (i * (w - 40)) / 24, y + 32, 14, 40);
    }
  cx(g, x + 14, y + h - 20, w - 28, 16, '#d8c6d8');
  for (const k of [0, 1]) {
    const px = k ? x + w - 34 : x;
    cx(g, px, y - 6, 34, 212, k ? '#c51f33' : '#ff3b45');
    g.fillStyle = 'rgba(90,0,60,.45)';
    g.fillRect(px + 22, y - 4, 10.5, 208);
  }
  cx(g, x - 6, y - 14, w + 12, 26, '#ff3b45');
  g.fillStyle = 'rgba(90,0,60,.4)';
  g.fillRect(x - 4, y + 3, w + 8, 7.5);
}
function torre(g, x, y1, h, cor2) {
  // antena da Paulista
  const w = 46,
    y = y1 - h,
    n = Math.round(h / 38);
  for (let i = 0; i < n; i++) {
    const a = i / n,
      b = (i + 1) / n,
      wa = lerp(w, 5, a) / 2,
      wb = lerp(w, 5, b) / 2,
      ya = lerp(y1, y, a),
      yb = lerp(y1, y, b),
      c = i % 2 ? cor2 : '#ffe9e0';
    for (const l of [
      [
        [x - wa, ya],
        [x - wb, yb],
      ],
      [
        [x + wa, ya],
        [x + wb, yb],
      ],
      [
        [x - wa, ya],
        [x + wb, yb],
      ],
      [
        [x + wa, ya],
        [x - wb, yb],
      ],
      [
        [x - wb, yb],
        [x + wb, yb],
      ],
    ]) {
      linha(g, l, 5.2, TINTA);
    }
    for (const l of [
      [
        [x - wa, ya],
        [x - wb, yb],
      ],
      [
        [x + wa, ya],
        [x + wb, yb],
      ],
      [
        [x - wa, ya],
        [x + wb, yb],
      ],
      [
        [x + wa, ya],
        [x - wb, yb],
      ],
    ])
      linha(g, l, 2.4, c);
  }
  linha(
    g,
    [
      [x, y],
      [x, y - 60],
    ],
    4,
    TINTA,
  );
  for (const [dx, dy] of [
    [-10, 0.35],
    [11, 0.55],
    [-9, 0.7],
  ]) {
    g.fillStyle = '#e9d9ea';
    g.beginPath();
    g.ellipse(x + dx, lerp(y1, y, dy), 9, 11, 0, 0, TAU);
    g.fill();
    g.lineWidth = 2;
    g.strokeStyle = TINTA;
    g.stroke();
  }
}
/** Ponte Estaiada: o X com cabos amarelos */
function estaiada(g, x, y1) {
  const h = 660,
    y = y1 - h,
    w = 250,
    deck = y1 - 170,
    L = (a, b, k) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k)];
  const A0 = [x - w / 2, y1 + 30],
    A1 = [x + w * 0.36, y],
    B0 = [x + w / 2, y1 + 30],
    B1 = [x - w * 0.36, y];
  const tab = (dx, lado) => {
    const pts = [],
      p2 = [];
    for (let i = 0; i <= 30; i++) {
      const u = i / 30,
        xx = x + lado * u * 1100,
        yy = deck + dx + 26 * Math.sin(u * 2.6) * 1.2 + u * u * 40;
      pts.push([xx, yy - 11]);
      p2.push([xx, yy + 15]);
    }
    return [pts, p2];
  };
  const cabos = (A, B, lado, dx) => {
    for (let i = 0; i < 17; i++) {
      const k = 0.5 + 0.5 * (i / 16),
        t = L(A, B, k),
        u = 0.12 + (i / 16) * 0.72,
        xx = x + lado * u * 1000,
        yy = deck + dx + 26 * Math.sin(u * 0.91 * 2.6) * 1.2 + (u * 0.91) ** 2 * 40 - 10;
      g.lineWidth = 3.8;
      g.strokeStyle = 'rgba(40,10,50,.7)';
      g.beginPath();
      g.moveTo(...t);
      g.lineTo(xx, yy);
      g.stroke();
      g.lineWidth = 2;
      g.strokeStyle = '#ffd23c';
      g.stroke();
    }
  };
  for (const [dx, lado] of [
    [-30, -1],
    [-8, 1],
  ]) {
    const [a, b] = tab(dx, lado),
      c = poli([...a, ...b.reverse()]);
    g.fillStyle = '#8c6aa0';
    g.fill(c);
    g.lineWidth = 3;
    g.strokeStyle = TINTA;
    g.stroke(c);
  }
  cabos(B0, B1, 1, -8);
  const perna = (p, q, c1, c2) => {
    const pa = poli([
      [p[0] - 24, p[1]],
      [p[0] + 24, p[1]],
      [q[0] + 15, q[1]],
      [q[0] - 15, q[1]],
    ]);
    g.fillStyle = c1;
    g.fill(pa);
    g.save();
    g.clip(pa);
    g.translate(13, 0);
    g.fillStyle = c2;
    g.fill(pa);
    g.restore();
    g.lineWidth = 3.6;
    g.strokeStyle = TINTA;
    g.lineJoin = 'round';
    g.stroke(pa);
  };
  perna(B0, B1, '#d8b4c4', '#7a4c8c');
  perna(A0, A1, '#ffe0cf', '#a87aa6');
  cabos(A0, A1, -1, -30);
  cx(g, x - w * 0.36, deck - 42, w * 0.72, 22, '#c89ab8');
  for (const [dx, lado] of [
    [24, -1],
    [44, 1],
  ]) {
    const [a, b] = tab(dx, lado),
      c = poli([...a, ...b.reverse()]);
    g.fillStyle = '#b48cb6';
    g.fill(c);
    g.lineWidth = 3;
    g.strokeStyle = TINTA;
    g.stroke(c);
    g.fillStyle = '#ffd98c';
    for (let i = 1; i < 30; i++) g.fillRect(a[i][0] - 2, a[i][1] - 5, 4, 4);
  }
}
/** casinhas de tijolo com caixa d'água azul na frente */
function casinhas(g, x0, x1, y1, sem) {
  const q = rng(sem);
  let x = x0;
  while (x < x1) {
    const w = 120 + q() * 110,
      h = 90 + q() * 120,
      y = y1 - h + q() * 40,
      c = ['#b8552f', '#c96a3a', '#a8472f', '#d9b48c', '#8f7ac0', '#6fa8a0', '#d98a5a'][Math.floor(q() * 7)];
    cx(g, x, y, w, 420, c, 4);
    g.fillStyle = sombraDe(c, 0.45);
    g.fillRect(x + w * 0.7, y + 2, w * 0.3 - 2, 420);
    if (q() < 0.6) {
      g.strokeStyle = 'rgba(60,14,30,.45)';
      g.lineWidth = 1.6;
      for (let j = 1; j < 14; j++) {
        g.beginPath();
        g.moveTo(x + 2, y + j * 13);
        g.lineTo(x + w * 0.7, y + j * 13);
        g.stroke();
        for (let i = 0; i < 5; i++) {
          const xx = x + 8 + i * w * 0.15 + (j % 2) * w * 0.07;
          g.beginPath();
          g.moveTo(xx, y + j * 13);
          g.lineTo(xx, y + j * 13 + 13);
          g.stroke();
        }
      }
    }
    const jw = w * 0.24,
      jh = 34,
      jx = x + w * 0.16,
      jy = y + 32,
      ac = q() < 0.75;
    cx(g, jx, jy, jw, jh, ac ? '#ffe58a' : '#3a2466', 3);
    linha(
      g,
      [
        [jx + jw / 2, jy],
        [jx + jw / 2, jy + jh],
      ],
      2,
      TINTA,
    );
    if (q() < 0.7) {
      cx(g, jx + jw * 1.5, jy, jw, jh, q() < 0.6 ? '#ffd06a' : '#33205c', 3);
    }
    cx(g, x - 6, y - 10, w + 12, 14, mc(c, '#e8d6d0', 0.5), 3.4);
    if (q() < 0.42) {
      // caixa d'água
      const bx = x + w * (0.15 + q() * 0.4),
        by = y - 10;
      cx(g, bx - 5, by - 14, 62, 14, '#8a6a78', 3);
      const p = poli([
        [bx, by - 14],
        [bx + 52, by - 14],
        [bx + 46, by - 62],
        [bx + 6, by - 62],
      ]);
      g.fillStyle = '#2f8df0';
      g.fill(p);
      g.save();
      g.clip(p);
      g.fillStyle = '#1a5cb8';
      g.fillRect(bx + 34, by - 70, 40, 60);
      g.restore();
      g.lineWidth = 3.4;
      g.strokeStyle = TINTA;
      g.stroke(p);
      cx(g, bx + 2, by - 72, 48, 11, '#4aa4ff', 3.2);
    } else {
      const ax = x + w * 0.5;
      linha(
        g,
        [
          [ax, y - 10],
          [ax, y - 86],
        ],
        3.4,
        TINTA,
      );
      for (let i = 0; i < 4; i++)
        linha(
          g,
          [
            [ax - 26 + i * 5, y - 84 + i * 11],
            [ax + 26 - i * 5, y - 84 + i * 11],
          ],
          2.6,
          TINTA,
        );
    }
    x += w + 2;
  }
}

/** t = tempo; cam = câmera 2D; noite 0..1 */
export function saoPaulo(g, t, cam) {
  const ceuS = camada('ceu', (q) => {
    q.fillStyle = grad(q, 0, -OY, 0, 720, [
      [0, '#241056'],
      [0.28, '#5a1f86'],
      [0.52, '#c23a86'],
      [0.74, '#ff7a55'],
      [0.9, '#ffb95a'],
      [1, '#ffe08a'],
    ]);
    q.fillRect(-OX, -OY, LW, LH);
    for (let i = 0; i < 130; i++) {
      q.globalAlpha = hash(i) * 0.8;
      q.fillStyle = '#fff';
      q.beginPath();
      q.arc(hash(i + 7) * LW - OX, hash(i + 99) ** 1.6 * 420 - OY, 0.8 + hash(i + 3) * 1.6, 0, TAU);
      q.fill();
    }
    q.globalAlpha = 1;
    q.globalCompositeOperation = 'lighter';
    q.fillStyle = gradR(q, 1130, 610, 0, 900, [
      [0, 'rgba(255,240,170,.95)'],
      [0.13, 'rgba(255,190,90,.55)'],
      [0.45, 'rgba(255,90,60,.22)'],
      [1, 'rgba(255,60,90,0)'],
    ]);
    q.fillRect(-OX, -OY, LW, LH);
    q.globalCompositeOperation = 'source-over';
    q.fillStyle = '#fff6cf';
    q.beginPath();
    q.arc(1130, 600, 118, 0, TAU);
    q.fill();
  });
  const nuv = camada('nuvens', (q) => {
    // faixas finas de nuvem acesas por baixo
    for (let i = 0; i < 17; i++) {
      const y = -60 + i * 38 + hash(i) * 26,
        k = i / 17,
        x = hash(i * 3) * LW - OX,
        w = 420 + hash(i * 5) * 800,
        p = [];
      for (let j = 0; j <= 12; j++) p.push([x + (j / 12 - 0.5) * w, y - Math.sin((j / 12) * Math.PI) * (14 + 30 * hash(i * 13 + j))]);
      for (let j = 12; j >= 0; j--) p.push([x + (j / 12 - 0.5) * w * 0.96, y + 6 * hash(i * 17 + j)]);
      const c = suave(p);
      q.fillStyle = mc('#8a3aa0', '#ff9a6a', k);
      q.globalAlpha = 0.75;
      q.fill(c);
      q.save();
      q.clip(c);
      q.translate(0, 9);
      q.globalAlpha = 0.9;
      q.fillStyle = mc('#ff86a8', '#ffe6a0', k);
      q.lineWidth = 7;
      q.strokeStyle = q.fillStyle;
      q.stroke(c);
      q.restore();
    }
    q.globalAlpha = 1;
    nuvem(q, 160, 300, 1.15, 4, { cor: '#ff9d9a', som: '#a2489a', topo: '#ffd0a0' });
    nuvem(q, 1800, 250, 0.95, 8, { cor: '#ff94a0', som: '#93419c', topo: '#ffc79a' });
    nuvem(q, -260, 200, 1.1, 5, { cor: '#e0709c', som: '#7a3696', topo: '#ffab98' });
  });
  const longe = camada('longe', (q) => {
    const r = rng(5);
    for (let k = 0; k < 2; k++) {
      q.fillStyle = k ? '#8e3f8c' : '#c65a86';
      let x = -OX;
      while (x < LW) {
        const w = 24 + r() * 58,
          h = 60 + r() * (k ? 170 : 230) * (0.6 + 0.4 * Math.sin(x * 0.004 + 1));
        q.fillRect(x, 690 - h, w + 1, 900);
        if (r() < 0.25) q.fillRect(x + w * 0.4, 690 - h - 34, 4, 40);
        x += w;
      }
      for (let i = 0; i < 320; i++) {
        q.fillStyle = `rgba(255,220,140,${0.25 + r() * 0.4})`;
        q.fillRect(r() * LW - OX, 560 + r() * 140, 4, 6);
      }
      q.fillStyle = k ? '#8e3f8c' : '#c65a86';
    }
    q.fillStyle = grad(q, 0, 470, 0, 760, [
      [0, 'rgba(255,150,110,0)'],
      [1, 'rgba(255,150,120,.55)'],
    ]);
    q.fillRect(-OX, 470, LW, 700);
  });
  const medio = camada('medio', (q) => {
    const P = [
      [-520, 300, 120],
      [-400, 380, 96],
      [-300, 260, 130],
      [-170, 420, 104],
      [-66, 300, 110],
      [44, 360, 90],
      [330, 330, 100],
      [430, 250, 90],
      [900, 300, 90],
      [1215, 340, 104],
      [1322, 270, 92],
      [1700, 380, 110],
      [1812, 300, 120],
      [1932, 420, 100],
      [2034, 330, 130],
      [2166, 380, 120],
    ];
    torre(q, 1268, 480, 330, '#ff3b45');
    torre(q, 946, 472, 250, '#ff5a3b');
    P.forEach(([x, h, w], i) => predio(q, x, 860, w, h + 90, ['#a4567e', '#7a4488', '#c07a86', '#8a4c90', '#b8687c'][i % 5], i + 3));
    altino(q, 640, 860);
    italia(q, 830, 860);
    copan(q, 905, 860, 330, 250);
    predio(q, 540, 880, 80, 230, '#915086', 31);
    predio(q, 730, 880, 74, 190, '#b06a84', 37);
    q.fillStyle = grad(q, 0, 560, 0, 900, [
      [0, 'rgba(255,120,110,0)'],
      [1, 'rgba(255,120,120,.5)'],
    ]);
    q.fillRect(-OX, 560, LW, 900);
  });
  const perto = camada('perto', (q) => {
    masp(q, 60, 900);
    estaiada(q, 1530, 930);
    predio(q, -300, 960, 170, 330, '#8a4788', 71);
    predio(q, -120, 960, 130, 250, '#a25a86', 72);
  });
  const frente = camada('frente', (q) => {
    q.fillStyle = '#3a1f56';
    q.fillRect(-OX, 905, LW, 500);
    casinhas(q, -OX, LW, 1010, 21);
  });
  poe(g, cam, 0.06, ceuS);
  plano(g, cam, 0.1, () => g.drawImage(nuv, -OX + t * 9, -OY));
  poe(g, cam, 0.22, longe);
  // luz vermelha das antenas
  poe(g, cam, 0.42, medio);
  plano(g, cam, 0.42, () => {
    g.save();
    g.globalCompositeOperation = 'lighter';
    const k = Math.max(0, Math.sin(t * 3.4)) ** 3;
    for (const [x, y] of [
      [1268, 92],
      [946, 164],
      [640, 192],
    ]) {
      g.fillStyle = gradR(g, x, y, 0, 34, [
        [0, `rgba(255,70,70,${0.95 * k + 0.05})`],
        [1, 'rgba(255,0,40,0)'],
      ]);
      g.fillRect(x - 36, y - 36, 72, 72);
    }
    g.restore();
    bandeira(g, 640, 196, t);
  });
  // trânsito
  poe(g, cam, 0.62, perto);
  plano(g, cam, 0.7, () => {
    g.fillStyle = '#4b2a68';
    g.fillRect(-700, 884, 3400, 90);
    g.fillStyle = '#5d3a7c';
    g.fillRect(-700, 884, 3400, 6);
    g.save();
    for (let i = 0; i < 70; i++) {
      const ida = i % 2,
        v = 150 + hash(i) * 120,
        x = ((((hash(i + 5) * 3400 + (ida ? 1 : -1) * t * v) % 3400) + 3400) % 3400) - 700,
        y = ida ? 934 : 906;
      carro(g, x, y, ida ? 1 : -1, i);
    }
    g.restore();
  });
  poe(g, cam, 0.95, frente);
}
function carro(g, x, y, d, i) {
  const c = ['#ff5a5a', '#ffffff', '#ffd23c', '#5ab4ff', '#2a2340', '#c9c9d8'][i % 6],
    o = i % 11 === 0;
  g.save();
  g.translate(x, y);
  g.scale(d, 1);
  if (o) {
    cx(g, -34, -30, 68, 26, '#ff4a3a', 2.4);
    g.fillStyle = '#ffe9a0';
    for (let k = 0; k < 5; k++) g.fillRect(-29 + k * 12, -25, 9, 9);
  } else {
    const p = suave([
      [-22, -4, 1],
      [-22, -12],
      [-12, -14],
      [-7, -22],
      [9, -22],
      [15, -13],
      [23, -11],
      [23, -4, 1],
    ]);
    g.fillStyle = c;
    g.fill(p);
    g.lineWidth = 2.2;
    g.strokeStyle = TINTA;
    g.stroke(p);
    g.fillStyle = '#2a1a4a';
    g.fill(
      poli([
        [-5, -19],
        [7, -19],
        [11, -13],
        [-8, -13],
      ]),
    );
  }
  g.fillStyle = TINTA;
  for (const k of [-1, 1]) {
    g.beginPath();
    g.arc(k * (o ? 20 : 12), -3, 5, 0, TAU);
    g.fill();
  }
  g.globalCompositeOperation = 'lighter';
  const L = o ? 34 : 23;
  g.fillStyle = gradR(g, L, -8, 0, 40, [
    [0, 'rgba(255,240,170,.9)'],
    [1, 'rgba(255,200,90,0)'],
  ]);
  g.fillRect(L - 8, -46, 60, 70);
  g.fillStyle = gradR(g, -L, -8, 0, 22, [
    [0, 'rgba(255,40,40,.95)'],
    [1, 'rgba(255,0,0,0)'],
  ]);
  g.fillRect(-L - 24, -32, 34, 44);
  g.restore();
}
/** bandeira do estado de São Paulo */
function bandeira(g, x, y, t) {
  const w = 74,
    h = 46,
    n = 10;
  for (let i = 0; i < n; i++) {
    const u = i / n,
      v = (i + 1) / n,
      a = Math.sin(u * 5 - t * 7) * 5 * u,
      b = Math.sin(v * 5 - t * 7) * 5 * v;
    for (let k = 0; k < 13; k++) {
      g.fillStyle = k % 2 ? '#fff' : '#1a1222';
      g.fillRect(x + u * w, y + (k * h) / 13 + (a + b) / 2, w / n + 0.8, h / 13 + 0.6);
    }
    if (u < 0.38) {
      g.fillStyle = '#ff2f3c';
      g.fillRect(x + u * w, y + (a + b) / 2, w / n + 0.8, h * 0.46);
    }
  }
}

export function helicoptero(g, x, y, s, t, d = 1) {
  g.save();
  g.translate(x, y);
  g.scale(s * d, s);
  g.rotate(0.12);
  const p = suave([
    [-30, -4],
    [-14, -20],
    [14, -20],
    [32, -6],
    [30, 8],
    [10, 14],
    [-20, 12],
  ]);
  capsula(p, [-26, -4, 6], [-88, -12, 2.6]);
  peca(g, p, { cor: '#ff7a3a', som: '#a8315a', luz: [-3, -5], lw: 2.4 });
  g.fillStyle = '#bff0ff';
  const v = suave([
    [6, -16],
    [16, -16],
    [29, -5],
    [26, 3],
    [8, 2],
  ]);
  g.fill(v);
  g.lineWidth = 2.2;
  g.strokeStyle = TINTA;
  g.stroke(v);
  linha(
    g,
    [
      [-20, 22],
      [22, 22],
    ],
    3,
    TINTA,
  );
  linha(
    g,
    [
      [-10, 13],
      [-12, 22],
    ],
    2.4,
    TINTA,
  );
  linha(
    g,
    [
      [12, 13],
      [14, 22],
    ],
    2.4,
    TINTA,
  );
  linha(
    g,
    [
      [0, -20],
      [0, -28],
    ],
    4,
    TINTA,
  );
  const r = Math.abs(Math.cos(t * 40));
  g.fillStyle = 'rgba(60,20,80,.32)';
  g.beginPath();
  g.ellipse(0, -29, 78, 5, 0, 0, TAU);
  g.fill();
  linha(
    g,
    [
      [-78 * r, -29],
      [78 * r, -29],
    ],
    3.4,
    'rgba(20,8,40,.85)',
  );
  g.fillStyle = 'rgba(60,20,80,.4)';
  g.beginPath();
  g.arc(-90, -13, 13, 0, TAU);
  g.fill();
  if (Math.sin(t * 9) > 0.4) {
    g.globalCompositeOperation = 'lighter';
    g.fillStyle = gradR(g, 0, 16, 0, 34, [
      [0, 'rgba(255,60,60,1)'],
      [1, 'rgba(255,0,0,0)'],
    ]);
    g.fillRect(-36, -20, 72, 72);
  }
  g.restore();
}
export function passaros(g, x, y, s, t, n = 9) {
  for (let i = 0; i < n; i++) {
    const k = i - (n - 1) / 2,
      px = x - Math.abs(k) * 34 * s + ruido2(t * 0.6, i) * 10,
      py = y + k * 20 * s + ruido2(t * 0.7, i + 40) * 8,
      a = Math.sin(t * 9 + i * 1.3) * 9 * s;
    g.lineWidth = 3 * s;
    g.strokeStyle = '#2a0f45';
    g.lineCap = 'round';
    g.lineJoin = 'round';
    g.beginPath();
    g.moveTo(px - 15 * s, py - a);
    g.quadraticCurveTo(px - 6 * s, py - 4 * s - a * 0.3, px, py);
    g.quadraticCurveTo(px + 6 * s, py - 4 * s - a * 0.3, px + 15 * s, py - a);
    g.stroke();
  }
}

// ------------------------------------------------------------------ fachada
export function fachada(g, t, cam, { tv = 1, luz = 1 } = {}) {
  const ceuN = fixo('fac_ceu', 2700, 1400, (q) => {
    q.translate(390, 160);
    q.fillStyle = grad(q, 0, -160, 0, 1000, [
      [0, '#170c44'],
      [0.45, '#4a1f7a'],
      [0.75, '#b03f86'],
      [1, '#ff8a5e'],
    ]);
    q.fillRect(-390, -160, 2700, 1400);
    for (let i = 0; i < 150; i++) {
      q.globalAlpha = 0.3 + hash(i) * 0.7;
      q.fillStyle = '#fff';
      q.beginPath();
      q.arc(hash(i + 7) * 2700 - 390, hash(i + 99) ** 1.4 * 620 - 160, 0.9 + hash(i + 3) * 1.9, 0, TAU);
      q.fill();
    }
    q.globalAlpha = 1;
    q.fillStyle = '#fff3c4';
    q.beginPath();
    q.arc(1560, 170, 54, 0, TAU);
    q.fill();
    q.fillStyle = '#ecd9a4';
    for (const [a, b, r] of [
      [1545, 160, 10],
      [1580, 185, 14],
      [1572, 146, 7],
    ]) {
      q.beginPath();
      q.arc(a, b, r, 0, TAU);
      q.fill();
    }
    nuvem(q, 300, 420, 1.3, 14, { cor: '#8a4aa6', som: '#4a2480', topo: '#c67ab8' });
    nuvem(q, 1900, 480, 1.5, 15, { cor: '#8f4ca8', som: '#4c2682', topo: '#cf80ba' });
  });
  const fundo = fixo('fac_fundo', 2700, 1400, (q) => {
    q.translate(390, 160);
    const r = rng(9);
    let x = -390;
    while (x < 2310) {
      const w = 90 + r() * 110,
        h = 160 + r() * 330;
      predio(q, x, 1010, w, h + 110, ['#4a2a78', '#56307e', '#3f2470'][Math.floor(r() * 3)], Math.floor(x + 900), { prob: 0.3, sol: '#b060c0' });
      x += w;
    }
  });
  const casa = fixo('fac_casa', 2700, 1400, (q) => {
    q.translate(390, 160);
    const tj = '#c9552f';
    // vizinhos
    cx(q, -390, 420, 560, 600, '#7a4a9c', 5);
    cx(q, -330, 500, 130, 150, '#33205c', 5);
    cx(q, -110, 500, 130, 150, '#ffd06a', 5);
    cx(q, 1700, 380, 640, 640, '#5a7ab0', 5);
    cx(q, 1800, 470, 150, 150, '#33205c', 5);
    cx(q, 2030, 470, 150, 150, '#33205c', 5);
    // corpo da casa
    cx(q, 330, 400, 1270, 620, '#f1c9a0', 6);
    q.fillStyle = 'rgba(110,40,120,.35)';
    q.fillRect(1260, 403, 337, 610);
    q.fillStyle = 'rgba(110,40,120,.28)';
    q.fillRect(333, 403, 1264, 34);
    cx(q, 330, 850, 1270, 150, '#b5563a', 6);
    q.strokeStyle = 'rgba(70,14,30,.5)';
    q.lineWidth = 2;
    for (let j = 0; j < 7; j++) {
      q.beginPath();
      q.moveTo(333, 850 + j * 22);
      q.lineTo(1597, 850 + j * 22);
      q.stroke();
      for (let i = 0; i < 22; i++) {
        q.beginPath();
        q.moveTo(345 + i * 58 + (j % 2) * 29, 850 + j * 22);
        q.lineTo(345 + i * 58 + (j % 2) * 29, 872 + j * 22);
        q.stroke();
      }
    }
    // telhado de barro
    const te = poli([
      [250, 410],
      [1680, 410],
      [1500, 170],
      [430, 170],
    ]);
    q.fillStyle = tj;
    q.fill(te);
    q.save();
    q.clip(te);
    for (let j = 0; j < 9; j++)
      for (let i = 0; i < 52; i++) {
        const y = 170 + j * 27,
          e = lerp(0.76, 1, j / 9),
          xx = 965 + (i - 26 + (j % 2) * 0.5) * 29 * e;
        q.fillStyle = hash(i * 3 + j * 57) < 0.5 ? '#d9663a' : '#b8462c';
        q.beginPath();
        q.arc(xx, y + 12, 15 * e, 0, Math.PI);
        q.fill();
        q.lineWidth = 2;
        q.strokeStyle = 'rgba(70,12,30,.75)';
        q.stroke();
        q.fillStyle = 'rgba(255,190,120,.35)';
        q.beginPath();
        q.arc(xx - 5, y + 13, 4, 0, TAU);
        q.fill();
      }
    q.fillStyle = 'rgba(60,10,90,.35)';
    q.fill(
      poli([
        [1240, 160],
        [1700, 160],
        [1700, 420],
        [1330, 420],
      ]),
    );
    q.restore();
    q.lineWidth = 6;
    q.strokeStyle = TINTA;
    q.lineJoin = 'round';
    q.stroke(te);
    cx(q, 420, 152, 1090, 26, '#e07a48', 5);
    cx(q, 240, 402, 1450, 24, '#e9d0b8', 5);
    // porta azul e número
    cx(q, 1130, 545, 190, 445, '#2f6fd0', 6);
    q.fillStyle = 'rgba(20,10,80,.35)';
    q.fillRect(1258, 548, 59, 440);
    for (const [a, b] of [
      [1152, 570],
      [1152, 760],
    ]) {
      q.lineWidth = 4;
      q.strokeStyle = '#163f8c';
      q.strokeRect(a, b, 146, 170);
    }
    q.fillStyle = '#ffd23c';
    q.beginPath();
    q.arc(1156, 800, 10, 0, TAU);
    q.fill();
    q.lineWidth = 3;
    q.strokeStyle = TINTA;
    q.stroke();
    cx(q, 1370, 590, 150, 66, '#1f57b8', 5);
    q.fillStyle = '#fff';
    q.font = '52px Lilita';
    q.textAlign = 'center';
    q.textBaseline = 'middle';
    q.fillText('2000', 1445, 626);
    q.lineWidth = 3;
    q.strokeStyle = '#fff';
    q.strokeRect(1378, 598, 134, 50);
    // capacho, vaso
    cx(q, 1120, 985, 210, 18, '#5a3a78', 4);
    const v = poli([
      [1400, 900],
      [1500, 900],
      [1482, 990],
      [1418, 990],
    ]);
    q.fillStyle = '#b95f54';
    q.fill(v);
    q.lineWidth = 5;
    q.stroke(v);
    for (let i = 0; i < 9; i++) {
      const a = -Math.PI / 2 + (i - 4) * 0.24;
      const p = suave([
        [1450, 900],
        [1450 + Math.cos(a - 0.1) * 80, 900 + Math.sin(a - 0.1) * 80],
        [1450 + Math.cos(a) * 140, 900 + Math.sin(a) * 140, 1],
        [1450 + Math.cos(a + 0.12) * 78, 900 + Math.sin(a + 0.12) * 78],
      ]);
      q.fillStyle = i % 2 ? '#2f9a4c' : '#46b85a';
      q.fill(p);
      q.lineWidth = 3.4;
      q.strokeStyle = TINTA;
      q.stroke(p);
    }
  });
  const rua = fixo('fac_rua', 2700, 1400, (q) => {
    q.translate(390, 160); // calçada com o mapa de São Paulo em mosaico
    q.fillStyle = '#d9cfe2';
    q.fillRect(-390, 985, 2700, 120);
    const u = 60;
    for (let i = -7; i < 40; i++)
      for (let j = 0; j < 2; j++) {
        const x = i * u,
          y = 985 + j * u,
          k = (i + j) % 2;
        q.fillStyle = '#4a3a62';
        if (k)
          q.fill(
            poli([
              [x, y],
              [x + u, y],
              [x + u, y + u * 0.5],
              [x + u * 0.5, y + u * 0.5],
              [x + u * 0.5, y + u],
              [x, y + u],
            ]),
          );
        else
          q.fill(
            poli([
              [x + u * 0.5, y],
              [x + u, y],
              [x + u, y + u],
              [x, y + u],
              [x, y + u * 0.5],
              [x + u * 0.5, y + u * 0.5],
            ]),
          );
      }
    q.fillStyle = 'rgba(60,20,110,.38)';
    q.fillRect(-390, 985, 2700, 130);
    q.lineWidth = 5;
    q.strokeStyle = TINTA;
    q.beginPath();
    q.moveTo(-390, 985);
    q.lineTo(2310, 985);
    q.stroke();
    cx(q, -390, 1100, 2700, 24, '#a89ab8', 4);
    q.fillStyle = '#332450';
    q.fillRect(-390, 1124, 2700, 200);
  });
  const poste = fixo('fac_poste', 2700, 1400, (q) => {
    q.translate(390, 160);
    cx(q, 120, -160, 44, 1290, '#9a8cae', 6);
    q.fillStyle = 'rgba(50,20,90,.45)';
    q.fillRect(146, -157, 15, 1284);
    cx(q, -20, 60, 330, 22, '#7a5a4a', 5);
    cx(q, 20, 150, 250, 18, '#7a5a4a', 5);
    for (const x of [0, 70, 220, 290]) {
      cx(q, x - 8, 34, 16, 26, '#e8e2f2', 4);
    }
    const p = arred(
      [
        [176, 190],
        [262, 190],
        [262, 310],
        [176, 310],
      ],
      16,
    );
    q.fillStyle = '#8f98b4';
    q.fill(p);
    q.save();
    q.clip(p);
    q.fillStyle = 'rgba(50,20,90,.45)';
    q.fillRect(236, 190, 40, 130);
    q.restore();
    q.lineWidth = 5;
    q.strokeStyle = TINTA;
    q.stroke(p);
    for (const x of [195, 219, 243]) cx(q, x - 6, 170, 12, 22, '#e8e2f2', 4);
  });
  poe2(g, cam, 0.08, ceuN);
  poe2(g, cam, 0.3, fundo);
  plano(g, cam, 1, () => {
    g.drawImage(casa, -390, -160);
    // janela com a luz da TV
    const f = luz * (0.72 + 0.28 * ruido2(t * 7, 3));
    cx(g, 480, 545, 430, 270, '#182a5a', 6);
    g.save();
    g.beginPath();
    g.rect(483, 548, 424, 264);
    g.clip();
    g.fillStyle = mc('#182a5a', '#58c8ff', 0.75 * f * tv);
    g.fillRect(480, 545, 430, 270);
    g.fillStyle = gradR(g, 770, 700, 10, 330, [
      [0, rgb('#e6fbff', 0.9 * f * tv)],
      [1, 'rgba(80,180,255,0)'],
    ]);
    g.fillRect(480, 545, 430, 270);
    // silhueta dele no sofá
    g.fillStyle = '#131b3e';
    g.fill(
      arred(
        [
          [520, 720],
          [690, 720],
          [690, 830],
          [520, 830],
        ],
        26,
      ),
    );
    g.fill(
      arred(
        [
          [560, 640],
          [632, 640],
          [632, 716],
          [560, 716],
        ],
        7,
      ),
    );
    g.fill(
      poli([
        [566, 596],
        [626, 596],
        [626, 632],
        [648, 642],
        [544, 642],
        [566, 632],
      ]),
    );
    g.fillStyle = 'rgba(255,190,140,.55)';
    g.fill(
      poli([
        [483, 548],
        [540, 548],
        [512, 690],
        [530, 812],
        [483, 812],
      ]),
    );
    g.fill(
      poli([
        [907, 548],
        [850, 548],
        [880, 690],
        [860, 812],
        [907, 812],
      ]),
    );
    g.restore();
    g.lineWidth = 12;
    g.strokeStyle = '#f7efe6';
    g.strokeRect(480, 545, 430, 270);
    g.lineWidth = 9;
    g.beginPath();
    g.moveTo(695, 545);
    g.lineTo(695, 815);
    g.stroke();
    g.lineWidth = 4;
    g.strokeStyle = TINTA;
    g.strokeRect(472, 537, 446, 286);
    g.strokeRect(487, 552, 201, 256);
    g.strokeRect(702, 552, 201, 256);
    cx(g, 462, 818, 466, 24, '#e9d0b8', 5);
    g.save();
    g.globalCompositeOperation = 'lighter';
    g.fillStyle = gradR(g, 695, 700, 120, 620, [
      [0, rgb('#4ab8ff', 0.34 * f * tv)],
      [1, 'rgba(40,120,255,0)'],
    ]);
    g.fillRect(60, 60, 1300, 1000);
    g.restore();
  });
  poe2(g, cam, 1.05, rua);
  // fios balançando + poste
  plano(g, cam, 1.28, () => {
    g.lineCap = 'round';
    for (const [x, y, lw, d] of [
      [0, 34, 4, 120],
      [70, 34, 4, 134],
      [220, 34, 4, 128],
      [290, 34, 4, 140],
      [40, 150, 6, 170],
      [250, 150, 5, 190],
      [140, 330, 7, 210],
    ])
      for (const s of [-1, 1]) {
        const sw = Math.sin(t * 1.4 + x) * 6;
        g.lineWidth = lw;
        g.strokeStyle = '#150b1c';
        g.beginPath();
        g.moveTo(x, y);
        g.bezierCurveTo(x + s * 500, y + d + sw, x + s * 1000, y + d + sw, x + s * 1650, y - 10);
        g.bezierCurveTo(x + s * 2000, y + d, x + s * 2400, y + d, x + s * 3000, y);
        g.stroke();
      }
    g.drawImage(poste, -390, -160);
  });
}
const poe2 = (g, cam, prof, img) => plano(g, cam, prof, () => g.drawImage(img, -390, -160));
