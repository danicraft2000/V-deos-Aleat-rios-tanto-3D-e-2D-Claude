// As 12 cenas do vídeo "Plano dos Sonhos 2027". Cada cena desenha o quadro do tempo t (segundos absolutos).
import * as F from './fx.js';
import { COR, CAIXINHAS, ICON } from './fx.js';
import { W, H, clamp, lerp, prog, easeOutCubic, easeInCubic, easeInOutCubic, easeOutBack, easeInQuad, easeInOutSine, rng, canvas, brl } from './util.js';
import * as T from './three3d.js';
import * as M from './modelos.js';
const { THREE } = T;

const S = {};
// registro das cenas
export const SCENES = {};
function SCENES_DEF(id, fn) { SCENES[id] = fn; }
const lazy = (k, fn) => (S[k] ??= fn());
const v3 = (x, y, z) => new THREE.Vector3(x, y, z);

// título em duas linhas: chamada pequena + linha grande
function titulo(ctx, t, t0, pequena, grande, o = {}) {
  const y = o.y ?? 250;
  F.line(ctx, pequena, W / 2, y, t, t0, { size: o.ps ?? 44, weight: 800, color: o.kicker ?? COR.cinza, tracking: 5, out: o.out });
  F.line(ctx, grande, W / 2, y + (o.gap ?? 104), t, t0 + 0.12, { size: o.gs ?? 90, accent: o.accent ?? COR.ouro, out: o.out, color: o.color });
}

// ================================================================== CENAS 1 e 2: moedas, medalha, contador, impulso
function coinsSet() {
  return lazy('coins', () => {
    const scene = T.newScene();
    const cam = T.camera(34);
    const table = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.MeshPhysicalMaterial({
      color: '#05060a', roughness: 0.32, metalness: 0.2, clearcoat: 1, clearcoatRoughness: 0.12, transparent: true, opacity: 0.8,
    }));
    table.rotation.x = -Math.PI / 2;
    table.renderOrder = 1;
    T.fadeFloor(table.material, 0.1, 0.26);
    scene.add(table);
    const mirror = new THREE.Group();
    mirror.scale.y = -1;
    scene.add(mirror);
    const r = rng(11);
    const stacks = [[-1.15, 0.25, 9], [0.08, -0.35, 12], [1.2, 0.42, 7]];
    const coins = [];
    stacks.forEach(([sx, sz, n], si) => {
      for (let i = 0; i < n; i++) {
        const real = M.buildCoin(0.5, 0.075);
        const ghost = new THREE.Mesh(real.geometry, real.material);
        scene.add(real);
        mirror.add(ghost);
        coins.push({ real, ghost, si, i, x: sx + (r() - 0.5) * 0.07, z: sz + (r() - 0.5) * 0.07, y: 0.0375 + i * 0.077,
          ry: r() * 6.28, tx: (r() - 0.5) * 0.04, tz: (r() - 0.5) * 0.04,
          fly: { dx: (r() - 0.5) * 7, dy: 6 + r() * 5, dz: -1 - r() * 5, rx: (r() - 0.5) * 16, rz: (r() - 0.5) * 16, d: r() } });
      }
    });
    coins.slice().sort((a, b) => a.i - b.i || a.si - b.si).forEach((c, k, arr) => { c.drop = 0.7 + (k / arr.length) * 4.1; });
    const medal = M.buildMedal();
    medal.group.position.set(0, 2.0, -3.2);
    medal.group.scale.setScalar(0.72);
    scene.add(medal.group);
    T.lights(scene, { key: 2.3, rim: 2.6, rimColor: '#ffd9a0', keyPos: [-4, 6, 6], rimPos: [5, 4, -5] });
    const glow = T.glowSprite('#ffcf70', 7, 0.2);
    glow.position.set(0, 2.0, -4.4);
    scene.add(glow);
    return { scene, cam, coins, medal };
  });
}
function flyS(c, t) {
  if (t < 8.6) return 0;
  let s = easeInCubic(clamp((t - (8.65 + c.fly.d * 1.1)) / 0.6));
  if (t > 10.85) s *= 1 - easeInOutCubic(clamp((t - 10.85 - (1 - c.fly.d) * 0.15) / 0.75));
  return s;
}
function poseCoins(set, t) {
  for (const c of set.coins) {
    let x = c.x, y = c.y, z = c.z, rx = c.tx, rz = c.tz;
    const pd = (t - c.drop) / 0.42;
    const vis = pd >= 0;
    if (pd >= 0 && pd < 1) { y += 3.6 * (1 - easeInQuad(pd)); rx += (1 - pd) * 2.2; rz += (1 - pd) * 1.4; }
    else if (pd >= 1) { const b = t - c.drop - 0.42; if (b < 0.14) y += Math.sin((b / 0.14) * Math.PI) * 0.03; }
    if (t > 7.0 && t < 8.9) { const k = clamp((t - 7.0) / 1.6) * 0.05; rx += Math.sin(t * 57 + c.i * 3 + c.si) * k; rz += Math.cos(t * 49 + c.i) * k; }
    const s = flyS(c, t);
    if (s > 0) { x += c.fly.dx * s; y += c.fly.dy * s * s + 0.6 * s; z += c.fly.dz * s; rx += c.fly.rx * s; rz += c.fly.rz * s; }
    for (const m of [c.real, c.ghost]) {
      m.visible = vis;
      m.position.set(x, y, z);
      m.rotation.set(rx, c.ry, rz);
    }
  }
}
// contador de saldo (desce no impulso e volta no rebobinar)
function saldo(t) {
  if (t < 2.6) return 0;
  if (t < 8.7) return 8750 * easeOutCubic(prog(t, 2.6, 5.0));
  if (t < 10.85) return 8750 * (1 - easeInQuad(prog(t, 8.75, 10.4)));
  return 8750 * easeInOutCubic(prog(t, 10.9, 11.65));
}
const ADS = [
  [8.55, 'OFERTA RELÂMPAGO!', 375, 480, -0.09, 'warning'],
  [8.85, 'COMPRAR AGORA', 700, 650, 0.07, 'cart'],
  [9.15, '12x SEM JUROS', 340, 830, 0.05, 'card'],
  [9.45, 'SÓ HOJE!', 730, 1000, -0.08, 'clock'],
  [9.75, 'ÚLTIMAS UNIDADES', 370, 1170, -0.04, 'warning'],
  [10.0, 'FRETE GRÁTIS', 700, 1330, 0.06, 'box'],
];
function drawAd(ctx, ad, t) {
  const [t0, txt, x, y, rot, icon] = ad;
  let p = easeOutBack(clamp((t - t0) / 0.3), 2.6);
  if (t > 10.85) p *= 1 - easeInOutCubic(clamp((t - 10.85 - (1 - (t0 - 8.5) / 1.6) * 0.3) / 0.45));
  if (p <= 0.01) return;
  const shake = t < 10.85 ? Math.sin(t * 70 + x) * 4 : 0;
  ctx.save();
  ctx.translate(x + shake, y);
  ctx.rotate(rot + Math.sin(t * 9 + y) * 0.015);
  ctx.scale(p * (1 + 0.04 * Math.sin(t * 12 + x)), p);
  ctx.font = F.font(42, 900);
  const w = ctx.measureText(txt).width + 140, h = 96;
  ctx.shadowColor = 'rgba(255,60,80,0.55)';
  ctx.shadowBlur = 40;
  const g = ctx.createLinearGradient(-w / 2, 0, w / 2, 0);
  g.addColorStop(0, '#ff3d5a');
  g.addColorStop(1, '#ff8a3d');
  ctx.fillStyle = g;
  F.roundRect(ctx, -w / 2, -h / 2, w, h, 26);
  ctx.fill();
  ctx.shadowColor = 'transparent';
  ICON[icon](ctx, -w / 2 + 58, 0, 50, '#fff');
  ctx.fillStyle = '#fff';
  ctx.textBaseline = 'middle';
  ctx.textAlign = 'left';
  ctx.fillText(txt, -w / 2 + 104, 3);
  ctx.restore();
}

SCENES_DEF('gancho', async (ctx, t) => {
  const s = coinsSet();
  F.bg(ctx, t, { top: '#0d1020', bottom: '#030407', glows: [['rgba(255,190,80,1)', W / 2, 560, 620, 0.22]] });
  poseCoins(s, t);
  // câmera: plano geral -> aproxima das moedas (a medalha sobe e sai de quadro)
  const b = easeInOutCubic(prog(t, 5.2, 6.6));
  s.medal.group.visible = true;
  s.medal.group.rotation.y = 0.5 + t * 0.9;
  s.medal.group.position.y = 2.0 + Math.sin(t * 1.6) * 0.06 + b * 2.8;
  const pos = [lerp(0.15 - t * 0.02, 0.05, b), lerp(2.35, 1.55, b), lerp(8.9 - t * 0.12, 5.6, b)];
  const tgt = [0, lerp(1.25, 0.62, b), 0];
  T.aim(s.cam, pos, tgt);
  T.draw3D(ctx, s.scene, s.cam, { bloom: { strength: 0.5 } });
  // textos
  const up = easeInOutCubic(prog(t, 5.2, 6.0));
  F.popPill(ctx, '*1º LUGAR* · EMPREENDA SENAC', W / 2, 250, t, 0.7, { size: 38, icon: 'star', iconColor: COR.ouro, out: 5.1 });
  const val = saldo(t);
  if (t > 2.5) {
    const a = clamp((t - 2.5) / 0.3);
    ctx.save();
    ctx.globalAlpha = a;
    F.money(ctx, val, W / 2, lerp(1000, 330, up), { size: lerp(140, 96, up), gold: true, cents: true, glow: t > 5.0 && t < 5.6 ? 'rgba(255,200,80,0.9)' : null });
    ctx.restore();
  }
  if (t > 5.0 && t < 6.2) F.sparkles(ctx, t, 9, { n: 26, x: 160, y: 820, w: 760, h: 300, alpha: 1 - prog(t, 5.6, 6.2) });
  F.line(ctx, 'MEU MEDO:', W / 2, 520, t, 5.75, { size: 54, weight: 800, color: COR.cinza, tracking: 4, out: 8.05 });
  F.line(ctx, 'GASTAR TUDO', W / 2, 640, t, 5.9, { size: 100, out: 8.1 });
  F.line(ctx, 'POR *IMPULSO*', W / 2, 755, t, 6.05, { size: 100, accent: COR.coral, out: 8.15 });
});

