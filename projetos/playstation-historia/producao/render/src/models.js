// Modelos 3D feitos por código, a partir das fotos de referência (referencias/consoles/*.jpg).
// Medidas em "unidades" (1 unidade ≈ 10 cm). Frente do aparelho virada para +z, chão em y = 0.
import { THREE, mat, rbox, mesh, cyl, extrudeFlat, roundedRectShape, canvasTex, label, labelFlat, contactShadow } from './three3d.js';
import { rng } from './util.js';

// ------------------------------------------------------------------ os 4 símbolos
export const SIMB = ['tri', 'bola', 'xis', 'quad'];
export const SIMB_HEX = { tri: '#2ee6a8', bola: '#ff3d5a', xis: '#5b8cff', quad: '#ff6ad5' };
export const SIMB_COR = { tri: 0x2ee6a8, bola: 0xff3d5a, xis: 0x5b8cff, quad: 0xff6ad5 };

export function symbolShape(kind, s = 1, th = 0.2) {
  const sh = new THREE.Shape();
  if (kind === 'bola') {
    sh.absarc(0, 0, s, 0, Math.PI * 2, false);
    const h = new THREE.Path();
    h.absarc(0, 0, s - th, 0, Math.PI * 2, true);
    sh.holes.push(h);
  } else if (kind === 'quad') {
    const a = s * 0.86, b = a - th;
    sh.moveTo(-a, -a); sh.lineTo(a, -a); sh.lineTo(a, a); sh.lineTo(-a, a); sh.lineTo(-a, -a);
    const h = new THREE.Path();
    h.moveTo(-b, -b); h.lineTo(-b, b); h.lineTo(b, b); h.lineTo(b, -b); h.lineTo(-b, -b);
    sh.holes.push(h);
  } else if (kind === 'tri') {
    const R = s * 1.12, r = R - th * 2, oy = -s * 0.12;
    const pt = (rad, k) => [rad * Math.cos(Math.PI / 2 + k * 2.0944), oy + rad * Math.sin(Math.PI / 2 + k * 2.0944)];
    sh.moveTo(...pt(R, 0)); sh.lineTo(...pt(R, 1)); sh.lineTo(...pt(R, 2)); sh.lineTo(...pt(R, 0));
    const h = new THREE.Path();
    h.moveTo(...pt(r, 0)); h.lineTo(...pt(r, 2)); h.lineTo(...pt(r, 1)); h.lineTo(...pt(r, 0));
    sh.holes.push(h);
  } else {
    const w = th / 2, L = s * 0.95;
    const p = [[w, L], [w, w], [L, w], [L, -w], [w, -w], [w, -L], [-w, -L], [-w, -w], [-L, -w], [-L, w], [-w, w], [-w, L]]
      .map(([x, y]) => [(x - y) * Math.SQRT1_2, (x + y) * Math.SQRT1_2]);
    sh.moveTo(...p[0]);
    for (let i = 1; i < p.length; i++) sh.lineTo(...p[i]);
    sh.lineTo(...p[0]);
  }
  return sh;
}
/** Símbolo 3D (de pé, virado para +z). */
export function buildSymbol(kind, size = 1, depth = 0.22, o = {}) {
  const g = new THREE.ExtrudeGeometry(symbolShape(kind, size, size * 0.2), {
    depth, bevelEnabled: true, bevelThickness: depth * 0.25, bevelSize: size * 0.035, bevelSegments: 3, curveSegments: 48,
  });
  g.translate(0, 0, -depth / 2);
  const m = new THREE.MeshPhysicalMaterial({
    color: SIMB_COR[kind], roughness: 0.22, metalness: 0.05, clearcoat: 1, clearcoatRoughness: 0.05,
    emissive: SIMB_COR[kind], emissiveIntensity: o.emissive ?? 0.25,
  });
  const me = new THREE.Mesh(g, m);
  me.userData.kind = kind;
  return me;
}
/** Desenha o símbolo em 2D (para botões e textos). */
export function drawSymbol2D(x, kind, cx, cy, s, color, lw) {
  x.save();
  x.strokeStyle = color;
  x.lineWidth = lw ?? s * 0.22;
  x.lineJoin = 'miter';
  x.lineCap = 'butt';
  x.beginPath();
  if (kind === 'bola') x.arc(cx, cy, s * 0.82, 0, Math.PI * 2);
  else if (kind === 'quad') x.rect(cx - s * 0.7, cy - s * 0.7, s * 1.4, s * 1.4);
  else if (kind === 'tri') {
    const R = s * 0.95, oy = s * 0.12;
    for (let k = 0; k < 3; k++) {
      const a = -Math.PI / 2 + k * 2.0944;
      x[k ? 'lineTo' : 'moveTo'](cx + R * Math.cos(a), cy + oy + R * Math.sin(a));
    }
    x.closePath();
  } else {
    const L = s * 0.78;
    x.moveTo(cx - L, cy - L); x.lineTo(cx + L, cy + L);
    x.moveTo(cx + L, cy - L); x.lineTo(cx - L, cy + L);
  }
  x.stroke();
  x.restore();
}
const _glyphTex = {};
function glyphTex(kind, color) {
  const k = kind + color;
  if (!_glyphTex[k]) _glyphTex[k] = canvasTex(128, 128, (x) => drawSymbol2D(x, kind, 64, 64, 34, color, 11));
  return _glyphTex[k];
}

