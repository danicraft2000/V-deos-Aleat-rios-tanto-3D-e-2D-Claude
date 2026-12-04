// Elementos 2D: textos com máscara, cartões de vidro, etiquetas, ícones vetoriais, dinheiro, fundo e acabamento.
import { W, H, clamp, lerp, easeOutCubic, easeOutBack, easeInCubic, rng, canvas, brl } from './util.js';

export const COR = {
  ouro: '#FFC94A', ouroEsc: '#E0A01E', azul: '#4DA3FF', verde: '#36E39A', coral: '#FF5A6E', roxo: '#A77BFF',
  laranja: '#FF9F43', branco: '#F4F6FB', cinza: '#9AA3B8', cinzaEsc: '#5D667D', ciano: '#5FE1FF',
};
export const CAIXINHAS = [
  { id: 'reserva', nome: 'RESERVA', valor: 1000, pct: 11, cor: COR.verde, icone: 'shield', obs: 'NÃO SE TOCA' },
  { id: 'colecao', nome: 'COLEÇÃO FAT', valor: 5400, pct: 62, cor: COR.azul, icone: 'gamepad', obs: 'OS 5 CONSOLES' },
  { id: 'reparos', nome: 'REPAROS', valor: 450, pct: 5, cor: COR.laranja, icone: 'wrench', obs: 'LIMPEZA E FRETE' },
  { id: 'projetos', nome: 'PROJETOS', valor: 1900, pct: 22, cor: COR.roxo, icone: 'music', obs: '99FREELAS' },
];

export function font(size, weight = 800) {
  return `${weight} ${size}px "Montserrat"`;
}