SCENES_DEF('impulso', async (ctx, t) => {
  const s = coinsSet();
  const red = clamp((t - 9.2) / 1.0) * (1 - clamp((t - 10.85) / 0.4));
  F.bg(ctx, t, { top: '#140a12', bottom: '#030407', glows: [['rgba(255,60,80,1)', W / 2, 900, 900, 0.25 * red]] });
  poseCoins(s, t);
  s.medal.group.visible = false;
  const sh = t > 9.6 && t < 10.85 ? (t - 9.6) * 0.05 : 0;
  T.aim(s.cam, [0.05 + Math.sin(t * 41) * sh, 1.55 + Math.cos(t * 37) * sh, 5.6], [0, 0.62, 0]);
  T.draw3D(ctx, s.scene, s.cam, { bloom: { strength: 0.5 } });
  for (const ad of ADS) drawAd(ctx, ad, t);
  // saldo
  const val = saldo(t);
  const draining = t > 8.7 && t < 10.85;
  F.money(ctx, val, W / 2, 330, { size: 96, gold: !draining, color: draining ? COR.coral : null, cents: true });
  // vermelho + glitch e depois rebobina
  if (red > 0) { ctx.fillStyle = `rgba(255,30,60,${0.16 * red})`; ctx.fillRect(0, 0, W, H); }
  if (t > 10.25 && t < 10.85) F.glitch(ctx, t, 0.9);
  if (t > 10.8 && t < 11.75) {
    F.tracking(ctx, t, 1.0 - prog(t, 11.4, 11.75) * 0.8);
    ctx.save();
    ctx.globalAlpha = 0.95;
    ICON.rewind(ctx, 120, 168, 70, '#fff');
    ctx.font = F.font(40, 800);
    ctx.fillStyle = '#fff';
    ctx.textBaseline = 'middle';
    ctx.fillText('REBOBINANDO…', 175, 171);
    ctx.restore();
  }
  F.flash(ctx, t, 10.82, 0.35, 0.7);
  F.line(ctx, 'ANTES DE GASTAR UM REAL…', W / 2, 560, t, 11.75, { size: 60 });
  F.line(ctx, '…EU FIZ UM *PLANO*.', W / 2, 690, t, 13.2, { size: 86 });
});

// ================================================================== CENA 3: janeiro de 2027
function calendarSet() {
  return lazy('cal', () => {
    const scene = T.newScene('room');
    const cam = T.camera(38);
    const desk = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.MeshStandardMaterial({ map: M.woodTexture(5, '#24170f'), roughness: 0.7, envMapIntensity: 0.3 }));
    desk.material.map.repeat.set(3, 3);
    desk.material.map.wrapS = desk.material.map.wrapT = THREE.RepeatWrapping;
    T.fadeFloor(desk.material, 0.2, 0.45);
    desk.rotation.x = -Math.PI / 2;
    scene.add(desk);
    const cal = M.buildCalendar();
    scene.add(cal.group);
    const sh = T.contactShadow(4.2, 2.6, 0.7);
    sh.position.set(0, 0.003, -0.4);
    scene.add(sh);
    T.lights(scene, { key: 1.6, rim: 1.4, keyColor: '#fff1dc', rimColor: '#9fc4ff' });
    return { scene, cam, cal };
  });
}
SCENES_DEF('janeiro', async (ctx, t, lt) => {
  const s = calendarSet();
  F.bg(ctx, t, { top: '#101626', bottom: '#05060b', bokeh: 'rgba(160,200,255,1)', bokehAlpha: 0.6 });
  const flip = easeInOutCubic(prog(t, 15.8, 16.6));
  s.cal.pages['DEZ 2026'].rotation.x = -flip * 3.2;
  s.cal.pages['DEZ 2026'].visible = flip < 0.98;
  const st = clamp((t - 17.0) / 0.22);
  s.cal.stamp.visible = st > 0;
  s.cal.stamp.scale.setScalar(lerp(2.4, 1, easeInCubic(st)));
  s.cal.stamp.material.opacity = Math.min(1, st * 2);
  T.aim(s.cam, [0.5 - lt * 0.05, 2.4, 9.6 - lt * 0.06], [0, 1.25, 0]);
  T.draw3D(ctx, s.scene, s.cam);
  titulo(ctx, t, 14.9, 'O PRÊMIO CAI EM', '*JANEIRO DE 2027*', { y: 230 });
  // cartão: até lá, nada de parcelar
  const p = easeOutCubic(clamp((t - 18.2) / 0.5));
  if (p > 0) {
    ctx.save();
    ctx.globalAlpha = p;
    ctx.translate(0, (1 - p) * 60);
    F.card(ctx, 70, 1330, 940, 230, { accent: COR.coral });
    ctx.save();
    ctx.translate(205, 1445);
    ICON.card(ctx, 0, 0, 170, '#cfd6e6');
    ctx.font = F.font(46, 900); ctx.fillStyle = '#0d1220'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText('12x', 0, 18);
    const xp = clamp((t - 18.9) / 0.25);
    if (xp > 0) { ctx.globalAlpha = xp; ICON.cross(ctx, 0, 0, 150 * lerp(1.6, 1, easeOutCubic(xp)), COR.coral); }
    ctx.restore();
    F.line(ctx, 'ATÉ LÁ:', 340, 1415, t, 18.3, { size: 40, weight: 800, color: COR.cinza, align: 'left', tracking: 3 });
    F.line(ctx, 'NADA DE *PARCELAR*', 340, 1480, t, 18.5, { size: 52, align: 'left', accent: COR.coral });
    F.line(ctx, 'CONTANDO COM ELE', 340, 1540, t, 18.65, { size: 44, weight: 800, align: 'left' });
    ctx.restore();
  }
});