// ------------------------------------------------------------------ discos
const _discTex = {};
function discLabelTex(kind) {
  return (_discTex['l' + kind] ??= canvasTex(512, 512, (x) => {
    const g = x.createRadialGradient(256, 256, 40, 256, 256, 256);
    const base = kind === 'cd' ? ['#f4f4f6', '#c9ccd3'] : kind === 'dvd' ? ['#eef2ff', '#b9c4e8'] : ['#f2f3f7', '#c4c7d6'];
    g.addColorStop(0, base[0]); g.addColorStop(1, base[1]);
    x.fillStyle = g; x.fillRect(0, 0, 512, 512);
    x.fillStyle = '#20242e';
    x.font = '800 34px "Montserrat"'; x.textAlign = 'center'; x.textBaseline = 'middle';
    x.fillText(kind === 'cd' ? 'CD-ROM' : kind === 'dvd' ? 'DVD-ROM' : 'BD-ROM', 256, 380);
    SIMB.forEach((s, i) => drawSymbol2D(x, s, 256 + (i - 1.5) * 62, 140, 20, SIMB_HEX[s], 7));
    x.beginPath(); x.arc(256, 256, 70, 0, Math.PI * 2); x.fillStyle = '#d9dbe2'; x.fill();
  }));
}
function discDataTex(kind) {
  return (_discTex['d' + kind] ??= canvasTex(512, 512, (x) => {
    const base = kind === 'cd' ? '#08080a' : kind === 'dvd' ? '#1a3a8c' : '#8f93a8';
    x.fillStyle = base; x.fillRect(0, 0, 512, 512);
    const cg = x.createConicGradient(0, 256, 256);
    ['#ff3d5a', '#ffd400', '#2ee6a8', '#33c7ff', '#5b8cff', '#ff6ad5', '#ff3d5a'].forEach((c, i, a) => cg.addColorStop(i / (a.length - 1), c));
    x.globalAlpha = kind === 'cd' ? 0.22 : 0.35;
    x.fillStyle = cg; x.fillRect(0, 0, 512, 512);
    x.globalAlpha = 1;
    x.strokeStyle = 'rgba(255,255,255,0.06)';
    for (let r = 90; r < 250; r += 3) { x.beginPath(); x.arc(256, 256, r, 0, Math.PI * 2); x.stroke(); }
  }));
}
/** Disco (kind: 'cd' preto do PS1, 'dvd' azul do PS2, 'bd' prateado). De pé no plano xy, rótulo para +z. */
export function buildDisc(kind = 'cd', r = 0.6) {
  const g = new THREE.CylinderGeometry(r, r, 0.014, 96, 1, false);
  g.rotateX(Math.PI / 2);
  const hole = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.12, r * 0.12, 0.016, 48).rotateX(Math.PI / 2), mat.dark());
  const side = mat.metal(0xb8bcc8, 0.3);
  const top = new THREE.MeshPhysicalMaterial({ map: discLabelTex(kind), roughness: 0.45, metalness: 0.1 });
  const bottom = new THREE.MeshPhysicalMaterial({
    map: discDataTex(kind), roughness: 0.12, metalness: kind === 'cd' ? 0.6 : 0.85, clearcoat: 1,
    iridescence: 1, iridescenceIOR: 1.4, iridescenceThicknessRange: [180, 700],
  });
  const d = new THREE.Mesh(g, [side, top, bottom]);
  const grp = new THREE.Group();
  grp.add(d, hole);
  return grp;
}

// ------------------------------------------------------------------ controles
function padShape(o = {}) {
  const k = o.grip ?? 1;
  const s = new THREE.Shape();
  s.moveTo(0, 0.4);
  s.lineTo(0.5, 0.42);
  s.bezierCurveTo(0.7, 0.44, 0.8, 0.34, 0.8, 0.18);
  s.bezierCurveTo(0.8, 0.02, 0.86 * k, -0.3 * k, 0.8, -0.52 * k);
  s.bezierCurveTo(0.76, -0.68 * k, 0.52, -0.72 * k, 0.46, -0.58 * k);
  s.bezierCurveTo(0.4, -0.44 * k, 0.36, -0.26, 0.24, -0.2);
  s.bezierCurveTo(0.14, -0.16, 0.06, -0.16, 0, -0.16);
  s.bezierCurveTo(-0.06, -0.16, -0.14, -0.16, -0.24, -0.2);
  s.bezierCurveTo(-0.36, -0.26, -0.4, -0.44 * k, -0.46, -0.58 * k);
  s.bezierCurveTo(-0.52, -0.72 * k, -0.76, -0.68 * k, -0.8, -0.52 * k);
  s.bezierCurveTo(-0.86 * k, -0.3 * k, -0.8, 0.02, -0.8, 0.18);
  s.bezierCurveTo(-0.8, 0.34, -0.7, 0.44, -0.5, 0.42);
  s.lineTo(0, 0.4);
  return s;
}
/** Posição (x, y da forma) -> (x, z do mundo). */
const P = (x, y) => [x, -y];

