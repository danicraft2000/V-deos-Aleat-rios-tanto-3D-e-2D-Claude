// Modelos 3D (Three.js): moedas, medalha, calendário, potes de vidro, os 5 consoles Fat, carrossel,
// TV de tubo, celular, onda sonora, forma abstrata, claquete, cartões das regras e mesas.
// Consoles sem logotipos: só o formato. Unidade: 1 = 10 cm (escala real), com a base em y = 0.
import { THREE } from './three3d.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { canvas, rng } from './util.js';

const std = (o) => new THREE.MeshStandardMaterial(o);
const phys = (o) => new THREE.MeshPhysicalMaterial(o);
const basic = (o) => new THREE.MeshBasicMaterial({ toneMapped: false, ...o });
const F = (size, weight = 900) => `${weight} ${size}px "Montserrat"`;

export function canvasTex(w, h, draw, o = {}) {
  const c = canvas(w, h);
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  if (o.color !== false) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}
const rbox = (w, h, d, r = 0.04, seg = 4) => new RoundedBoxGeometry(w, h, d, seg, r);
function mesh(geo, mat, pos = [0, 0, 0], rot = [0, 0, 0]) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(...pos);
  m.rotation.set(...rot);
  return m;
}

// ------------------------------------------------------------------ materiais compartilhados
let _M = null;
export function MAT() {
  if (_M) return _M;
  _M = {
    gold: std({ color: '#e9b64c', metalness: 1, roughness: 0.27 }),
    brass: std({ color: '#c99a3d', metalness: 1, roughness: 0.35 }),
    silver: std({ color: '#cfd3da', metalness: 1, roughness: 0.18 }),
    chrome: std({ color: '#e6e9ee', metalness: 1, roughness: 0.08 }),
    piano: phys({ color: '#050506', roughness: 0.1, clearcoat: 1, clearcoatRoughness: 0.03, envMapIntensity: 1.5 }),
    matteBlack: std({ color: '#121317', roughness: 0.62, envMapIntensity: 0.8 }),
    darkPort: std({ color: '#060607', roughness: 0.8 }),
    ps1Gray: phys({ color: '#8e8b84', roughness: 0.55, clearcoat: 0.15, clearcoatRoughness: 0.5, envMapIntensity: 0.7 }),
    ps1GrayLight: phys({ color: '#9a978f', roughness: 0.48, clearcoat: 0.2, clearcoatRoughness: 0.4, envMapIntensity: 0.7 }),
    ps1GrayDark: std({ color: '#5e5b56', roughness: 0.6 }),
    ps2Black: phys({ color: '#15161a', roughness: 0.4, clearcoat: 0.25, clearcoatRoughness: 0.35 }),
    ps5White: phys({ color: '#b4b7bd', roughness: 0.42, clearcoat: 0.35, clearcoatRoughness: 0.3, envMapIntensity: 0.6 }),
    ledBlue: basic({ color: '#5fb4ff' }),
    ledWhite: basic({ color: '#d8ecff' }),
    ledGreen: basic({ color: '#4dff9a' }),
    ledRed: basic({ color: '#ff3b3b' }),
  };
  return _M;
}

// ------------------------------------------------------------------ moedas
export function coinGeometry(r = 0.5, h = 0.075, seg = 64) {
  return new THREE.CylinderGeometry(r, r, h, seg, 1);
}
let _coinMats = null;
export function coinMaterials() {
  if (_coinMats) return _coinMats;
  const face = canvasTex(512, 512, (x) => {
    x.fillStyle = '#6a6a6a';
    x.fillRect(0, 0, 512, 512);
    x.lineWidth = 30;
    x.strokeStyle = '#d8d8d8';
    x.beginPath(); x.arc(256, 256, 236, 0, 6.283); x.stroke();
    x.fillStyle = '#b4b4b4';
    for (let i = 0; i < 64; i++) {
      const a = (i / 64) * 6.283;
      x.beginPath(); x.arc(256 + Math.cos(a) * 198, 256 + Math.sin(a) * 198, 5, 0, 6.283); x.fill();
    }
    x.fillStyle = '#e6e6e6';
    x.font = F(190);
    x.textAlign = 'center';
    x.textBaseline = 'middle';
    x.fillText('R$', 256, 266);
  }, { color: false });
  const edge = canvasTex(1024, 16, (x) => {
    x.fillStyle = '#707070';
    x.fillRect(0, 0, 1024, 16);
    x.fillStyle = '#dddddd';
    for (let i = 0; i < 1024; i += 8) x.fillRect(i, 0, 4, 16);
  }, { color: false });
  const side = std({ color: '#e7b44a', metalness: 1, roughness: 0.3, bumpMap: edge, bumpScale: 1.2 });
  const cap = std({ color: '#ecbb52', metalness: 1, roughness: 0.24, bumpMap: face, bumpScale: 2.2 });
  _coinMats = [side, cap, cap];
  return _coinMats;
}
export function buildCoin(r = 0.5, h = 0.075) {
  return new THREE.Mesh(coinGeometry(r, h), coinMaterials());
}