// ================================================================== CENAS 4 e 5: as 4 caixinhas (estante de 2 andares) e o rendimento
const FILL = [[25.2, 26.5], [26.9, 28.6], [29.0, 30.2], [30.9, 32.2]];
const LID = [26.7, 28.8, 30.4, 32.4];
const HT = 1.95; // altura do degrau de trás
const JPOS = [[-1.0, HT, -1.25], [1.0, HT, -1.25], [-1.0, 0, 0.6], [1.0, 0, 0.6]];
function jarsSet() {
  return lazy('jars', () => {
    const scene = T.newScene();
    const cam = T.camera(38);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.MeshPhysicalMaterial({
      color: '#070910', roughness: 0.35, metalness: 0.15, clearcoat: 1, clearcoatRoughness: 0.18 }));
    T.fadeFloor(floor.material, 0.1, 0.3);
    floor.rotation.x = -Math.PI / 2;
    scene.add(floor);
    // estante: degrau de acrílico preto com filete de luz na borda
    const stand = new THREE.Mesh(new THREE.BoxGeometry(4.6, HT, 2.0), new THREE.MeshPhysicalMaterial({
      color: '#0c0f18', roughness: 0.28, metalness: 0.25, clearcoat: 1, clearcoatRoughness: 0.1 }));
    stand.position.set(0, HT / 2, -1.25);
    scene.add(stand);
    const strip = new THREE.Mesh(new THREE.BoxGeometry(4.6, 0.025, 0.025), new THREE.MeshBasicMaterial({ color: '#9fcbff', toneMapped: false }));
    strip.position.set(0, HT - 0.015, -0.25);
    scene.add(strip);
    const sh0 = T.contactShadow(5.6, 2.8, 0.7);
    sh0.position.set(0, 0.002, -1.2);
    scene.add(sh0);
    const jars = CAIXINHAS.map((cx, j) => {
      const jar = M.buildJar(cx.cor);
      jar.group.position.set(...JPOS[j]);
      scene.add(jar.group);
      const sh = T.contactShadow(1.9, 1.9, 0.75);
      sh.position.set(JPOS[j][0], JPOS[j][1] + 0.003, JPOS[j][2]);
      scene.add(sh);
      return jar;
    });
    const r = rng(21);
    const piles = CAIXINHAS.map((cx) => {
      const fillH = 0.05 + (cx.valor / 5400) * 1.1;
      const list = [];
      for (let y = 0.03; y < fillH; y += 0.04) {
        for (let k = 0; k < 6; k++) {
          const a = r() * 6.283, rad = Math.sqrt(r()) * 0.36;
          list.push({ x: Math.cos(a) * rad, z: Math.sin(a) * rad, y: y + r() * 0.02, rx: (r() - 0.5) * 0.8, rz: (r() - 0.5) * 0.8, ry: r() * 6.28 });
        }
      }
      return list;
    });
    const total = piles.reduce((a, p) => a + p.length, 0);
    const inst = new THREE.InstancedMesh(M.coinGeometry(0.15, 0.032, 24),
      new THREE.MeshStandardMaterial({ color: '#ebb94f', metalness: 1, roughness: 0.3 }), total);
    scene.add(inst);
    const lock = M.buildLock();
    lock.position.set(0, 1.05, 0.66);
    jars[0].group.add(lock);
    // gráfico do rendimento: tubo de luz verde que cresce atrás da estante, com área translúcida embaixo
    const pts = [];
    for (let i = 0; i <= 40; i++) {
      const u = i / 40;
      pts.push(new THREE.Vector3(-2.5 + u * 4.8, 2.15 + (u * u * 0.55 + u * 0.45) * 2.1 + Math.sin(u * 15) * 0.06, -2.85));
    }
    const curve = new THREE.CatmullRomCurve3(pts);
    const chart = new THREE.Mesh(new THREE.TubeGeometry(curve, 200, 0.05, 10), new THREE.MeshBasicMaterial({ color: '#36E39A', toneMapped: false }));
    scene.add(chart);
    const NA = 120, pos = [], col = [], idx = [];
    for (let i = 0; i <= NA; i++) {
      const p = curve.getPointAt(i / NA);
      pos.push(p.x, p.y, p.z - 0.02, p.x, 1.6, p.z - 0.02);
      col.push(0.08, 0.36, 0.22, 0, 0, 0);
      if (i < NA) idx.push(2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 1, 2 * i + 3, 2 * i + 2);
    }
    const areaGeo = new THREE.BufferGeometry();
    areaGeo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    areaGeo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    areaGeo.setIndex(idx);
    const area = new THREE.Mesh(areaGeo, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, blending: THREE.AdditiveBlending,
      depthWrite: false, side: THREE.DoubleSide, toneMapped: false }));
    scene.add(area);
    const tip = T.glowSprite('#9dffd2', 1.3, 0.95);
    scene.add(tip);
    T.lights(scene, { key: 2.0, rim: 2.4, keyPos: [-3, 7, 6] });
    return { scene, cam, jars, piles, inst, lock, chart, area, curve, tip };
  });
}
const _m4 = new THREE.Matrix4(), _q = new THREE.Quaternion(), _e = new THREE.Euler(), _p = new THREE.Vector3(), _s = new THREE.Vector3();
function poseJars(s, t) {
  let idx = 0;
  s.piles.forEach((list, j) => {
    const [a, b] = FILL[j];
    const [bx, by, bz] = JPOS[j];
    const rise = easeOutCubic(clamp((t - 21.9 - j * 0.15) / 0.7));
    s.jars[j].group.position.y = by + (1 - rise) * -2.5;
    const gy = s.jars[j].group.position.y;
    list.forEach((c, k) => {
      const td = a + (k / list.length) * (b - a);
      const p = (t - td) / 0.32;
      if (p < 0) _s.set(0, 0, 0);
      else _s.set(1, 1, 1);
      const y = p < 1 ? lerp(2.5, c.y, easeInQuad(clamp(p))) : c.y;
      _p.set(bx + c.x, y + gy, bz + c.z);
      _e.set(c.rx + (p < 1 ? (1 - clamp(p)) * 3 : 0), c.ry, c.rz);
      _q.setFromEuler(_e);
      _m4.compose(_p, _q, _s);
      s.inst.setMatrixAt(idx++, _m4);
    });
    // tampa: aparece no alto, desce e fecha o pote
    const lp = clamp((t - (LID[j] - 0.45)) / 0.45);
    const lid = s.jars[j].lid;
    lid.visible = lp > 0;
    lid.position.y = 1.54 + (1 - easeOutCubic(lp)) * 0.75;
    lid.rotation.z = (1 - lp) * 0.3;
  });
  s.inst.instanceMatrix.needsUpdate = true;
  const lk = clamp((t - 26.95) / 0.35);
  s.lock.visible = lk > 0;
  s.lock.scale.setScalar(lerp(0.2, 1, easeOutBack(lk, 2.5)));
  s.lock.rotation.y = Math.sin(t * 2) * 0.15;
}
// câmera contínua das cenas 4 e 5 (abre um pouco quando começa o rendimento)
function jarsCam(s, t) {
  const lt = t - 21.8;
  const k = easeInOutCubic(prog(t, 35.9, 37.4));
  const a = [Math.sin(lt * 0.15) * 0.5, 4.6, 14.3 - lt * 0.04];
  const b = [Math.sin(lt * 0.15) * 0.5, 5.2, 16.3];
  T.aim(s.cam, a.map((v, i) => lerp(v, b[i], k)), [0, lerp(1.75, 1.7, k), -0.3]);
}
// etiquetas: fileira de trás em cima dos potes, fileira da frente embaixo
function jarLabels(ctx, s, t, o = {}) {
  s.jars.forEach((jar, j) => {
    const cx = CAIXINHAS[j];
    const top = j < 2;
    const [x, y] = T.toScreen(jar.group, s.cam, top ? [0, 1.78, 0] : [0, -0.02, 0.56]);
    const a = clamp((t - 22.6 - j * 0.12) / 0.4) * (o.alpha ?? 1);
    if (a <= 0) return;
    const [fa, fb] = FILL[j];
    const active = t >= fa - 0.2 && t < LID[j] + 0.4;
    const k = easeOutCubic(clamp((t - fa) / (fb - fa)));
    ctx.save();
    ctx.globalAlpha = a * (t > fa - 0.2 ? 1 : 0.7);
    const y0 = top ? y - 136 : y + 16;
    ctx.translate(x, y0 + (1 - a) * (top ? 24 : -24));
    if (active) {
      const g = ctx.createRadialGradient(0, 64, 0, 0, 64, 200);
      g.addColorStop(0, cx.cor + '44');
      g.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = g;
      ctx.fillRect(-200, -136, 400, 400);
    }
    ctx.font = F.font(28, 900);
    ctx.letterSpacing = '1px';
    const nw = ctx.measureText(cx.nome).width, lw = 44 + 12 + nw;
    ctx.fillStyle = cx.cor;
    ctx.beginPath(); ctx.arc(-lw / 2 + 22, 22, 22, 0, 6.283); ctx.fill();
    ICON[cx.icone](ctx, -lw / 2 + 22, 22, 28, '#0b0f18');
    ctx.fillStyle = COR.branco;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.fillText(cx.nome, -lw / 2 + 56, 24);
    ctx.letterSpacing = '0px';
    ctx.save();
    ctx.globalAlpha *= t > fa ? 1 : 0.45;
    F.money(ctx, Math.round((cx.valor * k) / 10) * 10, 0, 96, { size: 48, color: cx.cor });
    ctx.restore();
    ctx.font = F.font(24, 800);
    ctx.textBaseline = 'alphabetic';
    const nst = j === 0 && t > 27.0;
    F.drawRich(ctx, nst ? `${cx.pct}% · *NÃO SE TOCA*` : `${cx.pct}% DO PRÊMIO`, 0, 130, { color: COR.cinza, accent: COR.verde });
    ctx.restore();
  });
}
SCENES_DEF('caixinhas', async (ctx, t) => {
  const s = jarsSet();
  F.bg(ctx, t, { top: '#0b1122', bottom: '#04050a', glows: [['rgba(80,140,255,1)', W / 2, 1000, 800, 0.16]] });
  poseJars(s, t);
  s.chart.visible = false;
  s.area.visible = false;
  s.tip.visible = false;
  jarsCam(s, t);
  T.draw3D(ctx, s.scene, s.cam, { bloom: { strength: 0.45 } });
  titulo(ctx, t, 22.3, 'NO DIA EM QUE CAIR:', 'AS *4 CAIXINHAS*', { y: 220, out: 32.5 });
  F.popPill(ctx, 'R$ 8.750 DIVIDIDOS *ANTES DE QUALQUER COMPRA*', W / 2, 968, t, 23.2, { size: 28, accent: COR.ouro, out: 32.6 });
  jarLabels(ctx, s, t);
  F.line(ctx, 'CADA CAIXINHA SÓ PAGA', W / 2, 235, t, 32.9, { size: 58, out: 35.55 });
  F.line(ctx, 'O *SEU* SONHO', W / 2, 335, t, 33.05, { size: 84, out: 35.6 });
});

SCENES_DEF('rendendo', async (ctx, t, lt) => {
  const s = jarsSet();
  F.bg(ctx, t, { top: '#08161a', bottom: '#030507', glows: [['rgba(54,227,154,1)', W / 2, 820, 900, 0.18]] });
  poseJars(s, t);
  // gráfico crescendo atrás da estante
  const gp = easeInOutCubic(prog(t, 37.8, 39.6));
  s.chart.visible = gp > 0.01;
  s.chart.geometry.setDrawRange(0, Math.floor(gp * 200) * 10 * 6);
  s.area.visible = gp > 0.01;
  s.area.geometry.setDrawRange(0, Math.floor(gp * 120) * 6);
  s.tip.visible = gp > 0.01;
  s.tip.position.copy(s.curve.getPointAt(Math.max(0.001, gp)));
  s.tip.material.opacity = 0.75 + 0.25 * Math.sin(t * 8);
  jarsCam(s, t);
  T.draw3D(ctx, s.scene, s.cam, { bloom: { strength: 0.6 } });
  jarLabels(ctx, s, t, { alpha: 1 - clamp((t - 36.0) / 0.35) });
  F.sparkles(ctx, t, 13, { n: 22, x: 160, y: 620, w: 760, h: 640, color: '#b9ffd9', alpha: clamp((t - 37.6) / 0.6) });
  titulo(ctx, t, 36.2, 'DINHEIRO ESPERANDO', '= DINHEIRO *RENDENDO*', { y: 220, accent: COR.verde, gs: 74 });
  F.popPill(ctx, 'CDB 100% DO CDI', W / 2 - 205, 430, t, 37.9, { size: 30, icon: 'shield', iconColor: COR.verde });
  F.popPill(ctx, 'TESOURO SELIC', W / 2 + 225, 430, t, 38.1, { size: 30, icon: 'shield', iconColor: COR.verde });
  F.line(ctx, 'RESGATE EM QUALQUER DIA', W / 2, 518, t, 38.3, { size: 28, weight: 800, color: COR.cinza, tracking: 3 });
  const cp = easeOutCubic(clamp((t - 39.6) / 1.1));
  if (cp > 0) {
    ctx.save();
    ctx.globalAlpha = clamp((t - 39.6) / 0.25);
    F.money(ctx, 500 * cp, W / 2, 1448, { size: 124, prefix: '+R$ ', color: COR.verde, glow: 'rgba(54,227,154,0.7)' });
    ctx.restore();
    F.line(ctx, 'A MAIS EM 2027 (ESTIMATIVA)', W / 2, 1508, t, 39.9, { size: 32, weight: 800, color: COR.branco, tracking: 2 });
    F.line(ctx, 'CDI de 11% a 13,75% ao ano, já descontado o IR', W / 2, 1552, t, 40.1, { size: 24, weight: 600, color: COR.cinza });
  }
});