function dpad(parent, cx, cy, top, color, size = 0.075) {
  const m = mat.plastic(color, 0.45);
  for (let k = 0; k < 4; k++) {
    const a = (k * Math.PI) / 2;
    const b = mesh(rbox(size, 0.04, size * 1.15, 0.012), m, 0, 0, 0, parent);
    const [x, z] = P(cx + Math.cos(a) * size * 0.95, cy + Math.sin(a) * size * 0.95);
    b.position.set(x, top + 0.015, z);
    b.rotation.y = -a + Math.PI / 2;
  }
  mesh(rbox(size * 0.9, 0.035, size * 0.9, 0.01), m, ...[P(cx, cy)].map(([x, z]) => [x, top + 0.012, z])[0], parent);
}
function faceButtons(parent, cx, cy, top, o = {}) {
  const sp = o.sp ?? 0.12, r = o.r ?? 0.05;
  const pos = { tri: [0, sp], bola: [sp, 0], xis: [0, -sp], quad: [-sp, 0] };
  const out = {};
  for (const kind of SIMB) {
    const g = new THREE.Group();
    const [x, z] = P(cx + pos[kind][0], cy + pos[kind][1]);
    g.position.set(x, top, z);
    mesh(cyl(r, 0.045, 32), mat.plastic(o.btn ?? 0x2a2a30, 0.35, { cc: 0.6 }), 0, 0.022, 0, g);
    const dec = new THREE.Mesh(new THREE.CircleGeometry(r * 0.92, 32),
      new THREE.MeshBasicMaterial({ map: glyphTex(kind, o.glyph?.[kind] ?? SIMB_HEX[kind]), transparent: true, depthWrite: false, toneMapped: false }));
    dec.rotation.x = -Math.PI / 2;
    dec.position.y = 0.0455;
    g.add(dec);
    parent.add(g);
    out[kind] = g;
  }
  return out;
}
function stick(parent, cx, cy, top, color) {
  const [x, z] = P(cx, cy);
  const g = new THREE.Group();
  g.position.set(x, top, z);
  mesh(cyl(0.075, 0.06, 32), mat.plastic(0x18181c, 0.6), 0, 0.03, 0, g);
  mesh(cyl(0.1, 0.03, 40), mat.plastic(color, 0.7), 0, 0.075, 0, g);
  mesh(new THREE.TorusGeometry(0.085, 0.012, 8, 40).rotateX(Math.PI / 2), mat.plastic(color, 0.8), 0, 0.09, 0, g);
  parent.add(g);
  return g;
}
function capsule(parent, cx, cy, top, color, w = 0.07) {
  const [x, z] = P(cx, cy);
  const m = mesh(rbox(w, 0.025, 0.03, 0.012), mat.plastic(color, 0.5), x, top + 0.01, z, parent);
  return m;
}
/** Controle. kind: 'ps1' (cinza, com analógicos), 'ds4', 'dualsense'. Deitado, gatilhos para -z. */
export function buildPad(kind = 'ps1') {
  const grp = new THREE.Group();
  const depth = kind === 'ps1' ? 0.16 : 0.18;
  const bevel = 0.045;
  const top = depth + bevel * 2;
  const bodyColor = kind === 'ps1' ? 0x707177 : kind === 'ds4' ? 0x17171c : 0xf1f1f4;
  const body = mesh(extrudeFlat(padShape({ grip: kind === 'ps1' ? 1.0 : 1.05 }), depth, bevel, 4, 40),
    kind === 'dualsense' ? mat.plastic(bodyColor, 0.42, { cc: 0.3 }) : mat.plastic(bodyColor, kind === 'ds4' ? 0.5 : 0.55, { cc: kind === 'ds4' ? 0.2 : 0 }), 0, 0, 0, grp);
  grp.userData.body = body;
  // gatilhos (L1/R1)
  const trig = mat.plastic(kind === 'dualsense' ? 0xeeeeF2 : kind === 'ds4' ? 0x111114 : 0x9a9ba1, 0.5);
  for (const sx of [-1, 1]) {
    mesh(rbox(0.28, 0.07, 0.1, 0.03), trig, sx * 0.55, top * 0.62, -0.42, grp);
    const l2 = mesh(rbox(0.26, 0.09, 0.12, 0.035), trig, sx * 0.55, top * 0.45, -0.5, grp);
    grp.userData['l2' + (sx < 0 ? 'e' : 'd')] = l2;
  }
  if (kind === 'ps1') {
    dpad(grp, -0.47, 0.13, top, 0x9d9ea4);
    grp.userData.botoes = faceButtons(grp, 0.47, 0.13, top, { btn: 0x8f9096 });
    capsule(grp, -0.09, 0.12, top, 0x5b5c62);
    capsule(grp, 0.09, 0.12, top, 0x5b5c62);
    stick(grp, -0.21, -0.12, top, 0x2a2a2e);
    stick(grp, 0.21, -0.12, top, 0x2a2a2e);
    const c = mesh(cyl(0.025, 0.02, 16), mat.glow(0x661111), 0, top + 0.005, 0.02, grp);
    c.userData.led = true;
  } else if (kind === 'ds4') {
    dpad(grp, -0.47, 0.12, top, 0x2a2a30);
    grp.userData.botoes = faceButtons(grp, 0.47, 0.12, top, { btn: 0x202025 });
    const tp = mesh(rbox(0.46, 0.03, 0.26, 0.04), mat.plastic(0x1c1c22, 0.8), 0, top + 0.005, -0.2, grp);
    grp.userData.touchpad = tp;
    grp.userData.share = capsule(grp, -0.3, 0.27, top, 0x3a3a42, 0.05);
    capsule(grp, 0.3, 0.27, top, 0x3a3a42, 0.05);
    stick(grp, -0.21, -0.12, top, 0x202024);
    stick(grp, 0.21, -0.12, top, 0x202024);
    const bar = mesh(rbox(0.5, 0.05, 0.03, 0.012), mat.glow(0x2f6bff), 0, top * 0.55, -0.415, grp);
    grp.userData.lightbar = bar;
    mesh(cyl(0.035, 0.02, 24), mat.plastic(0x2a2a30, 0.4), 0, top, 0.02, grp);
  } else {
    // miolo preto do DualSense
    const inner = new THREE.Shape();
    inner.moveTo(-0.62, 0.22); inner.lineTo(0.62, 0.22);
    inner.bezierCurveTo(0.7, 0.2, 0.68, -0.02, 0.6, -0.06);
    inner.bezierCurveTo(0.45, -0.12, 0.35, -0.24, 0.24, -0.28);
    inner.bezierCurveTo(0.1, -0.32, -0.1, -0.32, -0.24, -0.28);
    inner.bezierCurveTo(-0.35, -0.24, -0.45, -0.12, -0.6, -0.06);
    inner.bezierCurveTo(-0.68, -0.02, -0.7, 0.2, -0.62, 0.22);
    const ig = extrudeFlat(inner, 0.012, 0.006, 2, 32);
    mesh(ig, mat.plastic(0x101014, 0.45, { cc: 0.4 }), 0, top - 0.004, 0, grp);
    const t2 = top + 0.02;
    dpad(grp, -0.47, 0.1, t2, 0x2a2a30);
    grp.userData.botoes = faceButtons(grp, 0.47, 0.1, t2, { btn: 0x2b2c33, glyph: { tri: '#b9bcc8', bola: '#b9bcc8', xis: '#b9bcc8', quad: '#b9bcc8' } });
    const tp = mesh(rbox(0.5, 0.035, 0.3, 0.05), mat.plastic(0xf6f6f8, 0.35), 0, top + 0.012, -0.22, grp);
    grp.userData.touchpad = tp;
    for (const sx of [-1, 1]) {
      const l = mesh(rbox(0.012, 0.012, 0.24, 0.005), mat.glow(0x3d7bff), sx * 0.256, top + 0.02, -0.23, grp);
      l.userData.led = true;
    }
    stick(grp, -0.21, -0.13, t2, 0x1a1a1e);
    stick(grp, 0.21, -0.13, t2, 0x1a1a1e);
    capsule(grp, -0.31, 0.27, top, 0x1a1a1e, 0.04);
    capsule(grp, 0.31, 0.27, top, 0x1a1a1e, 0.04);
  }
  grp.userData.top = top;
  return grp;
}