// ------------------------------------------------------------------ medalha "1º"
export function buildMedal() {
  const g = new THREE.Group();
  const face = canvasTex(1024, 1024, (x) => {
    x.fillStyle = '#5a5a5a';
    x.fillRect(0, 0, 1024, 1024);
    x.lineWidth = 44;
    x.strokeStyle = '#dcdcdc';
    x.beginPath(); x.arc(512, 512, 470, 0, 6.283); x.stroke();
    x.lineWidth = 10;
    x.beginPath(); x.arc(512, 512, 405, 0, 6.283); x.stroke();
    // louros estilizados
    x.fillStyle = '#c8c8c8';
    for (const side of [-1, 1]) {
      for (let i = 0; i < 9; i++) {
        const a = Math.PI / 2 + side * (0.35 + i * 0.2);
        const cx = 512 + Math.cos(a) * 330, cy = 512 + Math.sin(a) * 330;
        x.save(); x.translate(cx, cy); x.rotate(a + side * 0.9);
        x.beginPath(); x.ellipse(0, 0, 46, 18, 0, 0, 6.283); x.fill();
        x.restore();
      }
    }
    x.fillStyle = '#efefef';
    x.textAlign = 'center';
    x.textBaseline = 'middle';
    x.font = F(400);
    x.fillText('1º', 512, 500);
    x.font = F(70, 800);
    x.fillText('LUGAR', 512, 760);
  }, { color: false });
  const capM = std({ color: '#efbe55', metalness: 1, roughness: 0.22, bumpMap: face, bumpScale: 3 });
  const sideM = std({ color: '#d9a640', metalness: 1, roughness: 0.3 });
  const disc = mesh(new THREE.CylinderGeometry(0.95, 0.95, 0.12, 96), [sideM, capM, capM], [0, 0, 0], [Math.PI / 2, 0, 0]);
  g.add(disc);
  // argola e fita
  const ring = mesh(new THREE.TorusGeometry(0.13, 0.035, 12, 32), sideM, [0, 1.02, 0]);
  g.add(ring);
  const ribbonTex = canvasTex(128, 512, (x) => {
    x.fillStyle = '#163a78'; x.fillRect(0, 0, 128, 512);
    x.fillStyle = '#e7b84f'; x.fillRect(52, 0, 24, 512);
    x.fillStyle = '#0c2552'; x.fillRect(0, 0, 10, 512); x.fillRect(118, 0, 10, 512);
  });
  const ribM = std({ map: ribbonTex, roughness: 0.55, side: THREE.DoubleSide });
  for (const s of [-1, 1]) {
    const r = mesh(new THREE.BoxGeometry(0.42, 1.9, 0.02), ribM, [s * 0.33, 1.85, -0.08], [0, 0, s * 0.33]);
    g.add(r);
  }
  return { group: g, disc };
}

// ------------------------------------------------------------------ calendário de mesa
const MESES = { 'DEZ 2026': { nome: 'DEZEMBRO', ano: '2026', dias: 31, inicio: 2, cor: '#d64545' },
  'JAN 2027': { nome: 'JANEIRO', ano: '2027', dias: 31, inicio: 5, cor: '#1f9d6b' } };