// ================================================================== CENAS 6 e 12: a coleção Fat (carrossel)
const HS = [44.6, 47.2, 49.8, 52.4, 55.0];
const INFO = [
  { nome: 'PS1', modelo: 'SCPH-1001 A 9001', onde: 'FEIRA DO ROLO', icone: 'pin', atencao: 'LEITURA (LENTE) E FONTE', chip: 'RETRÔ: COMPRA PRIMEIRO', chipIcon: 'arrowUp' },
  { nome: 'PS2 FAT', modelo: 'SCPH-3000x A 5000x', onde: 'FEIRA DO ROLO', icone: 'pin', atencao: 'LEITURA DO DISCO (LASER)', chip: 'RETRÔ: COMPRA PRIMEIRO', chipIcon: 'arrowUp' },
  { nome: 'PS3 FAT', modelo: 'CECHA A CECHQ', onde: 'MERCADO LIVRE / SHOPEE', icone: 'phone', atencao: 'LUZ AMARELA (YLOD) É CILADA' },
  { nome: 'PS4 FAT', modelo: 'CUH-10xx A 12xx', onde: 'MERCADO LIVRE / SHOPEE', icone: 'phone', atencao: 'PORTA HDMI E VENTOINHA' },
  { nome: 'PS5 FAT', modelo: 'CFI-10xx A 12xx', onde: 'MERCADO LIVRE / SHOPEE', icone: 'phone', atencao: 'PORTA HDMI · BARATO DEMAIS É GOLPE', chip: 'POR ÚLTIMO: O PREÇO TENDE A CAIR', chipIcon: 'arrowDown' },
];
// enquadramento de cada console (alvo y, distância, altura extra da câmera)
const FRAME = [[0.2, 6.6, 1.5], [0.25, 6.9, 1.5], [0.32, 7.1, 1.6], [0.2, 6.7, 1.5], [1.45, 9.8, 1.6]];
function carouselSet() {
  return lazy('car', () => {
    const scene = T.newScene();
    const cam = T.camera(36);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(120, 120), new THREE.MeshPhysicalMaterial({
      color: '#05070c', roughness: 0.42, metalness: 0.2, clearcoat: 0.6, clearcoatRoughness: 0.3 }));
    T.fadeFloor(floor.material, 0.07, 0.24);
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -0.32;
    scene.add(floor);
    const car = M.buildCarousel(5, 3.3);
    scene.add(car.group);
    const consoles = M.CONSOLES.map((c, i) => {
      const g = c.build();
      g.scale.setScalar(0.62);
      g.position.y = 0.1;
      car.slots[i].add(g);
      const sh = T.contactShadow(2.7, 2.4, 0.8);
      sh.position.y = 0.106;
      car.slots[i].add(sh);
      return g;
    });
    // centro: o pote da reserva, fechado com cadeado (aparece no final)
    // pedestal central (só aparece no final)
    const ped = new THREE.Group();
    ped.add(new THREE.Mesh(new THREE.CylinderGeometry(0.95, 1.0, 0.9, 96), new THREE.MeshPhysicalMaterial({
      color: '#0d111b', roughness: 0.25, metalness: 0.3, clearcoat: 1, clearcoatRoughness: 0.08 })));
    ped.children[0].position.y = 0.45;
    const pedRing = new THREE.Mesh(new THREE.TorusGeometry(0.96, 0.02, 8, 96), new THREE.MeshBasicMaterial({ color: '#4dffa6', toneMapped: false }));
    pedRing.rotation.x = Math.PI / 2;
    pedRing.position.y = 0.9;
    ped.add(pedRing);
    const pedSh = T.contactShadow(2.6, 2.6, 0.7);
    pedSh.position.y = 0.004;
    ped.add(pedSh);
    scene.add(ped);
    const jar = M.buildJar(COR.verde);
    jar.group.scale.setScalar(1.1);
    jar.group.position.y = 0.9;
    const lock = M.buildLock();
    lock.position.set(0, 1.05, 0.66);
    jar.group.add(lock);
    const r = rng(5);
    const coins = new THREE.InstancedMesh(M.coinGeometry(0.15, 0.032, 24), new THREE.MeshStandardMaterial({ color: '#ebb94f', metalness: 1, roughness: 0.3 }), 40);
    for (let i = 0; i < 40; i++) {
      const a = r() * 6.283, rad = Math.sqrt(r()) * 0.36;
      _p.set(Math.cos(a) * rad, 0.03 + Math.floor(i / 6) * 0.04 + r() * 0.02, Math.sin(a) * rad);
      _q.setFromEuler(_e.set((r() - 0.5) * 0.8, r() * 6, (r() - 0.5) * 0.8));
      coins.setMatrixAt(i, _m4.compose(_p, _q, _s.set(1, 1, 1)));
    }
    jar.group.add(coins);
    scene.add(jar.group);
    const cone = T.lightCone(7, 2.3, '#cfe3ff', 0.12);
    cone.position.set(0, 7.2, 3.3);
    scene.add(cone);
    T.lights(scene, { key: 1.7, rim: 2.4, keyPos: [-3, 8, 9], rimPos: [5, 4, -6] });
    const spot = new THREE.SpotLight('#ffffff', 16, 14, 0.45, 0.6, 1.5);
    spot.position.set(0, 7, 4.2);
    spot.target.position.set(0, 0, 3.3);
    scene.add(spot, spot.target);
    return { scene, cam, car, consoles, jar, ped, cone, spot };
  });
}
function carouselIndex(t) {
  let f = 0;
  for (let k = 1; k < 5; k++) f += easeInOutCubic(prog(t, HS[k] - 0.45, HS[k] + 0.25));
  return f;
}
function heroCam(f, lt) {
  const i = Math.min(3, Math.floor(f)), u = f - i;
  const a = FRAME[i], b = FRAME[Math.min(4, i + 1)];
  const ty = lerp(a[0], b[0], u), d = lerp(a[1], b[1], u), hh = lerp(a[2], b[2], u);
  return { pos: [Math.sin(lt * 0.4) * 0.35, ty + hh + 0.3, 3.3 + d], tgt: [0, ty - 0.12, 3.3] };
}
const _wp = new THREE.Vector3();
function priceTags(ctx, s, t, alpha) {
  // etiqueta na borda da frente de cada pedestal (não se sobrepõem)
  s.car.slots.forEach((slot, i) => {
    slot.getWorldPosition(_wp);
    _wp.y += 0.12;
    _wp.z += 1.62;
    const [x0, y, z] = T.pointToScreen(_wp, s.cam);
    if (z > 1) return;
    const x = clamp(x0, 165, 915);
    const c = M.CONSOLES[i];
    ctx.save();
    ctx.globalAlpha = alpha;
    F.pill(ctx, `${c.nome} · *R$ ${brl(c.teto)}*`, x, y, { size: 24, accent: COR.ouro, bg: 'rgba(10,14,24,0.9)', border: 'rgba(120,180,255,0.35)' });
    ctx.restore();
  });
}
SCENES_DEF('colecao', async (ctx, t, lt) => {
  const s = carouselSet();
  F.bg(ctx, t, { top: '#0a1124', bottom: '#020306', glows: [['rgba(77,163,255,1)', W / 2, 760, 700, 0.2]], bokeh: 'rgba(140,190,255,1)', bokehAlpha: 0.5 });
  s.jar.group.visible = false;
  s.ped.visible = false;
  s.spot.intensity = 10;
  const f = carouselIndex(t);
  const wide0 = 1 - easeInOutCubic(prog(t, 44.0, 44.9));
  const wide1 = easeInOutCubic(prog(t, 57.4, 58.6));
  const spin = t > 57.4 ? (t - 57.4) * 0.12 : 0;
  s.car.group.rotation.y = -(f + spin) * (Math.PI * 2 / 5) + (wide0 > 0 ? (44.6 - t) * 0.18 : 0);
  s.consoles.forEach((g, i) => {
    const near = Math.max(0, 1 - Math.abs(f - i));
    g.rotation.y = near * (-0.55 + Math.sin((t - HS[i]) * 0.5) * 0.25) + (1 - near) * 0.0;
  });
  const h = heroCam(f, lt);
  const wpos = [Math.sin(lt * 0.2) * 1.2, 13.2, 21.4], wtgt = [0, -1.2, 0];
  const w = Math.max(wide0, wide1);
  const pos = h.pos.map((v, k) => lerp(v, wpos[k], w)), tgt = h.tgt.map((v, k) => lerp(v, wtgt[k], w));
  T.aim(s.cam, pos, tgt);
  s.cone.material.opacity = 0.12 * (1 - w);
  T.draw3D(ctx, s.scene, s.cam, { bloom: { strength: 0.55 } });
  // abertura
  titulo(ctx, t, 42.4, 'SONHO Nº 1 · DESDE 2019', 'A COLEÇÃO *FAT*', { y: 230, kicker: COR.azul, accent: COR.azul, out: 44.4 });
  // cartão de cada console
  for (let i = 0; i < 5; i++) {
    const a = HS[i], b = HS[i] + 2.6;
    const vis = Math.min(clamp((t - a - 0.05) / 0.3), 1 - clamp((t - b + 0.4) / 0.25));
    if (vis <= 0) continue;
    const info = INFO[i], c = M.CONSOLES[i];
    ctx.save();
    ctx.globalAlpha = vis;
    ctx.translate(0, (1 - easeOutCubic(vis)) * 50);
    F.card(ctx, 60, 1210, 960, 360, { accent: COR.azul });
    ctx.textBaseline = 'alphabetic';
    ctx.textAlign = 'left';
    ctx.font = F.font(30, 800); ctx.fillStyle = COR.cinza; ctx.letterSpacing = '3px';
    ctx.fillText(`${i + 1}/5`, 110, 1280);
    ctx.font = F.font(26, 700); ctx.fillText(info.modelo, 200, 1280);
    ctx.letterSpacing = '0px';
    ctx.font = F.font(84, 900); ctx.fillStyle = COR.branco;
    ctx.fillText(info.nome, 105, 1375);
    ctx.textAlign = 'right';
    ctx.font = F.font(26, 800); ctx.fillStyle = COR.cinza; ctx.letterSpacing = '3px';
    ctx.fillText('PREÇO-TETO', 975, 1295);
    ctx.letterSpacing = '0px';
    F.money(ctx, c.teto, 975, 1375, { size: 78, gold: true, align: 'right' });
    F.pill(ctx, info.onde, 105, 1445, { size: 28, align: 'left', icon: info.icone, iconColor: COR.azul, bg: 'rgba(77,163,255,0.14)' });
    ctx.save();
    ICON.warning(ctx, 125, 1520, 40, COR.laranja);
    ctx.font = F.font(30, 800); ctx.fillStyle = COR.branco; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.fillText(info.atencao, 165, 1522);
    ctx.restore();
    ctx.restore();
    if (info.chip) F.popPill(ctx, info.chip, W / 2, 330, t, a + 0.15, { size: 32, icon: info.chipIcon, out: b - 0.4,
      iconColor: i === 4 ? COR.verde : COR.ouro, border: i === 4 ? COR.verde : COR.ouro });
  }
  // a regra
  if (t > 46.7 && t < 57.3) F.popPill(ctx, 'PASSOU DO TETO? *NÃO COMPRA.*', W / 2, 200, t, 46.75, { size: 34, accent: COR.coral, out: 57.0 });
  // final: todos no carrossel
  if (t > 57.8) {
    priceTags(ctx, s, t, clamp((t - 58.3) / 0.5));
    titulo(ctx, t, 58.0, 'PASSOU DO TETO?', '*NÃO COMPRA.*', { y: 230, accent: COR.coral });
    F.popPill(ctx, 'RETRÔ PRIMEIRO · *PS5 POR ÚLTIMO*', W / 2, 1400, t, 59.0, { size: 34, accent: COR.verde });
    F.popPill(ctx, 'TOTAL DA COLEÇÃO: *R$ 5.400*', W / 2, 1500, t, 59.4, { size: 36, accent: COR.ouro, border: 'rgba(255,201,74,0.5)' });
  }
});