// ------------------------------------------------------------------ PlayStation (1994)
export function buildPS1() {
  const g = new THREE.Group();
  const cinza = mat.plastic(0x6c6d72, 0.6);
  const cinzaB = mat.plastic(0x75767b, 0.55);
  const escuro = mat.plastic(0x5a5b60, 0.7);
  const fenda = mat.plastic(0x2a2a2e, 0.8);
  mesh(rbox(2.7, 0.44, 1.88, 0.05), cinza, 0, 0.22, 0, g);
  // blocos laterais do tampo
  mesh(rbox(0.84, 0.12, 1.66, 0.04), cinzaB, -0.93, 0.47, -0.06, g);
  mesh(rbox(0.84, 0.12, 1.66, 0.04), cinzaB, 0.93, 0.47, -0.06, g);
  mesh(rbox(0.62, 0.05, 0.5, 0.02), cinzaB, -0.98, 0.55, -0.58, g);
  mesh(rbox(0.62, 0.05, 0.5, 0.02), cinzaB, 0.98, 0.55, -0.58, g);
  mesh(rbox(1.1, 0.1, 0.36, 0.03), cinzaB, 0, 0.47, -0.75, g);
  // sulcos
  for (const sx of [-1, 1]) mesh(new THREE.BoxGeometry(0.012, 0.13, 1.7), fenda, sx * 0.505, 0.46, -0.06, g);
  // fundo da tampa (aparece quando ela abre) + disco
  mesh(cyl(0.76, 0.02, 64), mat.plastic(0x3a3b40, 0.8), 0, 0.43, -0.06, g);
  mesh(cyl(0.05, 0.05, 24), mat.metal(0x888888, 0.3), 0, 0.46, -0.06, g);
  const disco = buildDisc('cd', 0.6);
  disco.rotation.x = -Math.PI / 2;
  disco.position.set(0, 0.465, -0.06);
  g.add(disco);
  g.userData.disco = disco;
  // tampa redonda (pivô na borda de trás)
  const piv = new THREE.Group();
  piv.position.set(0, 0.45, -0.06 - 0.78);
  const tampa = new THREE.Mesh(new THREE.CylinderGeometry(0.765, 0.78, 0.07, 72), cinzaB);
  tampa.position.set(0, 0.035, 0.78);
  piv.add(tampa);
  const aro = new THREE.Mesh(new THREE.TorusGeometry(0.68, 0.006, 8, 96).rotateX(Math.PI / 2), mat.plastic(0x7a7b80, 0.6));
  aro.position.set(0, 0.071, 0.78);
  piv.add(aro);
  // sulco escuro em volta da tampa
  mesh(new THREE.TorusGeometry(0.79, 0.014, 8, 96).rotateX(Math.PI / 2), mat.plastic(0x2a2a2e, 0.8), 0, 0.445, -0.06, g);
  g.add(piv);
  g.userData.tampa = piv;
  // botões
  const btn = (r, x, z, txt, cor) => {
    const b = mesh(cyl(r, 0.06, 48), mat.plastic(0x7d7e83, 0.5), x, 0.56, z, g);
    mesh(new THREE.TorusGeometry(r + 0.012, 0.01, 8, 48).rotateX(Math.PI / 2), escuro, x, 0.535, z, g);
    if (txt) {
      const l = labelFlat(txt, { color: cor, size: 64, height: r * 0.42, weight: 700 });
      l.position.set(x, 0.592, z + r * 0.05);
      g.add(l);
    }
    return b;
  };
  btn(0.17, -0.95, 0.42, 'POWER', '#2aa39a');
  btn(0.075, -1.08, -0.02, 'RESET', '#555');
  g.userData.open = btn(0.18, 0.97, 0.45, 'OPEN', '#3b6fd6');
  const led = mesh(rbox(0.06, 0.02, 0.02, 0.008), mat.glow(0x1aff6a), -1.26, 0.36, 0.945, g);
  g.userData.led = led;
  // frente: memory card e portas de controle
  for (const [i, sx] of [[1, -1], [2, 1]]) {
    const x = sx * 0.55;
    mesh(rbox(0.62, 0.17, 0.02, 0.01), mat.plastic(0x96979c, 0.6), x, 0.3, 0.945, g);
    for (let k = 0; k < 3; k++) mesh(rbox(0.13, 0.05, 0.02, 0.008), fenda, x - 0.17 + k * 0.17, 0.27, 0.953, g);
    const l = label('MEMORY CARD', { color: '#55565c', size: 60, height: 0.04, weight: 700 });
    l.position.set(x, 0.355, 0.957);
    g.add(l);
    const n = label(String(i), { color: '#3a3b40', size: 80, height: 0.09, weight: 800 });
    n.position.set(x, 0.47, 0.946);
    g.add(n);
    mesh(rbox(0.5, 0.07, 0.02, 0.02), fenda, x, 0.12, 0.945, g);
  }
  // frisos na lateral direita
  for (let k = 0; k < 18; k++) mesh(rbox(0.03, 0.3, 0.045, 0.01), cinza, 1.36, 0.22, -0.8 + k * 0.094, g);
  g.add(contactShadow(3.6, 2.8, 0.75));
  g.userData.altura = 0.6;
  return g;
}

// ------------------------------------------------------------------ PlayStation 2 (2000)
export function buildPS2() {
  const g = new THREE.Group();
  const preto = mat.plastic(0x111114, 0.55, { cc: 0.15 });
  const pretoT = mat.plastic(0x0c0c0f, 0.32, { cc: 0.5 });
  const fendaM = mat.plastic(0x020203, 0.9);
  mesh(rbox(2.94, 0.5, 1.66, 0.02), preto, 0, 0.27, -0.05, g);
  // frisos horizontais (a "cara" do PS2)
  for (let k = 0; k < 4; k++) mesh(rbox(2.96, 0.04, 1.74, 0.012), preto, 0, 0.09 + k * 0.105, -0.02, g);
  mesh(rbox(3.0, 0.19, 1.78, 0.02), pretoT, 0, 0.62, 0, g);
  // logotipo do tampo (escrito simples)
  const nome = labelFlat('PlayStation 2', { color: '#6f86ff', size: 90, height: 0.17, weight: 700, fam: 'Orbitron' });
  nome.position.set(-0.15, 0.7155, -0.05);
  nome.rotation.z = 0.0;
  g.add(nome);
  g.userData.logo = nome;
  // bandeja de DVD
  const band = new THREE.Group();
  mesh(rbox(1.7, 0.06, 1.3, 0.01), mat.plastic(0x15151a, 0.5), 0, 0, 0, band);
  mesh(cyl(0.64, 0.01, 64), mat.plastic(0x0a0a0c, 0.7), 0, 0.03, 0, band);
  const dvd = buildDisc('dvd', 0.6);
  dvd.rotation.x = -Math.PI / 2;
  dvd.position.y = 0.045;
  band.add(dvd);
  band.position.set(-0.15, 0.495, 0.25);
  g.add(band);
  g.userData.bandeja = band;
  g.userData.dvd = dvd;
  mesh(new THREE.BoxGeometry(1.72, 0.012, 0.01), fendaM, -0.15, 0.53, 0.905, g);
  // painel da direita: liga e ejetar
  mesh(rbox(0.2, 0.3, 0.04, 0.01), pretoT, 1.38, 0.6, 0.9, g);
  const liga = mesh(cyl(0.025, 0.02, 20).rotateX(Math.PI / 2), mat.glow(0x2bff7a), 1.38, 0.66, 0.925, g);
  const eje = mesh(cyl(0.025, 0.02, 20).rotateX(Math.PI / 2), mat.glow(0x3b7bff), 1.38, 0.55, 0.925, g);
  g.userData.leds = [liga, eje];
  // USB com o quadrado azul
  mesh(rbox(0.26, 0.2, 0.02, 0.01), mat.plastic(0x2a4bd8, 0.35, { cc: 0.6 }), -1.25, 0.18, 0.92, g);
  for (const dy of [0.04, -0.04]) mesh(rbox(0.12, 0.035, 0.02, 0.004), fendaM, -1.27, 0.18 + dy, 0.93, g);
  // memory card e controles
  for (const x of [-0.75, -0.15]) {
    mesh(rbox(0.42, 0.05, 0.02, 0.008), fendaM, x, 0.36, 0.905, g);
    mesh(rbox(0.36, 0.05, 0.02, 0.012), fendaM, x, 0.25, 0.905, g);
  }
  g.add(contactShadow(3.8, 2.6, 0.8));
  g.userData.altura = 0.72;
  return g;
}