export function roundRect(ctx, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

// ------------------------------------------------------------------ texto "rico": *trecho* sai na cor de destaque
function segs(str) {
  return str.split('*').map((s, i) => ({ s, hi: i % 2 === 1 })).filter((p) => p.s.length);
}
export function richWidth(ctx, str) {
  return segs(str).reduce((a, p) => a + ctx.measureText(p.s).width, 0);
}
export function drawRich(ctx, str, x, y, o = {}) {
  const w = richWidth(ctx, str);
  let cx = o.align === 'left' ? x : o.align === 'right' ? x - w : x - w / 2;
  const save = ctx.textAlign;
  ctx.textAlign = 'left';
  for (const p of segs(str)) {
    ctx.fillStyle = p.hi ? o.accent ?? COR.ouro : o.color ?? COR.branco;
    ctx.fillText(p.s, cx, y);
    cx += ctx.measureText(p.s).width;
  }
  ctx.textAlign = save;
  return w;
}

/**
 * Linha de texto que sobe por trás de uma máscara (entrada) e desce (saída).
 * o: { size, weight, align, color, accent, dur, out, tracking, shadow, alpha }
 */
export function line(ctx, str, x, y, t, t0, o = {}) {
  const size = o.size ?? 64, dur = o.dur ?? 0.5, out = o.out ?? Infinity;
  const pin = clamp((t - t0) / dur), pout = clamp((t - out) / (o.outDur ?? 0.35));
  if (pin <= 0 || pout >= 1) return 0;
  ctx.save();
  ctx.font = font(size, o.weight ?? 900);
  ctx.letterSpacing = `${o.tracking ?? 0}px`;
  ctx.textBaseline = 'alphabetic';
  ctx.beginPath();
  ctx.rect(0, y - size * 1.02, W, size * 1.32);
  ctx.clip();
  const dy = (1 - easeOutCubic(pin)) * size * 1.15 - easeInCubic(pout) * size * 1.15;
  ctx.globalAlpha = (o.alpha ?? 1) * Math.min(1, pin * 1.6) * (1 - pout);
  if (o.shadow !== false) {
    ctx.shadowColor = 'rgba(0,0,0,0.55)';
    ctx.shadowBlur = size * 0.4;
    ctx.shadowOffsetY = size * 0.08;
  }
  const w = drawRich(ctx, str, x, y + dy, o);
  ctx.restore();
  return w;
}

/** Bloco de várias linhas com entrada escalonada. lines: [{t, size, ...}] */
export function block(ctx, lines, x, y, t, t0, o = {}) {
  let yy = y;
  lines.forEach((ln, i) => {
    const L = typeof ln === 'string' ? { t: ln } : ln;
    const size = L.size ?? o.size ?? 64;
    yy += size;
    line(ctx, L.t, x + (L.dx ?? 0), yy, t, t0 + i * (o.stagger ?? 0.1), { ...o, ...L, size });
    yy += size * (o.gap ?? 0.28);
  });
}

/** Etiqueta (pílula) com ícone opcional. Retorna a largura. */
export function pill(ctx, str, cx, cy, o = {}) {
  const size = o.size ?? 36;
  ctx.save();
  ctx.font = font(size, o.weight ?? 800);
  ctx.letterSpacing = `${o.tracking ?? 1}px`;
  ctx.textBaseline = 'middle';
  const icon = o.icon ? size * 1.25 : 0;
  const w = richWidth(ctx, str) + size * 1.3 + icon, h = size * 1.9;
  const x = o.align === 'left' ? cx : o.align === 'right' ? cx - w : cx - w / 2;
  const sc = o.scale ?? 1;
  ctx.globalAlpha *= o.alpha ?? 1;
  ctx.translate(x + w / 2, cy);
  ctx.scale(sc, sc);
  ctx.translate(-w / 2, 0);
  ctx.shadowColor = 'rgba(0,0,0,0.45)';
  ctx.shadowBlur = 24;
  ctx.shadowOffsetY = 8;
  ctx.fillStyle = o.bg ?? 'rgba(14,18,30,0.86)';
  roundRect(ctx, 0, -h / 2, w, h, h / 2);
  ctx.fill();
  ctx.shadowColor = 'transparent';
  if (o.border) { ctx.strokeStyle = o.border; ctx.lineWidth = 3; ctx.stroke(); }
  if (o.icon) ICON[o.icon](ctx, size * 0.65 + size * 0.5, 0, size * 0.95, o.iconColor ?? o.color ?? COR.branco);
  drawRich(ctx, str, size * 0.65 + icon, 2, { align: 'left', color: o.color, accent: o.accent });
  ctx.restore();
  return w;
}

/** Pílula com entrada "pop" no tempo t0 (e saída em out). */
export function popPill(ctx, str, cx, cy, t, t0, o = {}) {
  const p = clamp((t - t0) / 0.38), q = clamp((t - (o.out ?? Infinity)) / 0.25);
  if (p <= 0 || q >= 1) return;
  pill(ctx, str, cx, cy, { ...o, scale: lerp(0.5, 1, easeOutBack(p, 2.2)) * (1 - 0.2 * q), alpha: Math.min(1, p * 2) * (1 - q) });
}

/** Cartão de vidro escuro (x, y = canto superior esquerdo). */
export function card(ctx, x, y, w, h, o = {}) {
  const r = o.radius ?? 34;
  ctx.save();
  ctx.globalAlpha *= o.alpha ?? 1;
  ctx.shadowColor = 'rgba(0,0,0,0.5)';
  ctx.shadowBlur = 50;
  ctx.shadowOffsetY = 20;
  roundRect(ctx, x, y, w, h, r);
  ctx.fillStyle = o.bg ?? 'rgba(14,18,31,0.84)';
  ctx.fill();
  ctx.shadowColor = 'transparent';
  const g = ctx.createLinearGradient(0, y, 0, y + h);
  g.addColorStop(0, 'rgba(255,255,255,0.09)');
  g.addColorStop(0.5, 'rgba(255,255,255,0.0)');
  ctx.fillStyle = g;
  ctx.fill();
  ctx.lineWidth = 2;
  ctx.strokeStyle = o.border ?? 'rgba(255,255,255,0.14)';
  ctx.stroke();
  if (o.accent) {
    ctx.save();
    ctx.clip();
    ctx.fillStyle = o.accent;
    ctx.fillRect(x, y, o.accentW ?? 10, h);
    ctx.restore();
  }
  ctx.restore();
}

/** Valor em reais com dígitos de largura fixa (o contador não "dança"). */
export function money(ctx, value, x, y, o = {}) {
  const size = o.size ?? 120;
  const str = (o.prefix ?? 'R$ ') + brl(value, o.cents);
  ctx.save();
  ctx.font = font(size, o.weight ?? 900);
  ctx.textBaseline = 'alphabetic';
  const dw = ctx.measureText('0').width;
  const wOf = (c) => (/[0-9]/.test(c) ? dw : ctx.measureText(c).width);
  const total = [...str].reduce((a, c) => a + wOf(c), 0);
  let cx = o.align === 'left' ? x : o.align === 'right' ? x - total : x - total / 2;
  if (o.glow) { ctx.shadowColor = o.glow; ctx.shadowBlur = size * 0.45; }
  else { ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = size * 0.3; ctx.shadowOffsetY = size * 0.06; }
  let grad = null;
  if (o.gold) {
    grad = ctx.createLinearGradient(0, y - size * 0.8, 0, y + size * 0.1);
    grad.addColorStop(0, '#FFF1B8');
    grad.addColorStop(0.45, '#FFC94A');
    grad.addColorStop(1, '#C98A12');
  }
  for (const c of str) {
    ctx.fillStyle = grad ?? o.color ?? COR.branco;
    const w = wOf(c);
    ctx.textAlign = 'center';
    ctx.fillText(c, cx + w / 2, y);
    cx += w;
  }
  ctx.restore();
  return total;
}

// ------------------------------------------------------------------ ícones vetoriais (sem fontes de emoji)
function stroke(ctx, color, w) { ctx.strokeStyle = color; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; }
export const ICON = {
  shield(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c;
    ctx.beginPath(); ctx.moveTo(0, -s * 0.48); ctx.lineTo(s * 0.4, -s * 0.32); ctx.lineTo(s * 0.36, s * 0.08);
    ctx.quadraticCurveTo(s * 0.28, s * 0.36, 0, s * 0.5); ctx.quadraticCurveTo(-s * 0.28, s * 0.36, -s * 0.36, s * 0.08);
    ctx.lineTo(-s * 0.4, -s * 0.32); ctx.closePath(); ctx.fill();
    stroke(ctx, 'rgba(0,0,0,0.55)', s * 0.09); ctx.beginPath(); ctx.moveTo(-s * 0.15, 0); ctx.lineTo(-s * 0.02, s * 0.13); ctx.lineTo(s * 0.18, -s * 0.12); ctx.stroke();
    ctx.restore();
  },
  gamepad(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c;
    ctx.beginPath(); ctx.moveTo(-s * 0.3, -s * 0.22); ctx.lineTo(s * 0.3, -s * 0.22);
    ctx.quadraticCurveTo(s * 0.5, -s * 0.22, s * 0.52, s * 0.05); ctx.quadraticCurveTo(s * 0.56, s * 0.38, s * 0.36, s * 0.3);
    ctx.lineTo(s * 0.18, s * 0.12); ctx.lineTo(-s * 0.18, s * 0.12); ctx.lineTo(-s * 0.36, s * 0.3);
    ctx.quadraticCurveTo(-s * 0.56, s * 0.38, -s * 0.52, s * 0.05); ctx.quadraticCurveTo(-s * 0.5, -s * 0.22, -s * 0.3, -s * 0.22); ctx.fill();
    ctx.fillStyle = 'rgba(0,0,0,0.55)';
    ctx.fillRect(-s * 0.34, -s * 0.05, s * 0.18, s * 0.05); ctx.fillRect(-s * 0.275, -s * 0.115, s * 0.05, s * 0.18);
    for (const [dx, dy] of [[0.27, -0.1], [0.35, -0.02], [0.27, 0.06], [0.19, -0.02]]) { ctx.beginPath(); ctx.arc(dx * s, dy * s, s * 0.035, 0, 6.283); ctx.fill(); }
    ctx.restore();
  },
  wrench(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(-0.78);
    ctx.fillStyle = c; ctx.fillRect(-s * 0.07, -s * 0.12, s * 0.14, s * 0.6);
    ctx.beginPath(); ctx.arc(0, -s * 0.22, s * 0.2, 0, 6.283); ctx.fill();
    ctx.fillStyle = 'rgba(0,0,0,0.0)'; ctx.globalCompositeOperation = 'destination-out';
    ctx.fillRect(-s * 0.07, -s * 0.48, s * 0.14, s * 0.22); ctx.restore();
  },
  music(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c;
    ctx.beginPath(); ctx.ellipse(-s * 0.22, s * 0.28, s * 0.15, s * 0.11, -0.4, 0, 6.283); ctx.fill();
    ctx.beginPath(); ctx.ellipse(s * 0.26, s * 0.18, s * 0.15, s * 0.11, -0.4, 0, 6.283); ctx.fill();
    ctx.fillRect(-s * 0.1, -s * 0.4, s * 0.07, s * 0.68); ctx.fillRect(s * 0.38, -s * 0.5, s * 0.07, s * 0.68);
    ctx.beginPath(); ctx.moveTo(-s * 0.1, -s * 0.4); ctx.lineTo(s * 0.45, -s * 0.5); ctx.lineTo(s * 0.45, -s * 0.34); ctx.lineTo(-s * 0.1, -s * 0.24); ctx.fill();
    ctx.restore();
  },
  lock(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c;
    roundRect(ctx, -s * 0.32, -s * 0.06, s * 0.64, s * 0.5, s * 0.08); ctx.fill();
    stroke(ctx, c, s * 0.1); ctx.beginPath(); ctx.arc(0, -s * 0.1, s * 0.2, Math.PI, 0); ctx.lineTo(s * 0.2, 0); ctx.moveTo(-s * 0.2, -s * 0.1); ctx.lineTo(-s * 0.2, 0); ctx.stroke();
    ctx.fillStyle = 'rgba(0,0,0,0.5)'; ctx.beginPath(); ctx.arc(0, s * 0.15, s * 0.07, 0, 6.283); ctx.fill();
    ctx.restore();
  },
  check(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); stroke(ctx, c, s * 0.16);
    ctx.beginPath(); ctx.moveTo(-s * 0.3, 0); ctx.lineTo(-s * 0.08, s * 0.24); ctx.lineTo(s * 0.34, -s * 0.24); ctx.stroke(); ctx.restore();
  },
  checkCircle(ctx, x, y, s, c) {
    ctx.save(); ctx.fillStyle = c; ctx.beginPath(); ctx.arc(x, y, s * 0.5, 0, 6.283); ctx.fill(); ctx.restore();
    ICON.check(ctx, x, y, s * 0.75, '#0b0f18');
  },
  cross(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); stroke(ctx, c, s * 0.16);
    ctx.beginPath(); ctx.moveTo(-s * 0.3, -s * 0.3); ctx.lineTo(s * 0.3, s * 0.3); ctx.moveTo(s * 0.3, -s * 0.3); ctx.lineTo(-s * 0.3, s * 0.3); ctx.stroke(); ctx.restore();
  },
  cart(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); stroke(ctx, c, s * 0.09);
    ctx.beginPath(); ctx.moveTo(-s * 0.48, -s * 0.34); ctx.lineTo(-s * 0.32, -s * 0.34); ctx.lineTo(-s * 0.2, s * 0.16); ctx.lineTo(s * 0.34, s * 0.16); ctx.lineTo(s * 0.44, -s * 0.2); ctx.lineTo(-s * 0.27, -s * 0.2); ctx.stroke();
    ctx.fillStyle = c; ctx.beginPath(); ctx.arc(-s * 0.14, s * 0.34, s * 0.07, 0, 6.283); ctx.arc(s * 0.28, s * 0.34, s * 0.07, 0, 6.283); ctx.fill();
    ctx.restore();
  },
  warning(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c; ctx.lineJoin = 'round'; ctx.strokeStyle = c; ctx.lineWidth = s * 0.12;
    ctx.beginPath(); ctx.moveTo(0, -s * 0.44); ctx.lineTo(s * 0.48, s * 0.38); ctx.lineTo(-s * 0.48, s * 0.38); ctx.closePath(); ctx.stroke(); ctx.fill();
    ctx.fillStyle = '#10131c'; ctx.fillRect(-s * 0.045, -s * 0.16, s * 0.09, s * 0.3); ctx.beginPath(); ctx.arc(0, s * 0.25, s * 0.055, 0, 6.283); ctx.fill();
    ctx.restore();
  },
  calendar(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c;
    roundRect(ctx, -s * 0.42, -s * 0.34, s * 0.84, s * 0.76, s * 0.1); ctx.fill();
    ctx.fillStyle = 'rgba(0,0,0,0.5)'; ctx.fillRect(-s * 0.42, -s * 0.16, s * 0.84, s * 0.05);
    for (let i = 0; i < 3; i++) for (let k = 0; k < 2; k++) ctx.fillRect(-s * 0.28 + i * s * 0.22, s * 0.0 + k * s * 0.18, s * 0.12, s * 0.1);
    ctx.fillStyle = c; ctx.fillRect(-s * 0.26, -s * 0.46, s * 0.08, s * 0.18); ctx.fillRect(s * 0.18, -s * 0.46, s * 0.08, s * 0.18);
    ctx.restore();
  },
  phone(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c;
    roundRect(ctx, -s * 0.26, -s * 0.46, s * 0.52, s * 0.92, s * 0.1); ctx.fill();
    ctx.fillStyle = 'rgba(0,0,0,0.55)'; roundRect(ctx, -s * 0.2, -s * 0.36, s * 0.4, s * 0.66, s * 0.04); ctx.fill();
    ctx.restore();
  },
  star(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c; ctx.beginPath();
    for (let i = 0; i < 10; i++) { const r = i % 2 ? s * 0.22 : s * 0.5, a = -Math.PI / 2 + (i * Math.PI) / 5; ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
    ctx.closePath(); ctx.fill(); ctx.restore();
  },
  clock(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); stroke(ctx, c, s * 0.1);
    ctx.beginPath(); ctx.arc(0, 0, s * 0.42, 0, 6.283); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, -s * 0.26); ctx.lineTo(0, 0); ctx.lineTo(s * 0.18, s * 0.1); ctx.stroke(); ctx.restore();
  },
  film(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c;
    roundRect(ctx, -s * 0.46, -s * 0.2, s * 0.92, s * 0.62, s * 0.06); ctx.fill();
    ctx.save(); ctx.translate(-s * 0.46, -s * 0.22); ctx.rotate(-0.25); ctx.fillRect(0, -s * 0.18, s * 0.94, s * 0.16); ctx.restore();
    ctx.fillStyle = 'rgba(0,0,0,0.55)';
    for (let i = 0; i < 4; i++) ctx.fillRect(-s * 0.4 + i * s * 0.22, s * 0.0, s * 0.12, s * 0.06);
    ctx.restore();
  },
  pencil(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(0.78); ctx.fillStyle = c;
    ctx.fillRect(-s * 0.09, -s * 0.42, s * 0.18, s * 0.66);
    ctx.beginPath(); ctx.moveTo(-s * 0.09, s * 0.24); ctx.lineTo(s * 0.09, s * 0.24); ctx.lineTo(0, s * 0.44); ctx.fill(); ctx.restore();
  },
  arrowUp(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); stroke(ctx, c, s * 0.14);
    ctx.beginPath(); ctx.moveTo(0, s * 0.4); ctx.lineTo(0, -s * 0.36); ctx.moveTo(-s * 0.28, -s * 0.1); ctx.lineTo(0, -s * 0.38); ctx.lineTo(s * 0.28, -s * 0.1); ctx.stroke(); ctx.restore();
  },
  arrowDown(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(Math.PI); ICON.arrowUp(ctx, 0, 0, s, c); ctx.restore();
  },
  tv(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c;
    roundRect(ctx, -s * 0.48, -s * 0.32, s * 0.96, s * 0.66, s * 0.1); ctx.fill();
    ctx.fillStyle = 'rgba(0,0,0,0.55)'; roundRect(ctx, -s * 0.38, -s * 0.23, s * 0.62, s * 0.48, s * 0.06); ctx.fill();
    stroke(ctx, c, s * 0.06); ctx.beginPath(); ctx.moveTo(-s * 0.2, -s * 0.48); ctx.lineTo(0, -s * 0.32); ctx.lineTo(s * 0.2, -s * 0.48); ctx.stroke();
    ctx.restore();
  },
  coin(ctx, x, y, s, c) {
    ctx.save(); ctx.fillStyle = c; ctx.beginPath(); ctx.arc(x, y, s * 0.46, 0, 6.283); ctx.fill();
    ctx.fillStyle = 'rgba(0,0,0,0.45)'; ctx.font = font(s * 0.42, 900); ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('R$', x, y + s * 0.03);
    ctx.restore();
  },
  card(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c;
    roundRect(ctx, -s * 0.48, -s * 0.31, s * 0.96, s * 0.62, s * 0.08); ctx.fill();
    ctx.fillStyle = 'rgba(0,0,0,0.55)'; ctx.fillRect(-s * 0.48, -s * 0.17, s * 0.96, s * 0.11);
    ctx.fillStyle = 'rgba(255,255,255,0.75)'; ctx.fillRect(-s * 0.36, s * 0.1, s * 0.3, s * 0.07);
    ctx.restore();
  },
  box(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c;
    ctx.beginPath(); ctx.moveTo(0, -s * 0.42); ctx.lineTo(s * 0.42, -s * 0.2); ctx.lineTo(s * 0.42, s * 0.28); ctx.lineTo(0, s * 0.48); ctx.lineTo(-s * 0.42, s * 0.28); ctx.lineTo(-s * 0.42, -s * 0.2); ctx.closePath(); ctx.fill();
    stroke(ctx, 'rgba(0,0,0,0.5)', s * 0.06); ctx.beginPath(); ctx.moveTo(-s * 0.42, -s * 0.2); ctx.lineTo(0, 0); ctx.lineTo(s * 0.42, -s * 0.2); ctx.moveTo(0, 0); ctx.lineTo(0, s * 0.48); ctx.stroke();
    ctx.restore();
  },
  sparkle(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c; ctx.beginPath();
    for (let i = 0; i < 8; i++) { const r = i % 2 ? s * 0.12 : s * 0.5, a = (i * Math.PI) / 4; ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
    ctx.closePath(); ctx.fill(); ctx.restore();
  },
  plus(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); stroke(ctx, c, s * 0.16);
    ctx.beginPath(); ctx.moveTo(-s * 0.3, 0); ctx.lineTo(s * 0.3, 0); ctx.moveTo(0, -s * 0.3); ctx.lineTo(0, s * 0.3); ctx.stroke(); ctx.restore();
  },
  rewind(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c;
    for (const dx of [-s * 0.22, s * 0.22]) { ctx.beginPath(); ctx.moveTo(dx + s * 0.22, -s * 0.3); ctx.lineTo(dx - s * 0.22, 0); ctx.lineTo(dx + s * 0.22, s * 0.3); ctx.fill(); }
    ctx.restore();
  },
  pin(ctx, x, y, s, c) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = c;
    ctx.beginPath(); ctx.arc(0, -s * 0.12, s * 0.32, Math.PI * 0.85, Math.PI * 2.15); ctx.lineTo(0, s * 0.48); ctx.closePath(); ctx.fill();
    ctx.fillStyle = 'rgba(0,0,0,0.5)'; ctx.beginPath(); ctx.arc(0, -s * 0.12, s * 0.12, 0, 6.283); ctx.fill(); ctx.restore();
  },
};