SCENES_DEF('final', async (ctx, t, lt) => {
  const s = carouselSet();
  F.bg(ctx, t, { top: '#0c1226', bottom: '#020306', glows: [['rgba(255,201,74,1)', W / 2, 900, 800, 0.16]], bokehAlpha: 0.8 });
  s.jar.group.visible = true;
  s.ped.visible = true;
  s.spot.intensity = 6;
  s.jar.group.rotation.y = lt * 0.3;
  s.car.group.rotation.y = -lt * 0.16 + 0.4;
  s.consoles.forEach((g) => { g.rotation.y = 0; });
  s.cone.material.opacity = 0;
  const b = easeInOutSine(prog(lt, 0, 8));
  T.aim(s.cam, [Math.sin(lt * 0.12) * 1.0, lerp(6.0, 7.5, b), lerp(12.5, 15.5, b)], [0, lerp(1.35, 1.1, b), 0]);
  T.draw3D(ctx, s.scene, s.cam, { bloom: { strength: 0.65 } });
  F.line(ctx, '2019:', W / 2, 250, t, 122.0, { size: 46, weight: 800, color: COR.cinza, tracking: 6 });
  F.line(ctx, 'UM SONHO', W / 2, 345, t, 122.15, { size: 84, color: '#c9cfdd' });
  F.line(ctx, '2027:', W / 2, 455, t, 124.1, { size: 46, weight: 800, color: COR.ouro, tracking: 6 });
  F.line(ctx, 'UM *PLANO*.', W / 2, 560, t, 124.25, { size: 110 });
  if (t > 124.2 && t < 125.6) F.sparkles(ctx, t, 31, { n: 24, x: 200, y: 380, w: 680, h: 260, alpha: 1 - prog(t, 125.0, 125.6) });
  F.popPill(ctx, 'ASSISTA ANTES DE *CADA COMPRA*', W / 2, 1470, t, 126.4, { size: 38, icon: 'clock', iconColor: COR.ouro, border: 'rgba(255,201,74,0.5)' });
  F.line(ctx, 'PLANO DOS SONHOS 2027', W / 2, 1555, t, 126.8, { size: 26, weight: 800, color: COR.cinza, tracking: 6 });
});

// ================================================================== CENA 7: Feira do Rolo (TV sem sinal)
const _tvc = canvas(512, 384);
function drawTVScreen(t) {
  const x = _tvc.getContext('2d');
  const ok = t > 69.0;
  if (!ok) {
    x.drawImage(F.noiseCanvas(Math.floor(t * 30)), (Math.floor(t * 30) * 37) % 100, 0, 170, 128, 0, 0, 512, 384);
    x.fillStyle = 'rgba(0,0,0,0.55)';
    x.fillRect(96, 150, 320, 84);
    x.fillStyle = '#fff';
    x.font = F.font(46, 900);
    x.textAlign = 'center';
    x.textBaseline = 'middle';
    x.fillText('SEM SINAL', 256, 194);
  } else {
    ['#c0c0c0', '#c0c000', '#00c0c0', '#00c000', '#c000c0', '#c00000', '#0000c0'].forEach((c, i) => {
      x.fillStyle = c;
      x.fillRect((i * 512) / 7, 0, 512 / 7 + 1, 280);
    });
    x.fillStyle = '#101010';
    x.fillRect(0, 280, 512, 104);
    x.fillStyle = '#4dff9a';
    x.font = F.font(46, 900);
    x.textAlign = 'center';
    x.textBaseline = 'middle';
    x.fillText('SINAL OK', 256, 334);
  }
}
function feiraSet() {
  return lazy('feira', () => {
    const scene = T.newScene('room');
    const cam = T.camera(38);
    const table = new THREE.Mesh(new THREE.BoxGeometry(9, 0.2, 5), new THREE.MeshStandardMaterial({ map: M.woodTexture(8, '#5a3b22'), roughness: 0.6 }));
    table.position.y = -0.1;
    scene.add(table);
    drawTVScreen(63.0);
    const tv = M.buildTV(_tvc);
    tv.group.position.set(0.55, 0.96, -1.0);
    tv.group.rotation.y = -0.18;
    scene.add(tv.group);
    const sh1 = T.contactShadow(3.2, 2.4, 0.6);
    sh1.position.set(0.55, 0.002, -1.3);
    scene.add(sh1);
    const ps2 = M.buildPS2();
    ps2.scale.setScalar(0.5);
    ps2.position.set(-0.2, 0.0, 0.75);
    ps2.rotation.y = 0.2;
    scene.add(ps2);
    const sh2 = T.contactShadow(2.0, 1.4, 0.7);
    sh2.position.set(-0.2, 0.002, 0.75);
    scene.add(sh2);
    const curve = new THREE.CatmullRomCurve3([v3(0.2, 0.14, 0.38), v3(0.45, 0.02, 0.05), v3(1.0, 0.02, -0.45), v3(1.45, 0.05, -1.3), v3(1.25, 0.45, -1.95)]);
    scene.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 60, 0.025, 8), new THREE.MeshStandardMaterial({ color: '#111', roughness: 0.5 })));
    T.lights(scene, { key: 1.8, rim: 1.6, keyColor: '#fff0d8', rimColor: '#a9c8ff' });
    return { scene, cam, tv, ps2 };
  });
}
SCENES_DEF('feira', async (ctx, t, lt) => {
  const s = feiraSet();
  F.bg(ctx, t, { top: '#1a1410', bottom: '#060404', glows: [['rgba(255,170,90,1)', W / 2, 800, 800, 0.18]], bokeh: 'rgba(255,200,140,1)', bokehAlpha: 0.6 });
  drawTVScreen(t);
  s.tv.tex.needsUpdate = true;
  T.aim(s.cam, [-0.2 + lt * 0.04, 3.8, 8.0 - lt * 0.07], [0.1, 0.45, -0.1]);
  T.draw3D(ctx, s.scene, s.cam, { bloom: { strength: t > 69.0 ? 0.6 : 0.4 } });
  F.flash(ctx, t, 69.0, 0.4, 0.5);
  titulo(ctx, t, 63.3, 'FEIRA DO ROLO', 'TESTE *NA HORA*', { y: 220, kicker: COR.laranja, accent: COR.laranja });
  ['IMAGEM', 'SOM', 'DISCO', 'CONTROLE'].forEach((nome, i) => {
    F.popPill(ctx, nome, 165 + i * 250, 398, t, 65.55 + i * 0.25, { size: 30, icon: 'checkCircle', iconColor: COR.verde });
  });
  // limpeza: pincel passando no console
  if (t > 67.9 && t < 69.2) {
    const [px, py] = T.toScreen(s.ps2, s.cam, [0, 0.9, 0]);
    const u = prog(t, 67.9, 69.1);
    F.sparkles(ctx, t, 17, { n: 16, x: px - 180, y: py - 120, w: 360, h: 200, color: '#fff6d0' });
    ctx.save();
    ctx.translate(px - 160 + u * 320, py - 40 + Math.sin(u * 20) * 14);
    ctx.rotate(-0.7);
    ctx.fillStyle = '#c98f4a'; F.roundRect(ctx, -12, -90, 24, 110, 8); ctx.fill();
    ctx.fillStyle = '#d6d6d6'; ctx.fillRect(-16, 14, 32, 14);
    ctx.fillStyle = '#2b2b2b'; F.roundRect(ctx, -20, 26, 40, 46, 6); ctx.fill();
    ctx.restore();
  }
  // cartão de baixo: regra do defeito -> conserto
  const c1 = Math.min(clamp((t - 66.6) / 0.35), 1 - clamp((t - 68.9) / 0.25));
  if (c1 > 0) {
    ctx.save(); ctx.globalAlpha = c1;
    F.card(ctx, 70, 1330, 940, 200, { accent: COR.coral });
    ICON.tv(ctx, 160, 1430, 90, COR.coral);
    ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
    ctx.font = F.font(44, 900); ctx.fillStyle = COR.branco; ctx.fillText('SEM SINAL = SÓ COM', 240, 1415);
    ctx.font = F.font(52, 900); ctx.fillStyle = COR.coral; ctx.fillText('PREÇO DE DEFEITO', 240, 1480);
    ctx.restore();
  }
  const c2 = clamp((t - 69.1) / 0.35);
  if (c2 > 0) {
    ctx.save(); ctx.globalAlpha = c2;
    F.card(ctx, 70, 1330, 940, 200, { accent: COR.laranja });
    ctx.fillStyle = COR.laranja; ctx.beginPath(); ctx.arc(160, 1430, 50, 0, 6.283); ctx.fill();
    ICON.wrench(ctx, 160, 1430, 62, '#1a1008');
    ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
    ctx.font = F.font(40, 900); ctx.fillStyle = COR.branco; ctx.fillText('O CONSERTO SAI DA CAIXINHA', 240, 1412);
    ctx.font = F.font(52, 900); ctx.fillStyle = COR.laranja; ctx.fillText('DE REPAROS (R$ 450)', 240, 1478);
    ctx.restore();
  }
  F.popPill(ctx, 'PS5: METAL LÍQUIDO · *SÓ COM TÉCNICO*', W / 2, 1585, t, 69.8, { size: 26, icon: 'warning', iconColor: COR.laranja, accent: COR.laranja });
});