// ------------------------------------------------------------------ PlayStation 3 (2006)
export function buildPS3() {
  const g = new THREE.Group();
  const W2 = 1.5, D = 2.5;
  const s = new THREE.Shape();
  s.moveTo(-W2, 0.14);
  s.lineTo(W2, 0.14);
  s.lineTo(W2, 0.44);
  s.bezierCurveTo(W2, 0.74, 0.95, 0.9, 0, 0.9);
  s.bezierCurveTo(-0.95, 0.9, -W2, 0.74, -W2, 0.44);
  s.lineTo(-W2, 0.14);
  const geo = new THREE.ExtrudeGeometry(s, { depth: D, bevelEnabled: true, bevelThickness: 0.05, bevelSize: 0.04, bevelSegments: 4, curveSegments: 40 });
  geo.translate(0, 0, -D / 2);
  const corpo = mesh(geo, mat.gloss(0x060608, { rough: 0.12, env: 1.6 }), 0, 0, 0, g);
  g.userData.corpo = corpo;
  mesh(rbox(2.8, 0.14, 2.3, 0.03), mat.plastic(0x0e0e11, 0.7), 0, 0.07, 0, g);
  // faixa cromada na borda da frente
  const pts = [];
  for (let i = 0; i <= 60; i++) {
    const u = i / 60;
    const p = s.getPoint(0.18 + u * 0.64);
    pts.push(new THREE.Vector3(p.x * 1.012, p.y * 1.008, D / 2 + 0.05));
  }
  const tubo = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 120, 0.018, 8, false);
  mesh(tubo, mat.metal(0xe8e8ec, 0.08), 0, 0, 0, g);
  // fenda do disco e ícones
  const fenda = mesh(rbox(1.0, 0.03, 0.02, 0.012), mat.plastic(0x000000, 0.9), 0.1, 0.46, D / 2 + 0.05, g);
  g.userData.fenda = fenda;
  const luz = mesh(rbox(0.96, 0.008, 0.01, 0.004), mat.glow(0x3a7bff, { transparent: true, opacity: 0 }), 0.1, 0.446, D / 2 + 0.062, g);
  g.userData.luzFenda = luz;
  for (const [y, c] of [[0.5, 0x23d36a], [0.36, 0x3b7bff]]) {
    const l = mesh(cyl(0.022, 0.01, 20).rotateX(Math.PI / 2), mat.glow(c), 1.22, y, D / 2 + 0.06, g);
    l.userData.led = true;
  }
  const nome = labelFlat('PLAYSTATION 3', { color: '#9ea2ad', size: 80, height: 0.11, weight: 400, tracking: 18, opacity: 0.85 });
  nome.position.set(0.1, 0.958, -0.2);
  g.add(nome);
  // grades laterais
  for (let k = 0; k < 14; k++) mesh(new THREE.BoxGeometry(0.01, 0.07, 0.04), mat.plastic(0x000000, 0.9), -1.405, 0.07, -0.9 + k * 0.14, g);
  g.add(contactShadow(3.8, 3.4, 0.8));
  g.userData.altura = 0.95;
  return g;
}

// ------------------------------------------------------------------ PlayStation 4 (2013), em pé
function shear(geo, k) {
  const m = new THREE.Matrix4().set(1, 0, k, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1);
  geo.applyMatrix4(m);
  return geo;
}
export function buildPS4() {
  const g = new THREE.Group();
  const T = 0.53, L = 3.05;
  const baixo = mesh(shear(rbox(L, 1.66, T, 0.03), 0.3), mat.plastic(0x15151a, 0.62, { cc: 0.1 }), 0, 0.1 + 0.83, 0, g);
  const cima = mesh(shear(rbox(L, 0.96, T, 0.03), 0.3), mat.gloss(0x08080b, { rough: 0.1, env: 1.5 }), 0, 1.81 + 0.48, 0, g);
  g.userData.partes = [baixo, cima];
  // faixa de luz entre as duas partes
  const luz = mesh(shear(new THREE.BoxGeometry(L - 0.06, 0.035, T * 0.92), 0.3), mat.glow(0x2f6bff), 0, 1.785, 0, g);
  g.userData.luz = luz;
  const fundo = mesh(shear(new THREE.BoxGeometry(L - 0.08, 0.05, T * 0.8), 0.3), mat.plastic(0x050507, 0.9), 0, 1.785, 0, g);
  fundo.renderOrder = -1;
  // borda da frente (esquerda): fenda do disco e botões
  const xf = -L / 2 - 0.004;
  mesh(new THREE.BoxGeometry(0.01, 1.3, 0.035), mat.plastic(0x000000, 0.9), xf, 0.95, 0, g);
  const nome = label('PS4', { color: '#8d919c', size: 80, height: 0.12, weight: 700, opacity: 0.6 });
  nome.rotation.set(0, -Math.PI / 2, Math.PI / 2);
  nome.position.set(xf - 0.002, 0.35, -0.08);
  g.add(nome);
  // suporte
  mesh(rbox(L + 0.25, 0.1, 0.9, 0.04), mat.plastic(0x0d0d10, 0.5, { cc: 0.3 }), 0.05, 0.05, 0, g);
  g.add(contactShadow(4.2, 1.8, 0.85));
  g.userData.altura = 2.8;
  return g;
}