// ------------------------------------------------------------------ fundo e acabamento
const _bokeh = [];
export function initFx() {
  const r = rng(77);
  for (let i = 0; i < 46; i++) _bokeh.push({ x: r(), y: r(), s: 10 + r() * 46, sp: 0.004 + r() * 0.012, ph: r() * 6.28, a: 0.05 + r() * 0.16 });
  for (let k = 0; k < 6; k++) {
    const c = canvas(270, 480), x = c.getContext('2d'), d = x.createImageData(270, 480), rr = rng(300 + k);
    for (let i = 0; i < d.data.length; i += 4) {
      const v = rr() * 255;
      d.data[i] = d.data[i + 1] = d.data[i + 2] = v;
      d.data[i + 3] = 255;
    }
    x.putImageData(d, 0, 0);
    _noise.push(c);
  }
  _vig = canvas(W, H);
  const v = _vig.getContext('2d');
  const g = v.createRadialGradient(W / 2, H * 0.46, H * 0.28, W / 2, H * 0.5, H * 0.78);
  g.addColorStop(0, 'rgba(0,0,0,0)');
  g.addColorStop(1, 'rgba(0,0,0,0.72)');
  v.fillStyle = g;
  v.fillRect(0, 0, W, H);
}
const _noise = [];
let _vig = null;
export function noiseCanvas(i) { return _noise[((i % _noise.length) + _noise.length) % _noise.length]; }