// ================================================================== CENA 8: Mercado Livre e Shopee (celular)
const CHECKS = [[73.9, 'VENDEDOR BEM AVALIADO'], [74.7, 'MODELO NA ETIQUETA (CUH-1xxx…)'], [75.5, 'PAGAMENTO SÓ PELA PLATAFORMA'],
  [76.4, 'GRAVE O VÍDEO ABRINDO A CAIXA'], [77.3, 'FRETE ENTRA NO PREÇO-TETO']];
const _phc = canvas(740, 1600);
function drawPhoneScreen(t, thumbPS4) {
  const x = _phc.getContext('2d');
  const hi = (i) => (t > CHECKS[i][0] && t < CHECKS[i][0] + 1.2 ? 1 - Math.abs((t - CHECKS[i][0] - 0.6) / 0.6) : 0);
  x.fillStyle = '#f4f5f8'; x.fillRect(0, 0, 740, 1600);
  x.fillStyle = '#1d2333'; x.fillRect(0, 0, 740, 170);
  x.fillStyle = '#ffffff'; x.font = F.font(30, 700); x.fillText('9:41', 40, 60);
  x.fillStyle = '#2f3750'; F.roundRect(x, 30, 90, 680, 62, 31); x.fill();
  x.fillStyle = '#aab3c8'; x.font = F.font(28, 600); x.fillText('Buscar produtos…', 80, 132);
  x.fillStyle = '#e3e6ee'; x.fillRect(0, 170, 740, 560);
  if (thumbPS4) x.drawImage(thumbPS4, 110, 190, 520, 520);
  const lab = hi(1);
  x.fillStyle = `rgba(77,163,255,${0.15 + lab * 0.6})`; F.roundRect(x, 40, 660, 300, 50, 12); x.fill();
  x.fillStyle = '#1d2333'; x.font = F.font(26, 800); x.fillText('Modelo CUH-1215A', 58, 694);
  x.fillStyle = '#1b1e27'; x.font = F.font(40, 800); x.fillText('PS4 Fat 500GB', 40, 800);
  x.font = F.font(32, 600); x.fillStyle = '#4b5263'; x.fillText('+ controle e cabos · usado', 40, 850);
  x.fillStyle = '#1b1e27'; x.font = F.font(76, 900); x.fillText('R$ 980', 40, 960);
  const fr = hi(4);
  x.fillStyle = fr > 0 ? `rgba(255,159,67,${0.25 + fr * 0.5})` : 'rgba(0,0,0,0)'; F.roundRect(x, 30, 985, 430, 50, 10); x.fill();
  x.fillStyle = '#2a8a55'; x.font = F.font(30, 800); x.fillText('+ frete R$ 39,90', 44, 1020);
  const rt = hi(0);
  x.fillStyle = `rgba(255,201,74,${0.1 + rt * 0.6})`; F.roundRect(x, 30, 1050, 680, 70, 14); x.fill();
  for (let i = 0; i < 5; i++) ICON.star(x, 64 + i * 46, 1085, 40, '#f5a623');
  x.fillStyle = '#1b1e27'; x.font = F.font(30, 800); x.fillText('4,9 · +2 mil vendas', 300, 1096);
  const pg = hi(2);
  x.fillStyle = `rgba(54,227,154,${0.18 + pg * 0.6})`; F.roundRect(x, 30, 1140, 680, 84, 16); x.fill();
  ICON.shield(x, 80, 1182, 50, '#1e8f55');
  x.fillStyle = '#145c37'; x.font = F.font(32, 800); x.fillText('Pagamento protegido', 120, 1194);
  x.fillStyle = '#3d5afe'; F.roundRect(x, 30, 1260, 680, 110, 22); x.fill();
  x.fillStyle = '#fff'; x.font = F.font(40, 900); x.textAlign = 'center'; x.fillText('Comprar', 370, 1330); x.textAlign = 'left';
  const rec = hi(3);
  if (rec > 0) {
    x.fillStyle = `rgba(255,59,59,${rec})`; x.beginPath(); x.arc(640, 240, 22, 0, 6.283); x.fill();
    x.fillStyle = `rgba(20,20,20,${rec})`; x.font = F.font(30, 900); x.fillText('REC', 560, 251);
  }
}
function phoneSet() {
  return lazy('phone', () => {
    const scene = T.newScene();
    const cam = T.camera(30);
    const ph = M.buildPhone(_phc);
    scene.add(ph.group);
    T.lights(scene, { key: 1.6, rim: 2.2 });
    return { scene, cam, ph };
  });
}
SCENES_DEF('online', async (ctx, t, lt) => {
  const s = phoneSet();
  F.bg(ctx, t, { top: '#0e1230', bottom: '#04050b', glows: [['rgba(110,120,255,1)', W / 2, 760, 700, 0.25], ['rgba(255,159,67,1)', 900, 300, 500, 0.12]] });
  drawPhoneScreen(t, S.thumbs?.ps4);
  s.ph.tex.needsUpdate = true;
  const enter = easeOutCubic(clamp((t - 71.6) / 0.8));
  s.ph.group.position.set(0, 1.05 + (1 - enter) * -2, 0);
  s.ph.group.rotation.set(-0.1 + Math.sin(lt * 0.6) * 0.03, -0.24 + lt * 0.04, 0.03);
  T.aim(s.cam, [0, 1.3, 7.1], [0, 0.8, 0]);
  T.draw3D(ctx, s.scene, s.cam);
  titulo(ctx, t, 71.9, 'MERCADO LIVRE E SHOPEE', 'COMPRA *SEGURA*', { y: 200, gs: 84, accent: COR.verde });
  CHECKS.forEach(([t0, txt], i) => {
    const y = 1292 + i * 66;
    const a = clamp((t - t0) / 0.3);
    if (a <= 0) return;
    ctx.save();
    ctx.globalAlpha = a;
    ctx.translate((1 - easeOutCubic(a)) * -60, 0);
    F.card(ctx, 90, y - 29, 850, 58, { radius: 29, bg: 'rgba(14,18,31,0.9)' });
    ICON.checkCircle(ctx, 128, y, 38 * lerp(1.6, 1, easeOutBack(a, 3)), COR.verde);
    ctx.font = F.font(28, 800);
    ctx.fillStyle = COR.branco;
    ctx.textBaseline = 'middle';
    ctx.fillText(txt, 166, y + 2);
    ctx.restore();
  });
});