function calendarPage(key) {
  const m = MESES[key];
  return canvasTex(1000, 1140, (x, w, h) => {
    x.fillStyle = '#f6f3ec'; x.fillRect(0, 0, w, h);
    x.fillStyle = m.cor; x.fillRect(0, 0, w, 300);
    x.fillStyle = '#ffffff';
    x.textAlign = 'center'; x.textBaseline = 'middle';
    x.font = F(120); x.fillText(m.nome, w / 2, 125);
    x.font = F(64, 800); x.fillText(m.ano, w / 2, 230);
    const dias = ['D', 'S', 'T', 'Q', 'Q', 'S', 'S'];
    x.fillStyle = '#8b8678'; x.font = F(40, 800);
    dias.forEach((d, i) => x.fillText(d, 110 + i * 130, 360));
    x.font = F(52, 700);
    for (let d = 1; d <= m.dias; d++) {
      const k = d - 1 + m.inicio, col = k % 7, row = Math.floor(k / 7);
      x.fillStyle = col === 0 ? '#c74b4b' : '#2b2b2f';
      x.fillText(String(d), 110 + col * 130, 450 + row * 125);
    }
    // furos dos aros
    x.fillStyle = 'rgba(0,0,0,0.25)';
    for (let i = 0; i < 6; i++) { x.beginPath(); x.arc(150 + i * 140, 26, 12, 0, 6.283); x.fill(); }
  });
}
export function buildCalendar() {
  const g = new THREE.Group();
  const board = std({ color: '#1b1d24', roughness: 0.5 });
  const tilt = -0.2;
  const front = new THREE.Group();
  front.rotation.x = tilt;
  g.add(front);
  front.add(mesh(new THREE.BoxGeometry(2.7, 3.15, 0.05), board, [0, 1.575, -0.04]));
  // suporte de trás
  g.add(mesh(new THREE.BoxGeometry(2.7, 3.0, 0.05), board, [0, 1.48, -1.05], [0.18, 0, 0]));
  // aros
  const ringM = std({ color: '#d9dde4', metalness: 1, roughness: 0.2 });
  for (let i = 0; i < 6; i++) {
    const r = mesh(new THREE.TorusGeometry(0.075, 0.016, 10, 24), ringM, [-0.98 + i * 0.392, 3.12, 0.0], [0, Math.PI / 2, 0]);
    front.add(r);
  }
  const paperBack = std({ color: '#e9e5dc', roughness: 0.9, side: THREE.DoubleSide });
  const pages = {};
  ['JAN 2027', 'DEZ 2026'].forEach((k, i) => {
    const pivot = new THREE.Group();
    pivot.position.set(0, 3.08, 0.01 + i * 0.012);
    const pg = mesh(new THREE.PlaneGeometry(2.6, 2.98), std({ map: calendarPage(k), roughness: 0.85 }), [0, -1.5, 0]);
    const back = mesh(new THREE.PlaneGeometry(2.6, 2.98), paperBack, [0, -1.5, -0.004], [0, Math.PI, 0]);
    pivot.add(pg, back);
    front.add(pivot);
    pages[k] = pivot;
  });
  // carimbo dourado em cima do mês novo
  const stampTex = canvasTex(512, 512, (x) => {
    x.strokeStyle = '#d99a1e'; x.fillStyle = '#d99a1e';
    x.lineWidth = 26; x.beginPath(); x.arc(256, 256, 220, 0, 6.283); x.stroke();
    x.lineWidth = 8; x.beginPath(); x.arc(256, 256, 180, 0, 6.283); x.stroke();
    x.textAlign = 'center'; x.textBaseline = 'middle';
    x.font = F(82); x.fillText('PRÊMIO', 256, 200);
    x.font = F(122); x.fillText('R$', 256, 312);
  });
  const stamp = mesh(new THREE.PlaneGeometry(1.5, 1.5), basic({ map: stampTex, transparent: true, depthWrite: false }), [0.55, 1.05, 0.06]);
  stamp.rotation.z = -0.2;
  front.add(stamp);
  return { group: g, pages, stamp, front };
}