/** Fundo escuro com degradê e bokeh. o: { top, bottom, glow:[cor, x, y, raio, alpha], bokeh: cor } */
export function bg(ctx, t, o = {}) {
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, o.top ?? '#0b1020');
  g.addColorStop(1, o.bottom ?? '#04050a');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
  for (const gl of o.glows ?? []) {
    const [c, x, y, r, a] = gl;
    const rg = ctx.createRadialGradient(x, y, 0, x, y, r);
    rg.addColorStop(0, c);
    rg.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.save();
    ctx.globalAlpha = a ?? 0.5;
    ctx.fillStyle = rg;
    ctx.fillRect(0, 0, W, H);
    ctx.restore();
  }
  if (o.bokeh !== false) {
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    for (const b of _bokeh) {
      const y = ((b.y - t * b.sp) % 1 + 1) % 1;
      const x = b.x + Math.sin(t * 0.3 + b.ph) * 0.01;
      ctx.globalAlpha = b.a * (0.6 + 0.4 * Math.sin(t * 1.3 + b.ph)) * (o.bokehAlpha ?? 1);
      const rg = ctx.createRadialGradient(x * W, y * H, 0, x * W, y * H, b.s);
      rg.addColorStop(0, o.bokeh ?? 'rgba(255,214,140,1)');
      rg.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = rg;
      ctx.fillRect(x * W - b.s, y * H - b.s, b.s * 2, b.s * 2);
    }
    ctx.restore();
  }
}