// ------------------------------------------------------------------ PlayStation 5 (2020), em pé
const smoothstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/** Placa curva com espessura a partir de uma superfície fn(s, v) -> [x,y,z]. */
function curvedPanel(fn, nu, nv, off) {
  const pos = [];
  const quad = (a, b, c, d) => pos.push(...a, ...b, ...c, ...a, ...c, ...d);
  const O = (s, v) => fn(s, v);
  const I = (s, v) => { const p = fn(s, v); return [p[0] + off[0], p[1] + off[1], p[2] + off[2]]; };
  for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) {
    const s0 = i / nu, s1 = (i + 1) / nu, v0 = j / nv, v1 = (j + 1) / nv;
    quad(O(s0, v0), O(s1, v0), O(s1, v1), O(s0, v1));
    quad(I(s0, v0), I(s0, v1), I(s1, v1), I(s1, v0));
  }
  for (let i = 0; i < nu; i++) {
    const s0 = i / nu, s1 = (i + 1) / nu;
    quad(O(s0, 0), I(s0, 0), I(s1, 0), O(s1, 0));
    quad(O(s0, 1), O(s1, 1), I(s1, 1), I(s0, 1));
  }
  for (let j = 0; j < nv; j++) {
    const v0 = j / nv, v1 = (j + 1) / nv;
    quad(O(0, v0), O(0, v1), I(0, v1), I(0, v0));
    quad(O(1, v0), I(1, v0), I(1, v1), O(1, v1));
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.computeVertexNormals();
  return geo;
}
export function buildPS5() {
  const g = new THREE.Group();
  const core = mesh(rbox(0.6, 3.55, 2.3, 0.08), mat.gloss(0x0a0a0d, { rough: 0.2 }), 0, 0.22 + 1.775, 0, g);
  g.userData.core = core;
  // luz azul nas bordas do miolo
  const luzes = [];
  for (const sx of [-1, 1]) {
    const l = mesh(rbox(0.025, 3.2, 0.025, 0.01), mat.glow(0x3d7bff), sx * 0.27, 2.05, 1.16, g);
    luzes.push(l);
  }
  g.userData.luzes = luzes;
  // "asas" brancas
  const Y0 = 0.22, Y1 = 3.95;
  const frente = (y) => 1.22 + 0.16 * Math.pow(smoothstep(Y0, Y1, y), 2) - 0.07 * Math.sin(Math.PI * smoothstep(Y0, Y1, y));
  const tras = -1.24;
  const topo = (s) => Y1 - 0.18 * Math.pow(1 - s, 1.4) + 0.04 * s;
  const branco = mat.plastic(0xf3f3f5, 0.3, { cc: 0.35, ccr: 0.25, side: THREE.DoubleSide });
  const asas = [];
  for (const side of [-1, 1]) {
    const fn = (s, v) => {
      const y = Y0 + v * (topo(s) - Y0);
      const z = tras + s * (frente(y) - tras);
      const u = (y - Y0) / (Y1 - Y0);
      const torce = 0.25 + 0.75 * Math.pow(s, 1.3);
      const flare = 0.37 + (0.62 * Math.pow(smoothstep(0.45, 1.0, u), 1.6) + 0.1 * (1 - smoothstep(0, 0.2, u))) * torce;
      const bojo = 0.06 * (1 - Math.pow((z - 0) / 1.3, 2));
      return [side * (flare + Math.max(0, bojo)), y, z];
    };
    const geo = curvedPanel(fn, 28, 40, [-side * 0.09, 0, 0]);
    const a = mesh(geo, branco, 0, 0, 0, g);
    asas.push(a);
  }
  g.userData.asas = asas;
  g.userData.branco = branco;
  // fenda do disco e frente do miolo
  mesh(rbox(0.03, 1.05, 0.04, 0.012), mat.plastic(0x000000, 0.9), 0.5, 0.95, frente(0.95) + 0.03, g);
  for (const y of [0.55, 0.7]) mesh(rbox(0.14, 0.05, 0.02, 0.008), mat.plastic(0x000000, 0.9), 0, y, 1.155, g);
  // base
  mesh(cyl(0.75, 0.07, 64), mat.plastic(0x0b0b0e, 0.5, { cc: 0.4 }), 0, 0.035, 0, g);
  mesh(cyl(0.12, 0.2, 24), mat.plastic(0x0b0b0e, 0.5), 0, 0.12, 0, g);
  g.add(contactShadow(2.6, 3.4, 0.85));
  g.userData.altura = 4.0;
  return g;
}