// ------------------------------------------------------------------ pote de vidro (caixinha)
export function buildJar(color = '#4DA3FF', o = {}) {
  const g = new THREE.Group();
  const pts = [[0, 0], [0.42, 0], [0.5, 0.03], [0.555, 0.12], [0.565, 1.22], [0.535, 1.33], [0.47, 1.4], [0.465, 1.47]]
    .map(([x, y]) => new THREE.Vector2(x, y));
  const geo = new THREE.LatheGeometry(pts, 72);
  // corpo levemente colorido + reflexos aditivos (vidro barato e bonito)
  const tint = std({ color: '#a9cdf0', roughness: 0.1, transparent: true, opacity: 0.08, depthWrite: false, side: THREE.DoubleSide });
  const refl = phys({ color: '#000000', roughness: 0.05, clearcoat: 1, clearcoatRoughness: 0.02, envMapIntensity: 3.2,
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
  const reflBack = refl.clone();
  reflBack.side = THREE.BackSide;
  reflBack.envMapIntensity = 1.0;
  const mBack = new THREE.Mesh(geo, reflBack); mBack.renderOrder = 2;
  const mTint = new THREE.Mesh(geo, tint); mTint.renderOrder = 3;
  const mFront = new THREE.Mesh(geo, refl); mFront.renderOrder = 4;
  g.add(mBack, mTint, mFront);
  // tampa de metal na cor da caixinha, com fenda para moedas
  const lidM = std({ color, metalness: 0.85, roughness: 0.28 });
  const lid = mesh(new THREE.CylinderGeometry(0.5, 0.5, 0.16, 64), lidM, [0, 1.54, 0]);
  g.add(lid);
  g.add(mesh(new THREE.TorusGeometry(0.5, 0.025, 8, 64), lidM, [0, 1.47, 0], [Math.PI / 2, 0, 0]));
  lid.add(mesh(new THREE.BoxGeometry(0.42, 0.02, 0.07), MAT().darkPort, [0, 0.085, 0]));
  // faixa (rótulo) colorida no vidro
  const band = mesh(new THREE.CylinderGeometry(0.572, 0.572, 0.22, 72, 1, true, -0.9, 1.8),
    std({ color, roughness: 0.4, metalness: 0.1, side: THREE.DoubleSide }), [0, 0.42, 0]);
  band.renderOrder = 5;
  if (o.band !== false) g.add(band);
  return { group: g, lid, band, lidM };
}

// cadeado (para a reserva "não se toca")
export function buildLock() {
  const g = new THREE.Group();
  const bodyM = std({ color: '#e6b84c', metalness: 1, roughness: 0.25 });
  g.add(mesh(rbox(0.5, 0.4, 0.18, 0.05), bodyM, [0, 0, 0]));
  const shackle = mesh(new THREE.TorusGeometry(0.16, 0.04, 12, 32, Math.PI), std({ color: '#dfe3ea', metalness: 1, roughness: 0.15 }), [0, 0.2, 0]);
  g.add(shackle);
  g.add(mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.2, 16), MAT().darkPort, [0, -0.02, 0.06], [Math.PI / 2, 0, 0]));
  return g;
}

// ------------------------------------------------------------------ consoles (sem logos)
function profileSlab(points, x0, x1, mat, bevel = 0.012) {
  // perfil no plano (z, y), extrudado ao longo do X (de x0 a x1)
  const s = new THREE.Shape();
  s.moveTo(points[0][0], points[0][1]);
  for (let i = 1; i < points.length; i++) s.lineTo(points[i][0], points[i][1]);
  s.closePath();
  const geo = new THREE.ExtrudeGeometry(s, { depth: x1 - x0, bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 2 });
  geo.rotateY(-Math.PI / 2); // u -> z do mundo, extrusão -> -x
  geo.translate(x1, 0, 0);
  return new THREE.Mesh(geo, mat);
}

export function buildPS1() {
  const M = MAT(), g = new THREE.Group();
  g.add(mesh(rbox(2.7, 0.56, 1.88, 0.07), M.ps1Gray, [0, 0.28, 0]));
  g.add(mesh(new THREE.BoxGeometry(2.62, 0.02, 1.8), M.ps1GrayDark, [0, 0.13, 0])); // emenda
  // tampa redonda do CD
  g.add(mesh(new THREE.CylinderGeometry(0.66, 0.66, 0.035, 72), M.ps1GrayLight, [0.42, 0.575, -0.1]));
  g.add(mesh(new THREE.TorusGeometry(0.665, 0.014, 8, 72), M.ps1GrayDark, [0.42, 0.565, -0.1], [Math.PI / 2, 0, 0]));
  g.add(mesh(new THREE.TorusGeometry(0.2, 0.008, 8, 48), M.ps1GrayDark, [0.42, 0.594, -0.1], [Math.PI / 2, 0, 0]));
  // área lisa à esquerda (onde fica a marca no original: aqui, sem logo)
  g.add(mesh(rbox(0.95, 0.03, 1.25, 0.012), M.ps1GrayLight, [-0.78, 0.565, -0.18]));
  // botões: abrir (grande), ligar e reiniciar
  const btn = (r, x, z) => {
    g.add(mesh(new THREE.CylinderGeometry(r, r, 0.05, 40), M.ps1GrayLight, [x, 0.575, z]));
    g.add(mesh(new THREE.TorusGeometry(r + 0.01, 0.01, 8, 40), M.ps1GrayDark, [x, 0.56, z], [Math.PI / 2, 0, 0]));
  };
  btn(0.15, 1.12, 0.62); btn(0.09, -1.08, 0.66); btn(0.09, -0.78, 0.66);
  g.add(mesh(new THREE.BoxGeometry(0.06, 0.012, 0.06), M.ledGreen, [-1.25, 0.565, 0.66]));
  // portas da frente (controles e cartões de memória)
  for (const x of [-0.55, 0.45]) {
    g.add(mesh(rbox(0.42, 0.13, 0.04, 0.02), M.darkPort, [x, 0.2, 0.935]));
    g.add(mesh(new THREE.BoxGeometry(0.36, 0.04, 0.03), M.darkPort, [x, 0.38, 0.935]));
  }
  return g;
}