/** Acabamento: vinheta escura e grão leve de filme. */
export function finish(ctx, t, o = {}) {
  const f = Math.floor(t * 30);
  ctx.save();
  ctx.globalAlpha = o.vignette ?? 1;
  ctx.drawImage(_vig, 0, 0);
  ctx.globalCompositeOperation = 'overlay';
  ctx.globalAlpha = o.grain ?? 0.05;
  ctx.drawImage(noiseCanvas(f), 0, 0, W, H);
  ctx.restore();
}

/** Escurecida rápida nos cortes entre cenas. */
export function dips(ctx, t, cuts, o = {}) {
  let a = 0;
  for (const c of cuts) {
    const d = t - c;
    if (d > -0.14 && d < 0) a = Math.max(a, (1 + d / 0.14) * 0.92);
    if (d >= 0 && d < 0.22) a = Math.max(a, (1 - d / 0.22) * 0.92);
  }
  if (a <= 0) return;
  ctx.fillStyle = `rgba(${o.color ?? '0,0,0'},${a})`;
  ctx.fillRect(0, 0, W, H);
}

/** Flash (branco ou cor). */
export function flash(ctx, t, t0, dur = 0.45, max = 1, color = '255,255,255') {
  const p = (t - t0) / dur;
  if (p < -0.12 || p > 1) return;
  const a = p < 0 ? (1 + p / 0.12) * max : (1 - easeOutCubic(p)) * max;
  ctx.fillStyle = `rgba(${color},${clamp(a)})`;
  ctx.fillRect(0, 0, W, H);
}