// ------------------------------------------------------------------ portáteis
function stadium(w, h, r) {
  return roundedRectShape(w, h, r);
}
function screenTex(kind) {
  return canvasTex(512, 288, (x, w, h) => {
    const g = x.createLinearGradient(0, 0, w, h);
    if (kind === 'psp') { g.addColorStop(0, '#0b2a7a'); g.addColorStop(1, '#3fa0ff'); }
    else { g.addColorStop(0, '#2a0b5a'); g.addColorStop(1, '#13b3ff'); }
    x.fillStyle = g; x.fillRect(0, 0, w, h);
    x.globalAlpha = 0.5;
    for (let k = 0; k < 4; k++) {
      x.strokeStyle = 'rgba(255,255,255,0.6)';
      x.lineWidth = 2 + k;
      x.beginPath();
      for (let i = 0; i <= 60; i++) {
        const px = (i / 60) * w, py = h * 0.62 + Math.sin(i * 0.17 + k * 0.9) * (14 + k * 6);
        x[i ? 'lineTo' : 'moveTo'](px, py);
      }
      x.stroke();
    }
    x.globalAlpha = 1;
    if (kind === 'psp') {
      x.fillStyle = 'rgba(255,255,255,0.85)';
      for (let i = 0; i < 6; i++) x.fillRect(40 + i * 75, 70, 48, 48);
    } else {
      for (let i = 0; i < 10; i++) {
        x.beginPath(); x.arc(60 + (i % 5) * 98, 80 + Math.floor(i / 5) * 90, 30, 0, Math.PI * 2);
        x.fillStyle = ['#ff6ad5', '#2ee6a8', '#ffd400', '#5b8cff', '#ff3d5a'][i % 5]; x.fill();
      }
    }
  });
}
/** Portátil (kind: 'psp' ou 'vita'), em pé, tela virada para +z. */
export function buildPortatil(kind = 'psp') {
  const g = new THREE.Group();
  const isP = kind === 'psp';
  const w = isP ? 1.7 : 1.82, h = isP ? 0.74 : 0.84, r = isP ? 0.3 : 0.4;
  const depth = isP ? 0.14 : 0.1;
  const base = new THREE.Group();
  mesh(extrudeFlat(stadium(w, h, r), depth, 0.04, 4, 40), mat.gloss(0x0b0b0e, { rough: 0.15 }), 0, 0, 0, base);
  const top = depth + 0.08;
  const sw = isP ? 0.96 : 1.08, sh = sw * 9 / 16;
  const tela = new THREE.Mesh(new THREE.PlaneGeometry(sw, sh), new THREE.MeshBasicMaterial({ map: screenTex(kind), toneMapped: false }));
  tela.rotation.x = -Math.PI / 2;
  tela.position.y = top + 0.008;
  base.add(tela);
  g.userData.tela = tela;
  mesh(rbox(sw + 0.06, 0.006, sh + 0.06, 0.01), mat.gloss(0x020203), 0, top - 0.001, 0, base);
  dpad(base, -(w / 2 - 0.22), 0.03, top - 0.01, 0x2a2a30, 0.055);
  faceButtons(base, w / 2 - 0.22, 0.03, top - 0.01, { sp: 0.085, r: 0.036, btn: 0x1f1f24 });
  if (isP) {
    const [x, z] = P(-(w / 2 - 0.2), -0.22);
    mesh(cyl(0.045, 0.03, 24), mat.plastic(0x3a3a40, 0.7), x, top, z, base);
  } else {
    for (const sx of [-1, 1]) {
      const [x, z] = P(sx * (w / 2 - 0.2), -0.24);
      mesh(cyl(0.06, 0.05, 24), mat.plastic(0x1a1a1e, 0.7), x, top, z, base);
    }
  }
  base.rotation.x = Math.PI / 2;
  g.add(base);
  return g;
}

// ------------------------------------------------------------------ origem: chip e protótipo
export function buildChip() {
  const g = new THREE.Group();
  const placa = canvasTex(512, 512, (x) => {
    x.fillStyle = '#0d5a3a'; x.fillRect(0, 0, 512, 512);
    const r = rng(5);
    x.strokeStyle = '#d6a64a'; x.lineWidth = 4; x.globalAlpha = 0.75;
    for (let i = 0; i < 46; i++) {
      let px = r() * 512, py = r() * 512;
      x.beginPath(); x.moveTo(px, py);
      for (let k = 0; k < 4; k++) { if (r() < 0.5) px += (r() - 0.5) * 260; else py += (r() - 0.5) * 260; x.lineTo(px, py); }
      x.stroke();
      x.beginPath(); x.arc(px, py, 7, 0, Math.PI * 2); x.fillStyle = '#e8c46a'; x.fill();
    }
  });
  const pcb = mesh(new THREE.BoxGeometry(2.4, 0.06, 2.4), new THREE.MeshStandardMaterial({ map: placa, roughness: 0.55 }), 0, 0.03, 0, g);
  g.userData.pcb = pcb;
  const chip = new THREE.Group();
  mesh(rbox(1.0, 0.14, 1.0, 0.02), mat.plastic(0x141416, 0.45, { cc: 0.3 }), 0, 0.07, 0, chip);
  const pino = mat.metal(0xd9d9de, 0.25);
  for (let k = 0; k < 12; k++) {
    const o = -0.44 + k * 0.08;
    for (const [x, z, rx] of [[o, 0.55, 0], [o, -0.55, 0], [0.55, o, 1], [-0.55, o, 1]]) {
      const p = mesh(new THREE.BoxGeometry(rx ? 0.14 : 0.03, 0.02, rx ? 0.03 : 0.14), pino, x, 0.03, z, chip);
      p.userData.pino = true;
    }
  }
  const t = labelFlat('SPC700', { color: '#cfd2da', size: 80, height: 0.13, weight: 800, fam: 'Orbitron' });
  t.position.set(0, 0.142, -0.05);
  chip.add(t);
  const t2 = labelFlat('SOUND · 1990', { color: '#8a8e98', size: 60, height: 0.06, weight: 700 });
  t2.position.set(0, 0.142, 0.13);
  chip.add(t2);
  chip.position.y = 0.06;
  g.add(chip);
  g.userData.chip = chip;
  return g;
}
export function buildPrototipo() {
  const g = new THREE.Group();
  const cinza = mat.plastic(0x7a7a80, 0.55);
  const cinzaE = mat.plastic(0x5e5e64, 0.55);
  const parts = [];
  parts.push(mesh(rbox(2.5, 0.5, 1.8, 0.06), cinza, 0, 0.25, 0, g));
  parts.push(mesh(rbox(2.3, 0.1, 1.5, 0.05), cinza, 0, 0.53, -0.08, g));
  parts.push(mesh(rbox(1.2, 0.07, 0.24, 0.02), mat.plastic(0x2a2a2e, 0.8), -0.25, 0.585, -0.25, g));
  parts.push(mesh(rbox(0.7, 0.42, 0.05, 0.03), cinzaE, -0.85, 0.27, 0.9, g));
  const band = mesh(rbox(1.3, 0.07, 1.2, 0.01), mat.plastic(0x2a2a2e, 0.6), 0.45, 0.33, 0.35, g);
  parts.push(band);
  g.userData.bandeja = band;
  parts.push(mesh(new THREE.BoxGeometry(1.32, 0.012, 0.01), mat.plastic(0x000000, 0.9), 0.45, 0.37, 0.905, g));
  for (const [x, c] of [[0.85, 0x7f7a9e], [1.05, 0x9a95b8]]) parts.push(mesh(cyl(0.08, 0.05, 32), mat.plastic(c, 0.45), x, 0.6, 0.35, g));
  parts.push(mesh(rbox(0.05, 0.02, 0.02, 0.008), mat.glow(0xff3030), -1.0, 0.43, 0.905, g));
  const cd = buildDisc('cd', 0.5);
  cd.rotation.x = -Math.PI / 2;
  cd.position.set(0.45, 0.375, 0.35);
  g.add(cd);
  g.userData.cd = cd;
  g.userData.parts = parts;
  g.add(contactShadow(3.4, 2.7, 0.7));
  return g;
}