export function buildPS2() {
  const M = MAT(), g = new THREE.Group();
  g.add(mesh(rbox(3.0, 0.62, 1.82, 0.03), M.ps2Black, [0, 0.31, 0]));
  // parte de cima "em degraus" com frisos
  g.add(mesh(rbox(2.9, 0.12, 1.5, 0.02), M.ps2Black, [0.05, 0.68, -0.12]));
  for (let i = 0; i < 9; i++) g.add(mesh(new THREE.BoxGeometry(2.86, 0.03, 0.055), M.matteBlack, [0.05, 0.755, -0.78 + i * 0.165]));
  // faixa da bandeja
  g.add(mesh(new THREE.BoxGeometry(2.96, 0.05, 0.02), M.darkPort, [0, 0.47, 0.912]));
  g.add(mesh(rbox(1.7, 0.16, 0.03, 0.01), M.piano, [-0.45, 0.58, 0.905]));
  // portas e LEDs
  for (const x of [0.62, 1.02]) {
    g.add(mesh(rbox(0.28, 0.11, 0.03, 0.015), M.darkPort, [x, 0.17, 0.912]));
    g.add(mesh(new THREE.BoxGeometry(0.26, 0.035, 0.03), M.darkPort, [x, 0.33, 0.912]));
  }
  g.add(mesh(new THREE.BoxGeometry(0.07, 0.04, 0.02), M.ledGreen, [1.32, 0.6, 0.915]));
  g.add(mesh(new THREE.BoxGeometry(0.07, 0.04, 0.02), M.ledBlue, [1.32, 0.5, 0.915]));
  return g;
}

export function buildPS3() {
  const M = MAT(), g = new THREE.Group();
  const s = new THREE.Shape();
  s.moveTo(-1.58, 0.06);
  s.lineTo(1.58, 0.06);
  s.lineTo(1.6, 0.58);
  s.quadraticCurveTo(0, 1.22, -1.6, 0.58);
  s.closePath();
  const geo = new THREE.ExtrudeGeometry(s, { depth: 2.62, bevelEnabled: true, bevelThickness: 0.06, bevelSize: 0.06, bevelSegments: 5, curveSegments: 40 });
  geo.translate(0, 0, -1.31);
  g.add(new THREE.Mesh(geo, M.piano));
  g.add(mesh(rbox(3.0, 0.1, 2.5, 0.03), M.matteBlack, [0, 0.05, 0]));
  // friso prateado na frente e fenda do disco
  g.add(mesh(rbox(3.18, 0.05, 0.04, 0.015), M.silver, [0, 0.16, 1.36]));
  g.add(mesh(new THREE.BoxGeometry(1.6, 0.014, 0.02), M.darkPort, [-0.35, 0.5, 1.37]));
  g.add(mesh(new THREE.BoxGeometry(0.12, 0.01, 0.02), M.silver, [1.15, 0.5, 1.372]));
  g.add(mesh(new THREE.BoxGeometry(0.12, 0.01, 0.02), M.silver, [1.15, 0.36, 1.372]));
  return g;
}

export function buildPS4() {
  const M = MAT(), g = new THREE.Group();
  const k = 0.25 / 0.53; // inclinação (paralelogramo)
  const prof = (y0, y1, inset = 0) => [[-1.55 + k * y0 + inset, y0], [1.3 + k * y0 - inset, y0], [1.3 + k * y1 - inset, y1], [-1.55 + k * y1 + inset, y1]];
  g.add(profileSlab(prof(0.0, 0.22), -1.375, 1.375, M.matteBlack));
  g.add(profileSlab(prof(0.22, 0.27, 0.05), -1.33, 1.33, M.darkPort, 0));
  g.add(profileSlab(prof(0.27, 0.53), -1.375, -0.47, M.piano));
  g.add(profileSlab(prof(0.27, 0.53), -0.41, 1.375, M.matteBlack));
  g.add(profileSlab(prof(0.27, 0.515, 0.02), -0.47, -0.41, M.ledBlue, 0));
  // fenda do disco e botões na frente
  g.add(mesh(new THREE.BoxGeometry(1.4, 0.012, 0.02), M.darkPort, [0.35, 0.4, 1.47], [0, 0, 0]));
  return g;
}