// ================================================================== CENA 9: projetos no 99Freelas
function wavesSet() {
  return lazy('waves', () => {
    const scene = T.newScene();
    const cam = T.camera(34);
    const wave = M.buildWave(48, 4.0);
    scene.add(wave.mesh);
    const rs = M.buildRenderShape();
    scene.add(rs.group);
    const clap = M.buildClapper();
    clap.group.scale.setScalar(0.55);
    scene.add(clap.group);
    T.lights(scene, { key: 2.0, rim: 2.6, rimColor: '#c9a6ff' });
    return { scene, cam, wave, rs, clap };
  });
}
const _col = new THREE.Color();
function poseWave(s, t) {
  const sweep = lerp(-2.2, 2.2, easeInOutSine(prog(t, 82.6, 85.0)));
  const r = rng(Math.floor(t * 15));
  s.wave.xs.forEach((x, i) => {
    const clean = x < sweep;
    const u = i / s.wave.n;
    const env = Math.sin(u * Math.PI) * (0.55 + 0.45 * Math.sin(u * 9 + t * 3));
    const hClean = 0.12 + env * 1.5 * (0.7 + 0.3 * Math.sin(t * 7 + i * 0.7));
    const hNoisy = 0.1 + r() * 1.7 * (r() < 0.12 ? 1.4 : 0.6);
    const h = clean ? hClean : hNoisy;
    _p.set(x, 0, 0);
    _q.identity();
    _s.set(1, h, 1);
    s.wave.mesh.setMatrixAt(i, _m4.compose(_p, _q, _s));
    if (clean) _col.setHSL(0.72 - u * 0.22, 0.9, 0.62);
    else _col.setHSL(0.02 + r() * 0.05, 0.85, 0.5 + r() * 0.1);
    s.wave.mesh.setColorAt(i, _col);
  });
  s.wave.mesh.instanceMatrix.needsUpdate = true;
  s.wave.mesh.instanceColor.needsUpdate = true;
  return sweep;
}
function tiles(ctx, t) {
  const cols = 4, rows = 5, tw = 200, th = 118, gx = 22, gy = 20;
  const x0 = (W - (cols * tw + (cols - 1) * gx)) / 2, y0 = 520;
  for (let i = 0; i < 20; i++) {
    const c = i % cols, r = Math.floor(i / cols);
    const x = x0 + c * (tw + gx), y = y0 + r * (th + gy);
    const a = clamp((t - 90.3 - i * 0.04) / 0.3);
    if (a <= 0) continue;
    const first = i < 2;
    const lit = first && t > 91.0;
    const later = !first && t > 94.2;
    ctx.save();
    ctx.globalAlpha = a * (later ? 0.42 : 1);
    ctx.translate(x + tw / 2, y + th / 2);
    const sc = lerp(0.6, 1, easeOutBack(a, 2)) * (lit ? 1 + 0.05 * Math.sin(t * 5) : 1);
    ctx.scale(sc, sc);
    if (lit) { ctx.shadowColor = COR.ouro; ctx.shadowBlur = 40; }
    ctx.fillStyle = lit ? '#2a2108' : '#121625';
    F.roundRect(ctx, -tw / 2, -th / 2, tw, th, 18);
    ctx.fill();
    ctx.shadowColor = 'transparent';
    ctx.lineWidth = 3;
    ctx.strokeStyle = lit ? COR.ouro : 'rgba(255,255,255,0.14)';
    ctx.stroke();
    if (lit && S.thumbs?.knot) ctx.drawImage(S.thumbs.knot, -50, -54, 100, 100);
    else ICON.film(ctx, 0, -6, 52, 'rgba(255,255,255,0.35)');
    ctx.font = F.font(26, 900);
    ctx.fillStyle = lit ? COR.ouro : COR.cinza;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'alphabetic';
    ctx.fillText(String(i + 1).padStart(2, '0'), -tw / 2 + 14, -th / 2 + 32);
    if (lit) { ctx.textAlign = 'right'; ctx.font = F.font(22, 900); ctx.fillText('2027', tw / 2 - 12, th / 2 - 12); }
    ctx.restore();
    if (later) {
      ctx.save();
      ctx.globalAlpha = clamp((t - 94.2 - i * 0.02) / 0.25);
      ctx.font = F.font(22, 900);
      ctx.fillStyle = '#cfd5e4';
      ctx.textAlign = 'center';
      ctx.fillText('DEPOIS', x + tw / 2, y + th - 14);
      ctx.restore();
    }
  }
}
SCENES_DEF('projetos', async (ctx, t, lt) => {
  const s = wavesSet();
  F.bg(ctx, t, { top: '#140c26', bottom: '#04030a', glows: [['rgba(167,123,255,1)', W / 2, 820, 760, 0.25]], bokeh: 'rgba(200,170,255,1)', bokehAlpha: 0.6 });
  F.line(ctx, 'SONHO Nº 2 · 99FREELAS', W / 2, 210, t, 79.4, { size: 44, weight: 800, color: COR.roxo, tracking: 5 });
  F.line(ctx, 'AS *TRILHAS*', W / 2, 314, t, 79.52, { size: 90, accent: COR.roxo, out: 85.6 });
  F.line(ctx, 'AS *20 VINHETAS*', W / 2, 314, t, 86.0, { size: 90, accent: COR.roxo });
  // A: onda sonora (restauração)
  if (t < 86.3) {
    const sweep = poseWave(s, t);
    s.wave.mesh.visible = true; s.rs.group.visible = false; s.clap.group.visible = false;
    const ap = easeOutCubic(clamp((t - 80.6) / 0.8)) * (1 - clamp((t - 85.9) / 0.35));
    s.wave.mesh.scale.set(1, ap, 1);
    s.wave.mesh.visible = ap > 0.01;
    T.aim(s.cam, [0, 0.4, 15 - lt * 0.08], [0, -0.3, 0]);
    T.draw3D(ctx, s.scene, s.cam, { bloom: { strength: 0.8 } });
    if (t > 82.5 && t < 85.2) {
      const [bx] = T.pointToScreen(v3(sweep, 0, 0), s.cam);
      F.glowLine(ctx, [[bx, 690], [bx, 1110]], '#e9f6ff', 5, 40);
    }
    F.line(ctx, 'PREVISÃO VANGUARDA', W / 2, 470, t, 81.9, { size: 52, out: 85.6 });
    F.popPill(ctx, '2004', W / 2 - 100, 545, t, 82.2, { size: 32, border: COR.roxo, out: 85.65 });
    F.popPill(ctx, '2013', W / 2 + 100, 545, t, 82.4, { size: 32, border: COR.roxo, out: 85.7 });
    F.popPill(ctx, 'ANTES: CHIADO E ESTALOS', W / 2, 1250, t, 82.0, { size: 30, icon: 'warning', iconColor: COR.coral, out: 84.4 });
    F.popPill(ctx, 'DEPOIS: *LIMPO*', W / 2, 1250, t, 84.5, { size: 30, icon: 'check', iconColor: COR.verde, accent: COR.verde, out: 85.7 });
    F.popPill(ctx, 'RESTAURAÇÃO · *ATÉ R$ 500*', W / 2, 1360, t, 83.0, { size: 38, accent: COR.ouro, border: 'rgba(167,123,255,0.6)', out: 85.7 });
    return;
  }
  // B: forma 3D (wireframe -> render) e claquete
  if (t < 90.3) {
    s.wave.mesh.visible = false; s.rs.group.visible = true; s.clap.group.visible = true;
    // a linha de "render" desce: acima dela a forma já sai renderizada, abaixo ainda é wireframe
    const k = easeInOutCubic(prog(t, 86.6, 88.8));
    const cut = lerp(1.15, -0.75, k);
    s.rs.planeA.normal.set(0, 1, 0);
    s.rs.planeA.constant = -cut;
    s.rs.planeB.normal.set(0, -1, 0);
    s.rs.planeB.constant = cut;
    s.rs.group.rotation.set(0.3 + t * 0.25, t * 0.5, 0);
    s.rs.group.position.set(0, 0.2, 0);
    s.rs.group.scale.setScalar(0.55);
    const cp = easeOutCubic(clamp((t - 88.6) / 0.5));
    s.clap.group.visible = cp > 0;
    s.clap.group.position.set(0.36, -0.25 + (1 - cp) * -1.8, 1.4);
    s.clap.group.rotation.set(-0.05, -0.3, 0.06);
    const close = clamp((t - 89.6) / 0.12);
    s.clap.hinge.rotation.z = lerp(0.55, 0, easeInQuad(close));
    T.aim(s.cam, [0, 0.4, 7.2], [0, 0.15, 0]);
    T.draw3D(ctx, s.scene, s.cam, { bloom: { strength: 0.6 } });
    if (k > 0 && k < 1) {
      const [, sy] = T.pointToScreen(v3(0, cut, 0), s.cam);
      F.glowLine(ctx, [[120, sy], [960, sy]], '#bfe9ff', 4, 34);
    }
    F.popPill(ctx, 'DVD DO MONTEIRO LOBATO', W / 2, 470, t, 86.3, { size: 32, icon: 'film', iconColor: COR.roxo });
    F.popPill(ctx, 'ANIMAÇÃO 3D + *TRILHA RECRIADA*', W / 2, 1480, t, 87.0, { size: 34, accent: COR.roxo });
    return;
  }
  // C: as 20 vinhetas, em fases
  tiles(ctx, t);
  F.popPill(ctx, 'DVD DO MONTEIRO LOBATO', W / 2, 455, t, 90.3, { size: 30, icon: 'film', iconColor: COR.roxo });
  F.line(ctx, '2027: A BASE 3D + AS *2 PRIMEIRAS*', W / 2, 1290, t, 90.7, { size: 46 });
  F.popPill(ctx, 'ATÉ *R$ 1.400*', W / 2, 1370, t, 91.3, { size: 38, accent: COR.ouro, border: 'rgba(255,201,74,0.5)' });
  F.line(ctx, 'AS OUTRAS 18: *UMA DE CADA VEZ*', W / 2, 1475, t, 94.2, { size: 42, accent: COR.roxo });
  F.line(ctx, 'com a base pronta, cada uma sai mais barata', W / 2, 1530, t, 94.5, { size: 28, weight: 600, color: COR.cinza });
});