/** Faixas de tracking (efeito de fita) sobre o que já está desenhado. */
const _snap = canvas(W, H);
export function tracking(ctx, t, intensity = 1, seed = 1) {
  if (intensity <= 0) return;
  const s = _snap.getContext('2d');
  s.clearRect(0, 0, W, H);
  s.drawImage(ctx.canvas, 0, 0);
  const r = rng(Math.floor(t * 30) * 13 + seed);
  const bands = Math.round(3 + 6 * intensity);
  for (let i = 0; i < bands; i++) {
    const y = r() * H, h = 8 + r() * 70 * intensity, dx = (r() - 0.5) * 110 * intensity;
    ctx.drawImage(_snap, 0, y, W, h, dx, y, W, h);
  }
  const by = ((t * 900) % (H + 300)) - 150;
  const g = ctx.createLinearGradient(0, by - 70, 0, by + 70);
  g.addColorStop(0, 'rgba(255,255,255,0)');
  g.addColorStop(0.5, `rgba(255,255,255,${0.16 * intensity})`);
  g.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, by - 70, W, 140);
}

/** Separação RGB + fatias deslocadas (glitch). */
export function glitch(ctx, t, amount = 1, seed = 3) {
  if (amount <= 0) return;
  const s = _snap.getContext('2d');
  s.clearRect(0, 0, W, H);
  s.drawImage(ctx.canvas, 0, 0);
  const r = rng(Math.floor(t * 30) * 31 + seed);
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  ctx.globalAlpha = 0.3 * amount;
  ctx.filter = 'sepia(1) saturate(8) hue-rotate(-50deg)';
  ctx.drawImage(_snap, 16 * amount, 0);
  ctx.filter = 'sepia(1) saturate(8) hue-rotate(150deg)';
  ctx.drawImage(_snap, -16 * amount, 0);
  ctx.filter = 'none';
  ctx.restore();
  for (let i = 0; i < 6 * amount; i++) {
    const y = r() * H, h = 20 + r() * 120, dx = (r() - 0.5) * 170 * amount;
    ctx.drawImage(_snap, 0, y, W, h, dx, y, W, h);
  }
}

/** Partículas de brilho subindo. */
export function sparkles(ctx, t, seed, o = {}) {
  const r = rng(seed), n = o.n ?? 30;
  const x0 = o.x ?? 0, y0 = o.y ?? 0, w = o.w ?? W, h = o.h ?? H;
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  for (let i = 0; i < n; i++) {
    const x = x0 + r() * w, yy = r() * h, sp = 40 + r() * 120, ph = r() * 6.28, s = 2 + r() * 5;
    const y = y0 + (((yy - t * sp) % h) + h) % h;
    ctx.globalAlpha = Math.max(0, (0.35 + 0.65 * Math.sin(t * 4 + ph)) * (o.alpha ?? 0.8));
    ICON.sparkle(ctx, x, y, s * 3, o.color ?? '#fff3c4');
  }
  ctx.restore();
}

/** Linha fina com brilho (para gráficos, linhas do tempo e feixes). */
export function glowLine(ctx, pts, color, width = 6, glow = 24) {
  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.strokeStyle = color;
  ctx.shadowColor = color;
  ctx.shadowBlur = glow;
  ctx.lineWidth = width;
  ctx.beginPath();
  pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
  ctx.stroke();
  ctx.restore();
}