export function buildPS5() {
  const M = MAT(), g = new THREE.Group();
  g.add(mesh(new THREE.CylinderGeometry(0.62, 0.66, 0.06, 48), M.matteBlack, [0, 0.03, 0]));
  g.add(mesh(rbox(0.6, 3.6, 2.3, 0.08), M.piano, [0, 1.95, 0]));
  // painéis brancos curvos ("asas")
  const s = new THREE.Shape();
  s.moveTo(-1.26, 0.14);
  s.quadraticCurveTo(0.0, 0.0, 1.32, 0.08);
  s.quadraticCurveTo(1.06, 1.95, 1.4, 3.98);
  s.quadraticCurveTo(0.0, 3.84, -1.34, 3.92);
  s.quadraticCurveTo(-1.1, 2.0, -1.26, 0.14);
  for (const side of [-1, 1]) {
    const geo = new THREE.ExtrudeGeometry(s, { depth: 0.07, bevelEnabled: true, bevelThickness: 0.025, bevelSize: 0.025, bevelSegments: 3, curveSegments: 36 });
    geo.rotateY(-Math.PI / 2);
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const y = p.getY(i), z = p.getZ(i);
      const bend = 0.11 * ((y - 1.95) / 1.95) ** 2 + 0.05 * (z / 1.35) ** 2;
      p.setX(i, p.getX(i) * side + side * (0.335 + bend));
    }
    geo.computeVertexNormals();
    g.add(new THREE.Mesh(geo, M.ps5White));
  }
  // luzes azuis entre o núcleo e os painéis
  for (const side of [-1, 1]) {
    g.add(mesh(new THREE.BoxGeometry(0.025, 3.3, 0.025), M.ledBlue, [side * 0.31, 1.95, 1.14]));
  }
  g.add(mesh(new THREE.BoxGeometry(0.3, 0.012, 0.02), M.darkPort, [0, 0.75, 1.16]));
  return g;
}

export const CONSOLES = [
  { id: 'ps1', nome: 'PS1', build: buildPS1, teto: 350 },
  { id: 'ps2', nome: 'PS2 FAT', build: buildPS2, teto: 550 },
  { id: 'ps3', nome: 'PS3 FAT', build: buildPS3, teto: 700 },
  { id: 'ps4', nome: 'PS4 FAT', build: buildPS4, teto: 1000 },
  { id: 'ps5', nome: 'PS5 FAT', build: buildPS5, teto: 2800 },
];

// ------------------------------------------------------------------ carrossel de exposição
export function buildCarousel(n = 5, radius = 3.3) {
  const g = new THREE.Group();
  const top = phys({ color: '#0d1018', roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.08, envMapIntensity: 1.2 });
  const sideM = std({ color: '#151925', metalness: 0.6, roughness: 0.35 });
  g.add(mesh(new THREE.CylinderGeometry(4.7, 4.85, 0.32, 128), [sideM, top, sideM], [0, -0.16, 0]));
  const ring = mesh(new THREE.TorusGeometry(4.72, 0.03, 8, 160), basic({ color: '#5aa9ff' }), [0, 0.0, 0], [Math.PI / 2, 0, 0]);
  g.add(ring);
  const slots = [];
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    const slot = new THREE.Group();
    slot.position.set(Math.sin(a) * radius, 0, Math.cos(a) * radius);
    slot.rotation.y = a;
    const ped = mesh(new THREE.CylinderGeometry(1.45, 1.5, 0.1, 96), phys({ color: '#1a1f2c', roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.1 }), [0, 0.05, 0]);
    slot.add(ped);
    slot.add(mesh(new THREE.TorusGeometry(1.47, 0.018, 8, 96), basic({ color: '#7fc0ff' }), [0, 0.1, 0], [Math.PI / 2, 0, 0]));
    g.add(slot);
    slots.push(slot);
  }
  return { group: g, slots, ring };
}