// ================================================================== CENA 10: linha do tempo 2027
const MESES = [
  ['JAN', 'DIVIDE NAS 4 CAIXINHAS', 'split', COR.ouro, 8750],
  ['FEV', 'PS1 · FEIRA DO ROLO', 'ps1', COR.azul, 8300],
  ['MAR', 'PS2 FAT · FEIRA DO ROLO', 'ps2', COR.azul, 7650],
  ['ABR', 'TRILHAS DA PREVISÃO', 'music', COR.roxo, 7150],
  ['MAI', 'PS3 FAT', 'ps3', COR.azul, 6350],
  ['JUN', 'BASE 3D + VINHETA 1', 'film', COR.roxo, 5650],
  ['JUL', 'VINHETA 2', 'film', COR.roxo, 4950],
  ['AGO', 'SEM COMPRAS · MANUTENÇÃO', 'wrench', COR.laranja, 4950],
  ['SET', 'PS4 FAT', 'ps4', COR.azul, 3850],
  ['OUT', 'SEM COMPRAS · O DINHEIRO RENDE', 'plus', COR.verde, 3850],
  ['NOV', 'PS5 FAT · BLACK FRIDAY', 'ps5', COR.azul, 1000],
  ['DEZ', 'COLEÇÃO COMPLETA', 'check', COR.verde, 1000],
];
SCENES_DEF('linha', async (ctx, t) => {
  F.bg(ctx, t, { top: '#0a1022', bottom: '#030409', glows: [['rgba(77,163,255,1)', 300, 900, 700, 0.14]] });
  titulo(ctx, t, 97.5, 'LINHA DO TEMPO · 2027', 'UMA COMPRA *POR MÊS*', { y: 190, gs: 76 });
  const head = (t - 98.0) / 0.5; // mês atual (0..11)
  const dim = 1 - 0.75 * easeInOutCubic(prog(t, 104.6, 105.2));
  const y0 = 400, dy = 90, lx = 230;
  ctx.save();
  ctx.globalAlpha = dim;
  ctx.strokeStyle = 'rgba(255,255,255,0.12)';
  ctx.lineWidth = 6;
  ctx.beginPath(); ctx.moveTo(lx, y0); ctx.lineTo(lx, y0 + 11 * dy); ctx.stroke();
  const hp = clamp(head / 11) * 11 * dy;
  if (head > 0) F.glowLine(ctx, [[lx, y0], [lx, y0 + Math.min(hp, 11 * dy)]], COR.ouro, 6, 20);
  MESES.forEach(([mes, txt, ic, cor], i) => {
    const y = y0 + i * dy;
    const a = clamp((t - 97.6 - i * 0.03) / 0.3);
    const on = clamp((head - i) * 3 + 1);
    ctx.globalAlpha = dim * a * (0.45 + 0.55 * on);
    ctx.font = F.font(34, 900);
    ctx.fillStyle = on > 0.5 ? COR.branco : COR.cinza;
    ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    ctx.fillText(mes, lx - 40, y + 2);
    ctx.fillStyle = on > 0.5 ? cor : '#1a2032';
    ctx.beginPath(); ctx.arc(lx, y, 14 + on * 6 * (1 - clamp((head - i - 0.6) * 2)), 0, 6.283); ctx.fill();
    const th = S.thumbs?.[ic];
    ctx.fillStyle = on > 0.5 ? 'rgba(255,255,255,0.13)' : 'rgba(255,255,255,0.05)';
    F.roundRect(ctx, lx + 38, y - 38, 80, 76, 16);
    ctx.fill();
    if (th) ctx.drawImage(th, lx + 40, y - 38, 76, 76);
    else if (ICON[ic]) ICON[ic](ctx, lx + 78, y, 46, cor);
    else if (ic === 'split') ICON.coin(ctx, lx + 78, y, 52, COR.ouro);
    ctx.font = F.font(32, 800);
    ctx.fillStyle = on > 0.5 ? COR.branco : COR.cinza;
    ctx.textAlign = 'left';
    ctx.fillText(txt, lx + 135, y + 2);
  });
  ctx.restore();
  // saldo nas caixinhas
  const mi = Math.max(0, Math.min(11, Math.floor(head)));
  const sv = t < 98.0 ? 8750 : MESES[mi][4];
  ctx.save();
  ctx.globalAlpha = clamp((t - 98) / 0.3) * dim;
  F.card(ctx, 240, 1450, 600, 110, { radius: 55 });
  ctx.font = F.font(26, 800); ctx.fillStyle = COR.cinza; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  ctx.fillText('NAS CAIXINHAS', 290, 1505);
  F.money(ctx, sv, 790, 1522, { size: 52, align: 'right', color: sv <= 1000 ? COR.verde : COR.branco });
  ctx.restore();
  // dezembro: o resumo
  const R = [[106.3, 'COLEÇÃO COMPLETA', COR.azul], [107.4, 'TRILHAS RESTAURADAS', COR.roxo], [108.6, 'AS 2 PRIMEIRAS VINHETAS', COR.roxo], [110.24, 'RESERVA INTACTA: R$ 1.000', COR.verde]];
  if (t > 104.6) {
    const a = easeOutCubic(clamp((t - 104.6) / 0.5));
    ctx.save();
    ctx.globalAlpha = a;
    F.card(ctx, 90, 560, 900, 720, { border: 'rgba(255,201,74,0.4)' });
    ctx.restore();
    F.line(ctx, 'DEZEMBRO DE *2027*', W / 2, 680, t, 104.7, { size: 64 });
    R.forEach(([t0, txt, cor], i) => {
      const y = 800 + i * 115;
      const p = clamp((t - t0) / 0.3);
      if (p <= 0) return;
      ctx.save();
      ctx.globalAlpha = p;
      ICON.checkCircle(ctx, 200, y, 64 * lerp(1.5, 1, easeOutBack(p, 3)), cor);
      ctx.font = F.font(i === 3 ? 44 : 40, 900);
      ctx.fillStyle = i === 3 ? COR.verde : COR.branco;
      ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      ctx.fillText(txt, 260, y + 2);
      ctx.restore();
    });
  }
});

// ================================================================== CENA 11: regras de ouro (cartões na mesa)
const REGRAS = [
  ['PREÇO-TETO', 'Passou do teto? Não compra.', 'card', COR.ouro],
  ['ESPERE 72 HORAS', '"Oferta imperdível" espera 3 dias.', 'clock', COR.ciano],
  ['1 COMPRA POR MÊS', 'Sem pressa: uma de cada vez.', 'calendar', COR.azul],
  ['RESERVA NÃO SE TOCA', 'Só para emergência de verdade.', 'lock', COR.verde],
  ['ANOTE TUDO', 'Data, item, valor e caixinha.', 'pencil', COR.roxo],
];
const DROP = [113.1, 114.2, 116.4, 117.95, 119.65];
function cardsSet() {
  return lazy('cards', () => {
    const scene = T.newScene('room');
    const cam = T.camera(40);
    const table = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.MeshStandardMaterial({ map: M.woodTexture(13, '#1c120c'), roughness: 0.65, envMapIntensity: 0.4 }));
    table.material.map.wrapS = table.material.map.wrapT = THREE.RepeatWrapping;
    table.material.map.repeat.set(3, 3);
    table.rotation.x = -Math.PI / 2;
    scene.add(table);
    const cards = REGRAS.map(([tit, sub, ic, cor], i) => {
      const card = M.buildRuleCard((x, w, h) => {
        x.fillStyle = '#f5f1e8'; x.fillRect(0, 0, w, h);
        x.fillStyle = cor; x.fillRect(0, 0, 26, h);
        x.fillStyle = '#16181f'; x.beginPath(); x.arc(150, h / 2, 92, 0, 6.283); x.fill();
        x.fillStyle = cor; x.font = F.font(110, 900); x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(String(i + 1), 150, h / 2 + 6);
        ICON[ic](x, 1335, h / 2, 120, '#20242e');
        // texto ajustado à largura útil do cartão (de 290 a 1240)
        const fit = (txt, size, weight) => { let s = size; do { x.font = F.font(s, weight); s -= 2; } while (x.measureText(txt).width > 940 && s > 30); };
        x.textAlign = 'left'; x.textBaseline = 'alphabetic'; x.fillStyle = '#16181f'; fit(tit, 96, 900); x.fillText(tit, 290, 175);
        x.fillStyle = '#5b6070'; fit(sub, 58, 700); x.fillText(sub, 292, 285);
      });
      const sh = T.contactShadow(4.4, 1.6, 0.55);
      scene.add(card, sh);
      return { card, sh, r: rng(50 + i)() };
    });
    T.lights(scene, { key: 1.8, rim: 1.2, keyColor: '#fff3e2' });
    return { scene, cam, cards };
  });
}
SCENES_DEF('regras', async (ctx, t, lt) => {
  const s = cardsSet();
  F.bg(ctx, t, { top: '#120d0a', bottom: '#040302', bokeh: false });
  s.cards.forEach((c, i) => {
    const z = -2.25 + i * 1.12;
    const p = (t - DROP[i]) / 0.38;
    c.card.visible = p > 0;
    c.sh.visible = p > 0;
    const e = clamp(p);
    const y = p < 1 ? 0.03 + (1 - easeInQuad(e)) * 3.2 : 0.03 + (p < 1.4 ? Math.sin((p - 1) / 0.4 * Math.PI) * 0.04 : 0);
    c.card.position.set((c.r - 0.5) * 0.25, y, z + (1 - e) * 0.6);
    c.card.rotation.set((1 - e) * -0.6, (c.r - 0.5) * 0.08 + (1 - e) * 0.5, (1 - e) * 0.3);
    c.sh.position.set(c.card.position.x, 0.004, z);
    c.sh.material.opacity = 0.55 * e;
  });
  T.aim(s.cam, [0, 12.5 - lt * 0.06, 1.7], [0, 0, 0.05]);
  T.draw3D(ctx, s.scene, s.cam);
  titulo(ctx, t, 112.0, 'CONTRA A COMPRA POR IMPULSO', 'AS *REGRAS DE OURO*', { y: 170, gs: 78, ps: 36 });
});

// ================================================================== miniaturas (renderizadas do 3D)
function thumb(obj, camPos, target, size = 256, env = 'studio') {
  const scene = T.newScene(env);
  scene.add(obj);
  T.lights(scene, { key: 2.2, rim: 2.4 });
  const cam = T.camera(30);
  T.aim(cam, camPos, target);
  T.renderer.render(scene, cam);
  const c = canvas(size, size);
  c.getContext('2d').drawImage(T.renderer.domElement, 0, (H - W) / 2, W, W, 0, 0, size, size);
  return c;
}
export async function prewarm() {
  const sets = [coinsSet(), calendarSet(), jarsSet(), carouselSet(), feiraSet(), phoneSet(), wavesSet(), cardsSet()];
  S.thumbs = {};
  const views = { ps1: [[2.6, 4.2, 9.2], [0, 0.3, 0]], ps2: [[2.8, 4.4, 9.8], [0, 0.35, 0]], ps3: [[3.0, 4.6, 10.2], [0, 0.45, 0]],
    ps4: [[2.8, 4.2, 9.6], [0, 0.3, 0]], ps5: [[4.2, 5.6, 14.5], [0, 1.95, 0]] };
  M.CONSOLES.forEach((c) => { const [p, tg] = views[c.id]; S.thumbs[c.id] = thumb(c.build(), p, tg, 256); });
  S.thumbs.ps4big = S.thumbs.ps4;
  const knot = M.buildRenderShape();
  knot.planeA.constant = 100;
  knot.planeB.constant = -100;
  S.thumbs.knot = thumb(knot.group, [0, 0, 6.8], [0, 0, 0], 200);
  for (const s of sets) T.renderer.compile(s.scene, s.cam);
}