// ------------------------------------------------------------------ caixas de jogo (só o nome, sem arte dos jogos)
const PLAT = {
  ps1: { w: 1.42, h: 1.25, d: 0.1, faixa: '#000000', txt: 'PlayStation', corTxt: '#ffffff', lateral: 'esq' },
  ps2: { w: 1.35, h: 1.9, d: 0.14, faixa: '#08080a', txt: 'PlayStation 2', corTxt: '#9fb2ff' },
  ps3: { w: 1.35, h: 1.68, d: 0.13, faixa: '#cfd3dc', txt: 'PS3', corTxt: '#111111' },
  ps4: { w: 1.35, h: 1.68, d: 0.13, faixa: '#1b4fd8', txt: 'PS4', corTxt: '#ffffff' },
};
const PALETAS = [
  ['#ff3d5a', '#2a0610'], ['#ffb02e', '#3a1600'], ['#2ee6a8', '#04241a'], ['#5b8cff', '#060f33'],
  ['#ff6ad5', '#2a0626'], ['#c7d0e0', '#1a1d24'], ['#ff7a2e', '#250c02'], ['#9b6bff', '#12062e'],
];
export function buildCase(titulo, plat = 'ps1', idx = 0) {
  const p = PLAT[plat];
  const pal = PALETAS[idx % PALETAS.length];
  const r = rng(idx * 17 + titulo.length * 3);
  const tw = 512, th = Math.round(512 * p.h / p.w);
  const capa = canvasTex(tw, th, (x) => {
    const g = x.createLinearGradient(0, 0, tw * 0.3, th);
    g.addColorStop(0, pal[0]); g.addColorStop(1, pal[1]);
    x.fillStyle = g; x.fillRect(0, 0, tw, th);
    // composição abstrata
    x.globalCompositeOperation = 'overlay';
    for (let k = 0; k < 7; k++) {
      x.globalAlpha = 0.25 + r() * 0.35;
      x.fillStyle = r() < 0.5 ? '#ffffff' : '#000000';
      x.beginPath();
      if (r() < 0.5) x.arc(r() * tw, r() * th, 40 + r() * 220, 0, Math.PI * 2);
      else { x.save(); x.translate(r() * tw, r() * th); x.rotate(r() * 3); x.rect(-150, -18, 300 + r() * 300, 30 + r() * 60); x.restore(); }
      x.fill();
    }
    x.globalCompositeOperation = 'source-over';
    x.globalAlpha = 1;
    // faixa da plataforma
    const fh = plat === 'ps1' ? 0 : th * 0.09;
    if (fh) {
      x.fillStyle = p.faixa; x.fillRect(0, 0, tw, fh);
      x.fillStyle = p.corTxt; x.font = `700 ${Math.round(fh * 0.5)}px "Montserrat"`; x.textBaseline = 'middle';
      x.fillText(p.txt, 24, fh / 2);
    } else {
      x.fillStyle = '#000'; x.fillRect(0, 0, tw * 0.1, th);
      x.save(); x.translate(tw * 0.05, th - 20); x.rotate(-Math.PI / 2);
      x.fillStyle = '#fff'; x.font = '700 30px "Montserrat"'; x.textBaseline = 'middle'; x.fillText(p.txt, 0, 0);
      x.restore();
    }
    // título
    const words = titulo.toUpperCase().split(' ');
    const lines = [];
    let cur = '';
    x.font = '900 64px "Montserrat"';
    for (const w of words) {
      const test = cur ? cur + ' ' + w : w;
      if (x.measureText(test).width > tw * 0.78 && cur) { lines.push(cur); cur = w; } else cur = test;
    }
    lines.push(cur);
    const fs = Math.min(84, Math.floor(64 * (tw * 0.8) / Math.max(...lines.map((l) => x.measureText(l).width))));
    x.font = `900 ${fs}px "Montserrat"`;
    x.textAlign = 'center';
    x.textBaseline = 'middle';
    const y0 = th * 0.62 - (lines.length - 1) * fs * 0.55;
    lines.forEach((l, i) => {
      x.lineWidth = fs * 0.16; x.strokeStyle = 'rgba(0,0,0,0.6)';
      x.strokeText(l, tw / 2 + (plat === 'ps1' ? tw * 0.05 : 0), y0 + i * fs * 1.08);
      x.fillStyle = '#fff';
      x.fillText(l, tw / 2 + (plat === 'ps1' ? tw * 0.05 : 0), y0 + i * fs * 1.08);
    });
  });
  const lado = mat.plastic(plat === 'ps4' ? 0x1b4fd8 : plat === 'ps3' ? 0x2a3a5a : 0x0b0b0e, 0.4, { cc: 0.6 });
  const frente = new THREE.MeshPhysicalMaterial({ map: capa, roughness: 0.3, clearcoat: plat === 'ps1' ? 1 : 0.4, clearcoatRoughness: 0.05 });
  const geo = rbox(p.w, p.h, p.d, 0.02, 2);
  // RoundedBox não tem grupos por face: usa uma caixa fina com a capa por cima
  const grp = new THREE.Group();
  mesh(geo, lado, 0, 0, 0, grp);
  const cap = new THREE.Mesh(new THREE.PlaneGeometry(p.w * 0.97, p.h * 0.97), frente);
  cap.position.z = p.d / 2 + 0.002;
  grp.add(cap);
  grp.userData.size = [p.w, p.h];
  return grp;
}

// ------------------------------------------------------------------ pedestal
export function buildPedestal(r = 2.0, cor = 0x3d7bff) {
  const g = new THREE.Group();
  mesh(new THREE.CylinderGeometry(r, r * 1.04, 0.22, 96), new THREE.MeshPhysicalMaterial({ color: 0x08090c, roughness: 0.6, clearcoat: 0.35, clearcoatRoughness: 0.5, envMapIntensity: 0.4 }), 0, -0.11, 0, g);
  const aro = mesh(new THREE.TorusGeometry(r * 1.005, 0.012, 8, 160).rotateX(Math.PI / 2), mat.glow(cor), 0, -0.012, 0, g);
  g.userData.aro = aro;
  return g;
}