// ------------------------------------------------------------------ TV de tubo (do RVA 4 Anos, adaptada)
function roundedRectShape(w, h, r) {
  const s = new THREE.Shape(), x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y);
  s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  return s;
}
export function buildTV(screenCanvas) {
  const g = new THREE.Group();
  const plastic = std({ color: '#3b3d44', roughness: 0.45, metalness: 0.05 });
  const dark = std({ color: '#141518', roughness: 0.6 });
  const body = new THREE.Mesh(new THREE.ExtrudeGeometry(roundedRectShape(2.0, 1.56, 0.2), {
    depth: 1.2, bevelEnabled: true, bevelThickness: 0.08, bevelSize: 0.07, bevelSegments: 5, curveSegments: 12,
  }), plastic);
  body.position.z = -1.2;
  g.add(body);
  g.add(mesh(new THREE.BoxGeometry(1.3, 1.0, 0.8), plastic, [0, 0, -1.6]));
  g.add(mesh(new THREE.ExtrudeGeometry(roundedRectShape(1.5, 1.18, 0.16), {
    depth: 0.04, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.02, bevelSegments: 3,
  }), dark, [-0.2, 0, 0.06]));
  const sg = new THREE.PlaneGeometry(1.36, 1.02, 24, 18);
  const p = sg.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i) / 0.68, y = p.getY(i) / 0.51;
    p.setZ(i, 0.07 * (1 - x * x * 0.6) * (1 - y * y * 0.6));
  }
  sg.computeVertexNormals();
  const tex = new THREE.CanvasTexture(screenCanvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  const screen = mesh(sg, basic({ map: tex, toneMapped: false }), [-0.2, 0, 0.11]);
  g.add(screen);
  const rc = canvas(256, 256), rx = rc.getContext('2d');
  const gr = rx.createLinearGradient(0, 0, 256, 256);
  gr.addColorStop(0, 'rgba(255,255,255,0.5)');
  gr.addColorStop(0.35, 'rgba(255,255,255,0.06)');
  gr.addColorStop(0.36, 'rgba(255,255,255,0)');
  gr.addColorStop(1, 'rgba(255,255,255,0.04)');
  rx.fillStyle = gr;
  rx.fillRect(0, 0, 256, 256);
  g.add(mesh(sg.clone(), basic({ map: new THREE.CanvasTexture(rc), transparent: true, blending: THREE.AdditiveBlending, opacity: 0.45, depthWrite: false }), [-0.2, 0, 0.125]));
  const knobM = std({ color: '#c9c3b8', roughness: 0.3, metalness: 0.6 });
  [0.32, 0.0].forEach((y) => g.add(mesh(new THREE.CylinderGeometry(0.1, 0.11, 0.08, 32), knobM, [0.76, y, 0.12], [Math.PI / 2, 0, 0])));
  for (let i = 0; i < 5; i++) g.add(mesh(new THREE.BoxGeometry(0.26, 0.022, 0.02), dark, [0.76, -0.25 - i * 0.07, 0.09]));
  [-0.7, 0.7].forEach((x) => g.add(mesh(new THREE.BoxGeometry(0.2, 0.08, 0.5), dark, [x, -0.86, -0.5])));
  return { group: g, tex };
}

// ------------------------------------------------------------------ celular
export function buildPhone(screenCanvas) {
  const g = new THREE.Group();
  g.add(mesh(rbox(0.8, 1.66, 0.085, 0.07, 6), phys({ color: '#0b0c10', roughness: 0.25, clearcoat: 1, clearcoatRoughness: 0.05, metalness: 0.3 })));
  g.add(mesh(rbox(0.81, 1.67, 0.06, 0.07, 6), std({ color: '#8a8f99', metalness: 1, roughness: 0.25 }), [0, 0, -0.005]));
  const tex = new THREE.CanvasTexture(screenCanvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  const screen = mesh(new THREE.PlaneGeometry(0.74, 1.6), basic({ map: tex, toneMapped: false }), [0, 0, 0.0435]);
  g.add(screen);
  // reflexo do vidro
  const glass = mesh(new THREE.PlaneGeometry(0.74, 1.6), phys({ color: '#000', roughness: 0.03, clearcoat: 1, envMapIntensity: 0.7,
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }), [0, 0, 0.044]);
  g.add(glass);
  return { group: g, tex };
}

// ------------------------------------------------------------------ onda sonora (barras de luz)
export function buildWave(n = 56, width = 5.2) {
  const geo = rbox(0.07, 1, 0.07, 0.03, 2);
  const mat = new THREE.MeshBasicMaterial({ color: '#ffffff', toneMapped: false });
  const im = new THREE.InstancedMesh(geo, mat, n);
  im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3);
  const xs = Array.from({ length: n }, (_, i) => -width / 2 + (i + 0.5) * (width / n));
  return { mesh: im, xs, n };
}

// ------------------------------------------------------------------ forma abstrata (wireframe -> render)
export function buildRenderShape() {
  const g = new THREE.Group();
  const geo = new THREE.TorusKnotGeometry(0.9, 0.27, 260, 36, 2, 3);
  const planeA = new THREE.Plane(new THREE.Vector3(0, -1, 0), 0); // mostra o que está ABAIXO de y
  const planeB = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0); // mostra o que está ACIMA de y
  const shaded = new THREE.Mesh(geo, phys({ color: '#b98cff', metalness: 0.55, roughness: 0.18, clearcoat: 1, clearcoatRoughness: 0.05,
    iridescence: 0.8, iridescenceIOR: 1.6, clippingPlanes: [planeA] }));
  const wire = new THREE.LineSegments(new THREE.WireframeGeometry(new THREE.TorusKnotGeometry(0.9, 0.27, 110, 12, 2, 3)),
    new THREE.LineBasicMaterial({ color: '#7fd6ff', transparent: true, opacity: 0.55, clippingPlanes: [planeB], toneMapped: false }));
  g.add(shaded, wire);
  return { group: g, planeA, planeB, shaded, wire };
}

// ------------------------------------------------------------------ claquete
export function buildClapper() {
  const g = new THREE.Group();
  const slate = canvasTex(800, 520, (x, w, h) => {
    x.fillStyle = '#16171c'; x.fillRect(0, 0, w, h);
    x.strokeStyle = '#e8e8ea'; x.lineWidth = 5;
    x.strokeRect(24, 24, w - 48, h - 48);
    x.beginPath(); x.moveTo(24, 200); x.lineTo(w - 24, 200); x.moveTo(24, 340); x.lineTo(w - 24, 340); x.moveTo(400, 200); x.lineTo(400, h - 24); x.stroke();
    x.fillStyle = '#f2f2f4'; x.textBaseline = 'middle';
    x.font = F(62); x.fillText('VINHETAS 2004', 60, 112);
    x.font = F(34, 800); x.fillStyle = '#9aa0ad';
    x.fillText('CENA', 60, 240); x.fillText('TAKE', 430, 240); x.fillText('DATA', 60, 380); x.fillText('3D + TRILHA', 430, 380);
    x.font = F(64); x.fillStyle = '#ffd25a';
    x.fillText('01', 60, 295); x.fillText('01', 430, 295); x.fillText('2027', 60, 440);
  });
  const stripes = canvasTex(512, 64, (x, w, h) => {
    x.fillStyle = '#f4f4f4'; x.fillRect(0, 0, w, h);
    x.fillStyle = '#111';
    for (let i = -2; i < 10; i++) { x.beginPath(); x.moveTo(i * 64, h); x.lineTo(i * 64 + 32, h); x.lineTo(i * 64 + 64, 0); x.lineTo(i * 64 + 32, 0); x.fill(); }
  });
  const board = std({ color: '#17181d', roughness: 0.55 });
  const front = [board, board, board, board, std({ map: slate, roughness: 0.6 }), board];
  g.add(mesh(new THREE.BoxGeometry(1.6, 1.04, 0.06), front, [0, 0, 0]));
  const stripeM = [board, board, std({ map: stripes, roughness: 0.5 }), board, std({ map: stripes, roughness: 0.5 }), board];
  g.add(mesh(new THREE.BoxGeometry(1.6, 0.2, 0.06), stripeM, [0, 0.63, 0]));
  const hinge = new THREE.Group();
  hinge.position.set(-0.8, 0.74, 0);
  hinge.add(mesh(new THREE.BoxGeometry(1.6, 0.2, 0.06), stripeM, [0.8, 0.1, 0]));
  g.add(hinge);
  return { group: g, hinge };
}

// ------------------------------------------------------------------ mesas e cartões
export function woodTexture(seed = 3, base = '#2a1c14') {
  return canvasTex(1024, 1024, (x, w, h) => {
    x.fillStyle = base; x.fillRect(0, 0, w, h);
    const r = rng(seed);
    for (let i = 0; i < 140; i++) {
      const y = r() * h, a = 0.03 + r() * 0.08;
      x.strokeStyle = r() < 0.5 ? `rgba(0,0,0,${a})` : `rgba(255,220,180,${a * 0.5})`;
      x.lineWidth = 1 + r() * 4;
      x.beginPath();
      x.moveTo(0, y);
      for (let k = 0; k <= 8; k++) x.lineTo((k / 8) * w, y + Math.sin(k * 0.9 + i) * (4 + r() * 6));
      x.stroke();
    }
  });
}

export function buildRuleCard(drawFace) {
  const tex = canvasTex(1440, 400, drawFace);
  const paper = std({ color: '#f3efe6', roughness: 0.75 });
  return new THREE.Mesh(new THREE.BoxGeometry(3.6, 0.03, 1.0), [paper, paper, std({ map: tex, roughness: 0.7 }), paper, paper, paper]);
}
