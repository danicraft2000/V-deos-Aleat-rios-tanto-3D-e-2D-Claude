// As cenas do vídeo. Cada cena desenha fundo 2D, peças 3D e textos, sincronizada com timeline.json
// (ev = momentos visuais; fa/fe = início/fim de cada fala da narração).
import * as T from './three3d.js';
import { THREE } from './three3d.js';
import * as M from './models.js';
import * as F from './fx.js';
import { W, H, clamp, lerp, smooth, easeOutCubic, easeInCubic, easeInOutCubic, easeOutBack, easeOutExpo, rng } from './util.js';

let TL, ev;
const fa = (id) => TL.falas[id].t;
const fe = (id) => TL.falas[id].t + TL.falas[id].d;
const K = (t, a, b, e = smooth) => e(clamp((t - a) / (b - a)));
/** Envelope de visibilidade: entra em a, sai em b. */
const vis = (t, a, b, fi = 0.3, fo = 0.3) => clamp((t - a) / fi) * (1 - clamp((t - b) / fo));
const C = {};
const cen = (id) => TL.cenas.find((c) => c.id === id);

// ------------------------------------------------------------------ apoio
function stage(build, o = {}) {
  const s = T.newScene(o.env ?? 1);
  const L = T.studioLights(s, o);
  const ped = M.buildPedestal(o.pedR ?? 2.3, o.aro ?? 0x3d7bff);
  s.add(ped);
  const obj = build();
  s.add(obj);
  return { s, L, ped, obj, cam: T.camera(o.fov ?? 30) };
}
function offset(cam, dx = 0, dy = 0) {
  if (!dx && !dy) { if (cam.view) cam.clearViewOffset(); return; }
  cam.setViewOffset(W, H, dx, dy, W, H);
}
function render(ctx, st, exposure = 1, bloom = 0.35) {
  T.draw3D(ctx, st.s, st.cam, exposure);
  if (bloom > 0) F.bloom(ctx, T.renderer.domElement, bloom);
}
/** Etiqueta de data (Orbitron, borda colorida). */
function datePill(ctx, t, at, out, str, x, y, cor, o = {}) {
  F.pillAnim(ctx, t, at, out, str, x, y, { size: o.size ?? 34, fam: 'Orbitron', weight: 700, border: cor, align: o.align ?? 'left', from: o.from ?? -60, fromY: 0 });
}
function info(ctx, t, at, out, str, x, y, o = {}) {
  F.pillAnim(ctx, t, at, out, str, x, y, { size: o.size ?? 32, align: o.align ?? 'left', from: o.from ?? -50, fromY: 0, bg: o.bg, color: o.color, border: o.border, icon: o.icon });
}
/** Nome do console + ano, à direita ou à esquerda. */
function consoleTitle(ctx, t, at, out, nome, ano, cor, x = 1080, y = 250, align = 'left') {
  F.title(ctx, t, { at, out, x, y, align, anim: 'rise', stagger: 0.12, lines: [
    { t: nome, size: 96, fill: '#ffffff' },
    { t: ano, size: 78, fam: 'Orbitron', weight: 900, fill: cor, glow: cor, depth: 4 },
  ] });
}
function ease01(t, a, b) { return easeInOutCubic(clamp((t - a) / (b - a))); }
const v3 = (x, y, z) => new THREE.Vector3(x, y, z);

// ------------------------------------------------------------------ prateleira de jogos (só nomes)
function makeShelf(titulos, plat, o = {}) {
  const s = T.newScene(0.9);
  T.studioLights(s, { rim: o.rim ?? 0x4f7bff, key: 2.0 });
  const cases = titulos.map((tt, i) => {
    const c = M.buildCase(tt, plat, i + (o.seed ?? 0));
    c.position.x = i * 1.8;
    s.add(c);
    return c;
  });
  return { s, cases, cam: T.camera(30), n: titulos.length };
}
function drawShelf(ctx, sh, t, t0, t1, o = {}) {
  const span = (sh.n - 1) * 1.8;
  const p = ease01(t, t0, t1 + 0.4);
  const camX = lerp(-0.6, span + 0.6, p);
  sh.cases.forEach((c, i) => {
    const ti = t0 + (t1 - t0) * (i * 1.8 / Math.max(1, span)) * 0.78 - 0.25;
    const q = clamp((t - ti) / 0.5);
    const e = easeOutBack(q, 1.4);
    const [w, h] = c.userData.size;
    c.position.y = lerp(-2.6, h / 2 + 0.1, easeOutCubic(q));
    c.rotation.y = lerp(1.3, -0.22 + (c.position.x - camX) * 0.06, e) + Math.sin(t * 0.9 + i) * 0.03;
    c.rotation.x = lerp(0.5, -0.05, e);
    c.scale.setScalar(Math.max(0.001, lerp(0.7, 1, e)));
    c.visible = q > 0;
    if (o.destaque === i) {
      const k2 = clamp((t - o.destaqueEm) / 0.4);
      c.position.y += easeOutBack(k2) * 0.22;
      c.scale.multiplyScalar(1 + 0.08 * easeOutBack(k2));
    }
  });
  T.orbit(sh.cam, v3(camX, 0.95, 0), 6.3, -0.12, 0.06);
  offset(sh.cam, 0, -10);
  T.draw3D(ctx, sh.s, sh.cam, o.exposure ?? 1.0);
  F.bloom(ctx, T.renderer.domElement, 0.2);
}

// ------------------------------------------------------------------ ano no canto
const ANOS = [];
function anoEm(t) {
  let ano = null, t0 = -9;
  for (const [ti, a] of ANOS) if (t >= ti) { ano = a; t0 = ti; }
  return [ano, t0];
}
function hudAno(ctx, t) {
  const [ano, t0] = anoEm(t);
  if (ano == null) return;
  const idx = ANOS.findIndex(([ti]) => ti === t0);
  const prev = idx > 0 ? ANOS[idx - 1][1] : null;
  const p = easeOutCubic(clamp((t - t0) / 0.7));
  const shown = prev && p < 1 ? Math.round(lerp(prev, ano, p)) : ano;
  const a = clamp((t - TL.cenas[1].ini + 0.3) / 0.6) * (1 - clamp((t - (TL.duracao - 1.4)) / 0.6));
  if (a <= 0) return;
  ctx.save();
  ctx.globalAlpha = a * 0.92;
  ctx.font = F.font(46, 900, 'Orbitron');
  ctx.textAlign = 'right';
  ctx.textBaseline = 'middle';
  ctx.shadowColor = 'rgba(0,0,0,0.6)';
  ctx.shadowBlur = 16;
  ctx.fillStyle = '#ffffff';
  ctx.fillText(String(shown), W - 64, 70);
  ctx.shadowColor = 'transparent';
  ctx.fillStyle = 'rgba(255,255,255,0.75)';
  ctx.fillRect(W - 64 - 150, 102, 150, 3);
  M.SIMB.forEach((k, i) => F.drawSymbol(ctx, k, W - 64 - 150 + 12 + i * 22, 122, 8, F.SIMB_HEX[k], 3));
  ctx.restore();
}

// =================================================================== GANCHO
function initGancho() {
  const s = T.newScene(0.9);
  T.studioLights(s, { rim: 0x6f8bff, key: 2.4, amb: 0.3 });
  const disco = M.buildDisc('cd', 0.95);
  s.add(disco);
  const simb = {};
  for (const k of M.SIMB) { simb[k] = M.buildSymbol(k, 0.42, 0.2, { emissive: 0.35 }); s.add(simb[k]); }
  C.gancho = { s, disco, simb, cam: T.camera(32) };
}
const DIAMANTE = { tri: [0, 1.55], bola: [1.55, 0], xis: [0, -1.55], quad: [-1.55, 0] };
function gancho(ctx, t) {
  const g = C.gancho;
  F.gradientBg(ctx, '#121a33', '#000000', W / 2, H * 0.42, W * 0.6);
  F.beams(ctx, t, { n: 4, seed: 9, alpha: 0.6 * K(t, 0.5, 2.5) });
  F.particles(ctx, t, 11, { n: 40, alpha: 0.4 });
  // disco caindo
  const pq = K(t, ev.disco_cai, ev.disco_pousa, (x) => 1 - Math.pow(1 - x, 2.2));
  g.disco.position.set(0, lerp(4.2, 0, pq), 0);
  g.disco.rotation.set(lerp(-0.9, 0, pq) + Math.sin(t * 1.3) * 0.04 * (1 - pq), Math.PI + (1 - pq) * 9 + 0.35 * Math.sin(t * 0.7) * pq, lerp(0.6, 0, pq));
  // símbolos caem e formam o losango
  for (const k of M.SIMB) {
    const sm = g.simb[k];
    const tk = ev['simb_' + k];
    const q = clamp((t - tk) / 0.55);
    const [x, y] = DIAMANTE[k];
    sm.visible = t > tk - 0.6;
    sm.position.set(x, y + (1 - easeOutBack(q, 2.0)) * 5, 0.2);
    sm.rotation.set(0, (1 - easeOutCubic(q)) * 4 + Math.sin(t * 1.2 + x) * 0.15, (1 - q) * 1.5);
  }
  // câmera: perto do disco, depois recua para o título
  const rec = K(t, ev.titulo - 0.2, ev.titulo + 1.6, easeInOutCubic);
  const alvo = v3(0, lerp(lerp(2.0, 0, pq), 0, rec), 0);
  T.orbit(g.cam, alvo, lerp(lerp(4.5, 6.5, K(t, ev.disco_pousa, ev.simb_quad + 0.6)), 11.5, rec), Math.sin(t * 0.3) * 0.12, 0.05);
  offset(g.cam, 0, lerp(0, 230, rec));
  T.draw3D(ctx, g.s, g.cam, 1.0);
  F.bloom(ctx, T.renderer.domElement, 0.45);
  // textos
  F.title(ctx, t, { at: fa('g1'), out: fe('g2') + 0.6, y: H * 0.8, anim: 'rise', lines: [{ t: 'TUDO COMEÇOU COM UM “NÃO”…', size: 64 }] });
  F.title(ctx, t, { at: fa('g2') + 0.3, out: fe('g2') + 0.6, y: H * 0.8 + 82, anim: 'rise', lines: [{ t: '…E MUDOU OS VIDEOGAMES PRA SEMPRE', size: 44, fill: '#9fb6ff', weight: 800 }] });
  F.flash(ctx, t, ev.titulo, 0.6, 0.85);
  F.title(ctx, t, { at: ev.titulo + 0.15, y: H * 0.63, anim: 'pop', stagger: 0.12, lines: [
    { t: 'A HISTÓRIA DO', size: 52, fill: '#c9d4ff', weight: 800, tracking: 8 },
    { t: 'PLAYSTATION', size: 170, fill: '#ffffff', tracking: 6 },
  ] });
  if (t > ev.titulo + 0.6) {
    ctx.save();
    ctx.globalAlpha = K(t, ev.titulo + 0.6, ev.titulo + 1.0);
    F.pill(ctx, '1994  –  2026', W / 2, H * 0.63 + 290, { size: 40, fam: 'Orbitron', weight: 700, border: '#5b8cff' });
    ctx.restore();
  }
}

// =================================================================== ORIGEM
function initOrigem() {
  const chip = T.newScene(1);
  T.studioLights(chip, { rim: 0x2ee6a8, key: 2.2 });
  const placa = M.buildChip();
  chip.add(placa);
  const p = stage(M.buildPrototipo, { aro: 0xffffff, rim: 0x8fb0ff, pedR: 2.1, env: 0.5, key: 1.15 });
  // estilhaços
  const cacos = new THREE.Group();
  const r = rng(77);
  const cm = new THREE.MeshPhysicalMaterial({ color: 0xc8c8cc, roughness: 0.5, transparent: true, flatShading: true });
  for (let i = 0; i < 70; i++) {
    const m = new THREE.Mesh(new THREE.TetrahedronGeometry(0.06 + r() * 0.14), cm);
    m.userData.v = [(r() - 0.5) * 7, r() * 5 + 1, (r() - 0.5) * 7];
    m.userData.w = [r() * 8, r() * 8, r() * 8];
    m.userData.p0 = [(r() - 0.5) * 2.2, 0.1 + r() * 0.5, (r() - 0.5) * 1.6];
    cacos.add(m);
  }
  p.s.add(cacos);
  p.cacos = cacos;
  p.partes0 = p.obj.userData.parts.map((m) => m.position.clone());
  const pr = rng(5);
  p.partesV = p.obj.userData.parts.map(() => [(pr() - 0.5) * 6, pr() * 4 + 1, (pr() - 0.5) * 6, (pr() - 0.5) * 6]);
  C.origem = { chip, placa, cchip: T.camera(30), p };
}
function origem(ctx, t) {
  const o = C.origem, c = cen('origem');
  F.blueprint(ctx, t);
  F.gradientBg(ctx, 'rgba(40,90,180,0.25)', 'rgba(0,0,0,0.75)', W * 0.4, H * 0.5, W * 0.7);
  const tChipFim = ev.prototipo;
  if (t < tChipFim + 0.5) {
    const sai = K(t, tChipFim - 0.2, tChipFim + 0.4);
    const ch = o.placa.userData.chip;
    ch.position.y = 0.06 + K(t, ev.chip, ev.chip + 1.2, easeOutCubic) * 0.35 + Math.sin(t * 1.5) * 0.03 + sai * 2;
    ch.rotation.y = (t - c.ini) * 0.15;
    T.orbit(o.cchip, v3(0, 0.2, 0), lerp(5.2, 4.2, K(t, c.ini, tChipFim)), 0.5 + (t - c.ini) * 0.06, lerp(1.2, 0.62, K(t, c.ini, c.ini + 3, easeOutCubic)));
    offset(o.cchip, 430, 0);
    ctx.save();
    ctx.globalAlpha = 1 - sai;
    T.draw3D(ctx, o.chip, o.cchip, 1.0);
    F.bloom(ctx, T.renderer.domElement, 0.25);
    ctx.restore();
    F.title(ctx, t, { at: fa('o1') + 0.9, out: tChipFim - 0.3, x: 1080, y: 330, align: 'left', lines: [
      { t: 'KEN KUTARAGI', size: 92 },
    ] });
    info(ctx, t, fa('o1') + 1.4, tChipFim - 0.3, 'ENGENHEIRO DA SONY', 1085, 470, { size: 34, border: '#2ee6a8' });
    info(ctx, t, fa('o1') + 3.0, tChipFim - 0.3, 'CRIA O CHIP DE SOM DO SUPER NINTENDO', 1085, 560, { size: 30 });
  }
  if (t > tChipFim - 0.3) {
    const p = o.p, obj = p.obj;
    const ent = K(t, tChipFim - 0.3, tChipFim + 0.5, (x) => easeOutBack(x, 1.6));
    obj.scale.setScalar(Math.max(0.001, ent));
    // bandeja e CD
    const tc = ev.cd_entra;
    const abre = K(t, tc - 0.5, tc, easeOutCubic) * (1 - K(t, tc + 0.9, tc + 1.4, easeInOutCubic));
    obj.userData.bandeja.position.z = 0.35 + abre * 0.9;
    obj.userData.cd.position.set(0.45, 0.375 + (1 - K(t, tc, tc + 0.6, easeOutCubic)) * 1.6, 0.35 + abre * 0.9);
    obj.userData.cd.rotation.z = t * 3;
    obj.userData.cd.visible = t > tc - 0.2;
    // racha e explode
    const tr = ev.racha, tx = ev.explode;
    const tremor = t > tr && t < tx ? Math.sin(t * 70) * 0.03 * K(t, tr, tx) : 0;
    obj.position.x = tremor;
    const ex = clamp((t - tx) / 2.5);
    obj.userData.parts.forEach((m, i) => {
      const v = p.partesV[i], p0 = p.partes0[i];
      const tt = t - tx;
      if (tt > 0) {
        m.position.set(p0.x + v[0] * tt * 0.6, p0.y + v[1] * tt * 0.6 - 2.2 * tt * tt * 0.6, p0.z + v[2] * tt * 0.6);
        m.rotation.set(v[3] * tt, v[0] * tt * 0.5, v[2] * tt * 0.4);
      } else { m.position.copy(p0); m.rotation.set(0, 0, 0); }
    });
    T.setOpacity(obj, 1 - K(t, tx + 0.3, tx + 1.4));
    p.cacos.visible = t > tx;
    p.cacos.children.forEach((m) => {
      const tt = Math.max(0, t - tx), [vx, vy, vz] = m.userData.v, [a, b, cc] = m.userData.w, [x0, y0, z0] = m.userData.p0;
      const dr = 1 / (1 + tt * 0.9);
      m.position.set(x0 + vx * tt * dr, y0 + vy * tt * dr * 0.8 + Math.sin(tt + x0) * 0.1, z0 + vz * tt * dr);
      m.rotation.set(a * tt * dr, b * tt * dr, cc * tt * dr);
    });
    p.cacos.children[0].material.opacity = 1 - K(t, tx + 2.5, tx + 4.5);
    // luzes: holofote da CES, depois vermelho
    const ces = K(t, ev.ces, ev.ces + 0.5), red = K(t, ev.dia_seguinte, ev.dia_seguinte + 0.6);
    p.L.rim1.color.setRGB(lerp(0.56, 1, red), lerp(0.7, 0.1, red), lerp(1, 0.12, red));
    p.L.rim2.color.copy(p.L.rim1.color);
    p.L.rim1.intensity = 40 + ces * 40;
    p.ped.userData.aro.material.color.setRGB(lerp(1, 1, red), lerp(1, 0.15, red), lerp(1, 0.2, red));
    T.orbit(p.cam, v3(0, 0.45, 0), lerp(8.6, 7.2, K(t, tChipFim, tx + 2)), -0.55 + (t - tChipFim) * 0.05, 0.32);
    offset(p.cam, 300, -30);
    if (t > ev.ces) F.beams(ctx, t, { n: 3, seed: 4, color: red > 0.5 ? 'rgba(255,60,60,0.18)' : 'rgba(255,255,255,0.16)', alpha: ces });
    render(ctx, p, 1.0, 0.3);
    // flashes de foto na CES
    for (let k = 0; k < 5; k++) {
      const tk = ev.ces + 0.25 + k * 0.33, q = (t - tk) / 0.22;
      if (q > 0 && q < 1) {
        const rr = rng(k * 9 + 1);
        const x = 150 + rr() * (W * 0.55), y = 150 + rr() * (H * 0.6);
        const g = ctx.createRadialGradient(x, y, 0, x, y, 260);
        g.addColorStop(0, `rgba(255,255,255,${0.9 * (1 - q)})`);
        g.addColorStop(1, 'rgba(255,255,255,0)');
        ctx.fillStyle = g;
        ctx.fillRect(x - 260, y - 260, 520, 520);
      }
    }
    if (t > ev.racha && t < ev.explode + 0.4) F.glitch(ctx, t, 0.6 * K(t, ev.racha, ev.explode));
    // textos
    F.title(ctx, t, { at: fa('o2') + 0.2, out: fa('o3') - 0.2, x: 1080, y: 300, align: 'left', lines: [
      { t: 'SONY', size: 96 }, { t: '+ NINTENDO', size: 96, fill: '#ff5a6e' },
    ] });
    info(ctx, t, fa('o2') + 1.5, fa('o3') - 0.2, 'UM VIDEOGAME COM LEITOR DE CD', 1085, 560, { size: 32, border: '#ffffff' });
    datePill(ctx, t, ev.ces, ev.dia_seguinte - 0.1, 'CES 1991 · CHICAGO', 1085, 300, '#ffd400', { size: 40 });
    // letreiro de notícia
    if (t > ev.ces + 0.4 && t < ev.explode + 0.2) {
      const a = K(t, ev.ces + 0.4, ev.ces + 0.8) * (1 - K(t, ev.explode - 0.1, ev.explode + 0.2));
      const verm = t > ev.dia_seguinte + 0.3;
      ctx.save();
      ctx.globalAlpha = a;
      ctx.fillStyle = verm ? '#c8102e' : '#0b3d91';
      ctx.fillRect(0, H - 170, W, 92);
      ctx.fillStyle = '#ffd400';
      ctx.fillRect(0, H - 170, 260, 92);
      ctx.font = F.font(34, 900);
      ctx.textBaseline = 'middle';
      ctx.fillStyle = '#111';
      ctx.fillText(verm ? 'URGENTE' : 'AO VIVO', 34, H - 124);
      ctx.fillStyle = '#fff';
      ctx.font = F.font(40, 800);
      const txt = verm ? 'NINTENDO FECHA ACORDO COM A PHILIPS' : 'SONY ANUNCIA O “PLAY STATION”';
      ctx.fillText(txt, 300 + (1 - easeOutCubic(clamp((t - (verm ? ev.dia_seguinte + 0.3 : ev.ces + 0.4)) / 0.5))) * 300, H - 122);
      ctx.restore();
    }
    F.stamp(ctx, [{ t: 'NO DIA SEGUINTE…', size: 66 }], 1440, 360, t - ev.dia_seguinte, { color: '#ffd400', rot: -0.06, alpha: 1 - K(t, ev.explode - 0.2, ev.explode + 0.2) });
    F.title(ctx, t, { at: fa('o5'), out: ev.curiosidade - 0.1, x: W / 2, y: 330, anim: 'pop', lines: [
      { t: 'A SONY DECIDE', size: 84 }, { t: 'SEGUIR SOZINHA', size: 120, fill: '#ffd400' },
    ] });
    // curiosidade
    if (t > ev.curiosidade) {
      const q = easeOutBack(clamp((t - ev.curiosidade) / 0.5), 1.3);
      ctx.save();
      ctx.globalAlpha = clamp((t - ev.curiosidade) / 0.3);
      ctx.translate(W / 2, H * 0.5);
      ctx.scale(lerp(0.85, 1, q), lerp(0.85, 1, q));
      ctx.fillStyle = 'rgba(8,12,26,0.88)';
      F.roundRect(ctx, -560, -170, 1120, 340, 32);
      ctx.fill();
      ctx.strokeStyle = '#ffd400';
      ctx.lineWidth = 4;
      ctx.stroke();
      ctx.font = F.font(34, 900);
      ctx.fillStyle = '#ffd400';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText('CURIOSIDADE', 0, -110);
      ctx.fillStyle = '#fff';
      ctx.font = F.font(46, 800);
      ctx.fillText('Só cerca de 200 protótipos foram feitos.', 0, -30);
      ctx.font = F.font(38, 700);
      ctx.fillStyle = '#c9d4ff';
      ctx.fillText('Um apareceu em 2015 e foi leiloado em 2020', 0, 40);
      ctx.fillText('por US$ 360 mil.', 0, 92);
      ctx.restore();
    }
  }
}

// =================================================================== PS1
function initPS1() {
  const p = stage(M.buildPS1, { aro: 0x2ee6a8, rim: 0x2ee6a8, rim2: 0x5b8cff, rimI: 35, pedR: 2.2, env: 0.45, key: 1.15 });
  // armação (wireframe) para a montagem
  p.obj.updateMatrixWorld(true);
  const wire = new THREE.Group();
  const lm = new THREE.LineBasicMaterial({ color: 0x5ff5ff, transparent: true, opacity: 1, toneMapped: false });
  const lines = [];
  p.obj.traverse((m) => {
    if (!m.isMesh || m.material.isMeshBasicMaterial || Array.isArray(m.material)) return;
    const ls = new THREE.LineSegments(new THREE.EdgesGeometry(m.geometry, 30), lm);
    ls.applyMatrix4(m.matrixWorld);
    wire.add(ls);
    lines.push(ls);
  });
  p.s.add(wire);
  p.wire = wire;
  p.lines = lines;
  p.lm = lm;
  const pad = M.buildPad('ps1');
  pad.position.set(0, 0, 0);
  p.s.add(pad);
  p.pad = pad;
  C.ps1 = p;
  C.ps1shelf = makeShelf(['Ridge Racer', 'Tekken', 'Crash Bandicoot', 'Tomb Raider', 'Resident Evil', 'Gran Turismo', 'Final Fantasy VII', 'Metal Gear Solid'], 'ps1', { rim: 0x2ee6a8 });
}
function ps1(ctx, t) {
  const p = C.ps1, c = cen('ps1'), S = c.ini;
  const obj = p.obj;
  F.gradientBg(ctx, '#1f3a40', '#030608', W * 0.38, H * 0.5, W * 0.7);
  F.beams(ctx, t, { n: 4, seed: 21, color: 'rgba(90,255,230,0.10)' });
  const jogos0 = ev.ps1_jogos + 0.9, jogos1 = fa('p1c') + 0.9;
  const emJogos = t > jogos0 && t < jogos1;
  const ctrl = t > ev.ps1_controle && t < ev.ps1_cem + 0.2;
  // montagem: arame -> sólido
  const mont = K(t, ev.ps1_monta, ev.ps1_solido - 0.3);
  const sol = K(t, ev.ps1_solido - 0.6, ev.ps1_solido);
  const n = p.lines.length;
  p.lines.forEach((l, i) => { l.visible = i / n < mont * 1.05; });
  p.lm.opacity = 1 - K(t, ev.ps1_solido, ev.ps1_solido + 0.5);
  p.wire.visible = p.lm.opacity > 0.01;
  T.setOpacity(obj, sol);
  // tampa e disco
  const tampa = K(t, ev.ps1_tampa, ev.ps1_tampa + 0.7, easeOutBack) * (1 - K(t, ev.ps1_palco - 0.2, ev.ps1_palco + 0.4));
  obj.userData.tampa.rotation.x = -1.05 * tampa;
  obj.userData.disco.rotation.z = t * (tampa > 0.1 ? 14 : 0);
  // controle
  const pc = K(t, ev.ps1_controle, ev.ps1_controle + 0.8, easeOutCubic) * (1 - K(t, ev.ps1_cem - 0.4, ev.ps1_cem + 0.3, easeInCubic));
  p.pad.visible = pc > 0.001;
  p.pad.position.set(0, 0.9 + (1 - pc) * -3, 1.6 + (1 - pc) * 2);
  p.pad.rotation.set(lerp(-1.2, 0.0, pc), Math.sin(t * 0.6) * 0.05, 0);
  p.pad.scale.setScalar(2.2);
  for (let k = 1; k <= 4; k++) {
    const b = p.pad.userData.botoes[M.SIMB[[0, 0, 3, 1, 2][k]]];
    const q = clamp((t - ev['ps1_s' + k]) / 0.25);
    b.position.y = p.pad.userData.top + 0.02 * Math.sin(q * Math.PI);
  }
  obj.visible = !ctrl || pc < 0.98;
  p.ped.visible = obj.visible;
  // câmera
  const cam = p.cam;
  let alvo = v3(0, 0.35, 0), dist = lerp(9.5, 7.4, K(t, S, ev.ps1_titulo + 2, easeOutCubic)), yaw = 0.95 - (t - S) * 0.03, pitch = 0.42, dx = 330;
  if (t > ev.ps1_tampa - 0.3) {
    const z = K(t, ev.ps1_tampa - 0.3, ev.ps1_tampa + 0.8, easeInOutCubic) * (1 - K(t, ev.ps1_palco - 0.4, ev.ps1_palco + 0.5, easeInOutCubic));
    dist = lerp(dist, 4.6, z); pitch = lerp(pitch, 0.95, z); alvo.y = lerp(0.35, 0.5, z); dx = lerp(330, 380, z);
  }
  if (t > ev.ps1_palco - 0.4) {
    const z = K(t, ev.ps1_palco - 0.4, ev.ps1_palco + 0.5, easeInOutCubic);
    yaw = lerp(yaw, 0.15 + Math.sin(t * 0.3) * 0.05, z); pitch = lerp(pitch, 0.28, z); dist = lerp(dist, 8.6, z); dx = lerp(dx, 0, z);
  }
  if (ctrl) {
    const z = K(t, ev.ps1_controle, ev.ps1_controle + 0.9, easeInOutCubic) * (1 - K(t, ev.ps1_cem - 0.4, ev.ps1_cem + 0.3, easeInOutCubic));
    alvo = v3(lerp(alvo.x, 0, z), lerp(alvo.y, 1.2, z), lerp(0, 1.5, z));
    dist = lerp(dist, 7.6, z); pitch = lerp(pitch, 1.12, z); yaw = lerp(yaw, 0.0, z); dx = lerp(dx, 400, z);
  }
  if (t > ev.ps1_cem - 0.4) {
    const z = K(t, ev.ps1_cem - 0.4, ev.ps1_cem + 0.6, easeInOutCubic);
    yaw = lerp(yaw, 0.6 + (t - ev.ps1_cem) * 0.08, z); pitch = lerp(pitch, 0.36, z); dist = lerp(dist, 8.2, z); dx = lerp(dx, -330, z);
    obj.position.y = 0.25 * z;
  } else obj.position.y = 0;
  T.orbit(cam, alvo, dist, yaw, pitch);
  const [sx, sy] = F.shake(t, ev.ps1_299, 0.45, 22);
  offset(cam, dx + sx, sy);
  // palco escuro com holofote
  const palco = K(t, ev.ps1_palco, ev.ps1_palco + 0.5) * (1 - K(t, ev.ps1_controle - 0.4, ev.ps1_controle));
  if (emJogos) {
    drawShelf(ctx, C.ps1shelf, t, jogos0, jogos1);
  } else {
    if (palco > 0) {
      F.fadeBlack(ctx, palco * 0.75);
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      const g = ctx.createRadialGradient(W / 2, H * 0.62, 0, W / 2, H * 0.62, 600);
      g.addColorStop(0, `rgba(255,255,240,${0.22 * palco})`);
      g.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.moveTo(W / 2 - 90, 0); ctx.lineTo(W / 2 + 90, 0); ctx.lineTo(W / 2 + 560, H); ctx.lineTo(W / 2 - 560, H); ctx.closePath(); ctx.fill();
      ctx.restore();
    }
    render(ctx, p, lerp(0.95, 0.85, palco), 0.18);
  }
  // textos
  consoleTitle(ctx, t, ev.ps1_titulo, ev.ps1_tampa - 0.3, 'PLAYSTATION', '1994', '#2ee6a8');
  datePill(ctx, t, fa('p1a') + 0.2, ev.ps1_tampa - 0.3, '03 · 12 · 1994 · JAPÃO', 1115, 560, '#2ee6a8');
  info(ctx, t, fa('p1b') + 0.1, jogos0 - 0.1, 'CD NO LUGAR DO CARTUCHO', 1200, 330, { size: 36, border: '#2ee6a8' });
  info(ctx, t, fa('p1b') + 0.7, jogos0 - 0.1, 'JOGOS EM 3D DE VERDADE', 1200, 430, { size: 36, border: '#5b8cff' });
  if (emJogos) F.title(ctx, t, { at: jogos0 + 0.1, out: jogos1 - 0.3, y: 70, anim: 'rise', lines: [{ t: 'CLÁSSICOS DO PS1', size: 50, fill: '#2ee6a8', weight: 800, tracking: 4 }] });
  datePill(ctx, t, jogos1 + 0.1, ev.ps1_controle - 0.4, 'E3 1995 · LOS ANGELES', W / 2, 140, '#ffd400', { align: 'center', from: 0 });
  if (t > ev.ps1_299 - 0.1 && t < ev.ps1_controle) {
    const q = clamp((t - ev.ps1_299 + 0.1) / 0.22);
    const a = 1 - K(t, ev.ps1_controle - 0.5, ev.ps1_controle - 0.1);
    ctx.save();
    ctx.globalAlpha = a;
    ctx.translate(W / 2, lerp(-200, H * 0.36, easeInCubic(q)));
    ctx.scale(lerp(1.6, 1, q), lerp(1.6, 1, q));
    F.text3D(ctx, 'US$ 299', 0, 0, { size: 200, fill: '#ffd400', glow: '#ffb000', depth: 14 });
    ctx.restore();
  }
  F.title(ctx, t, { at: ev.ps1_saiu, out: ev.ps1_controle - 0.3, y: H * 0.36 + 130, anim: 'rise', lines: [{ t: '…E SAIU DO PALCO.', size: 50, fill: '#ffffff', weight: 800 }] });
  // símbolos e significados
  if (ctrl) {
    const nomes = { 1: ['tri', 'PONTO DE VISTA'], 2: ['quad', 'PAPEL · MENU'], 3: ['bola', 'SIM'], 4: ['xis', 'NÃO'] };
    for (let k = 1; k <= 4; k++) {
      const [kind, txt] = nomes[k];
      const tk = ev['ps1_s' + k];
      if (t < tk) continue;
      const b = p.pad.userData.botoes[kind];
      const [x, y] = T.toScreen(b, cam, [0, 0.05, 0]);
      const a = clamp((t - tk) / 0.25) * (1 - K(t, ev.ps1_cem - 0.5, ev.ps1_cem));
      const pop = easeOutBack(clamp((t - tk) / 0.35), 2);
      ctx.save();
      ctx.globalAlpha = a;
      // anel de brilho no botão
      ctx.shadowColor = F.SIMB_HEX[kind];
      ctx.shadowBlur = 40;
      F.drawSymbol(ctx, kind, x, y, 34 * pop, F.SIMB_HEX[kind], 8);
      ctx.shadowBlur = 0;
      const lx = [0, 1180, 1180, 1180, 1180][k], ly = [0, 330, 470, 610, 750][k];
      ctx.strokeStyle = F.SIMB_HEX[kind];
      ctx.lineWidth = 3;
      ctx.globalAlpha = a * 0.7;
      ctx.beginPath(); ctx.moveTo(x + 40, y); ctx.lineTo(lx - 30, ly); ctx.stroke();
      ctx.globalAlpha = a;
      F.drawSymbol(ctx, kind, lx + 30, ly, 30 * pop, F.SIMB_HEX[kind], 9);
      F.text3D(ctx, txt, lx + 90, ly, { size: 56, align: 'left', fill: '#fff', depth: 4 });
      ctx.restore();
    }
    F.title(ctx, t, { at: fa('p1d0'), out: ev.ps1_cem - 0.4, x: 1180, y: 150, align: 'left', anim: 'slide', lines: [{ t: 'OS 4 SÍMBOLOS', size: 70, fill: '#2ee6a8' }] });
  }
  if (t > ev.ps1_cem) {
    const x = 620, y = 420;
    F.rays(ctx, x, y, t, { colors: ['rgba(46,230,168,1)', 'rgba(255,255,255,1)'], alpha: 0.1 * K(t, ev.ps1_cem, ev.ps1_cem + 0.5) });
    F.counter(ctx, t, ev.ps1_cem + 0.2, 102, x, y, { size: 210, fill: '#ffffff', glow: '#2ee6a8', suffix: '' , fam: 'Orbitron', depth: 8 });
    F.title(ctx, t, { at: ev.ps1_cem + 0.4, x, y: y + 120, anim: 'rise', lines: [{ t: 'MILHÕES DE CONSOLES', size: 54, fill: '#2ee6a8', weight: 800 }] });
    info(ctx, t, ev.ps1_cem + 1.9, Infinity, 'O 1º DA HISTÓRIA A PASSAR DE 100 MILHÕES', x, y + 250, { size: 32, align: 'center', from: 0, border: '#ffd400' });
  }
}

// =================================================================== PS2
function initPS2() {
  const p = stage(M.buildPS2, { aro: 0x3d6bff, rim: 0x3d6bff, rim2: 0x7aa2ff, rimI: 60, pedR: 2.4 });
  C.ps2 = p;
  C.ps2shelf = makeShelf(['God of War', 'GTA San Andreas', 'Shadow of the Colossus', 'Final Fantasy X', 'Metal Gear Solid 3', 'Gran Turismo 4', 'Kingdom Hearts', 'Winning Eleven'], 'ps2', { rim: 0x3d6bff, seed: 2 });
}
function ps2(ctx, t) {
  const p = C.ps2, c = cen('ps2'), S = c.ini, obj = p.obj;
  F.gradientBg(ctx, '#10235e', '#01030c', W * 0.4, H * 0.5, W * 0.7);
  F.beams(ctx, t, { n: 5, seed: 33, color: 'rgba(80,120,255,0.16)' });
  F.waves(ctx, t, { color: 'rgba(110,150,255,0.10)', y: H * 0.78 });
  const jogos0 = ev.ps2_jogos, jogos1 = fe('p2d') + 0.3;
  const emJogos = t > jogos0 && t < jogos1;
  // bandeja + DVD
  const tb = ev.ps2_bandeja;
  const ab = K(t, tb, tb + 0.7, easeOutCubic) * (1 - K(t, jogos0 - 0.6, jogos0 - 0.1));
  obj.userData.bandeja.position.z = 0.25 + ab * 1.05;
  obj.userData.dvd.position.y = 0.045 + ab * 0.25 * K(t, tb + 0.6, tb + 1.0);
  obj.userData.dvd.rotation.z = t * 2 * ab;
  obj.userData.leds.forEach((l) => l.material.color.setHex(0x2bff7a));
  // coroa: sobe
  const coroa = K(t, ev.ps2_coroa - 0.4, ev.ps2_coroa + 0.4, easeOutBack);
  obj.position.y = coroa * 0.5;
  // câmera
  const rev = K(t, S - 0.2, ev.ps2_titulo + 0.6, easeInOutCubic);
  let alvo = v3(lerp(-0.8, 0, rev), lerp(0.35, 0.4, rev), lerp(0.9, 0, rev));
  let dist = lerp(2.6, 7.6, rev), yaw = lerp(-0.25, -0.62, rev) + (t - S) * 0.02, pitch = lerp(0.08, 0.36, rev), dx = lerp(0, 330, rev);
  if (t > tb - 0.4) {
    const z = K(t, tb - 0.4, tb + 0.6, easeInOutCubic) * (1 - K(t, jogos0 - 0.5, jogos0, easeInOutCubic));
    dist = lerp(dist, 6.0, z); pitch = lerp(pitch, 0.6, z); yaw = lerp(yaw, -0.35, z); alvo.z = lerp(0, 0.6, z);
  }
  if (t > jogos1 - 0.2) {
    const z = K(t, jogos1 - 0.2, jogos1 + 0.6, easeInOutCubic);
    yaw = lerp(yaw, 0.55 + (t - jogos1) * 0.05, z); dx = lerp(dx, 380, z); dist = lerp(dist, 8.2, z); pitch = lerp(pitch, 0.3, z);
  }
  T.orbit(p.cam, alvo, dist, yaw, pitch);
  const [sx, sy] = F.shake(t, ev.ps2_coroa, 0.4, 16);
  offset(p.cam, dx + sx, sy);
  if (emJogos) {
    drawShelf(ctx, C.ps2shelf, t, jogos0, fe('p2c') + 0.6, { destaque: 7, destaqueEm: fa('p2d') + 0.2 });
  } else {
    if (coroa > 0) F.rays(ctx, W * 0.33, H * 0.45, t, { colors: ['rgba(255,210,80,1)', 'rgba(255,255,255,1)'], alpha: 0.13 * coroa });
    render(ctx, p, 1.05, 0.4);
  }
  // textos
  consoleTitle(ctx, t, ev.ps2_titulo, tb - 0.4, 'PLAYSTATION 2', '2000', '#6f86ff');
  datePill(ctx, t, fa('p2a') + 0.2, tb - 0.4, '04 · 03 · 2000 · JAPÃO', 1115, 560, '#6f86ff');
  info(ctx, t, tb + 0.2, jogos0 - 0.2, 'LIA DVD', 1250, 300, { size: 40, border: '#6f86ff' });
  info(ctx, t, tb + 1.2, jogos0 - 0.2, 'RODAVA OS JOGOS DO PS1', 1250, 400, { size: 34, border: '#2ee6a8' });
  info(ctx, t, fa('p2b') + 0.1, jogos0 - 0.2, 'O 1º DVD DA CASA', 1250, 500, { size: 34, border: '#ffd400' });
  if (emJogos) F.title(ctx, t, { at: jogos0 + 0.1, out: jogos1 - 0.3, y: 70, anim: 'rise', lines: [{ t: 'CLÁSSICOS DO PS2', size: 50, fill: '#8fa2ff', weight: 800, tracking: 4 }] });
  if (emJogos && t > fa('p2d')) {
    const a = vis(t, fa('p2d'), jogos1 - 0.3, 0.3, 0.3);
    ctx.save();
    ctx.globalAlpha = a;
    F.pill(ctx, 'NO BRASIL: LOCADORA, CAMPEONATO E AMIGOS', W / 2, H - 120, { size: 40, bg: '#009c3b', color: '#ffdf00', border: '#ffdf00', icon: bola });
    ctx.restore();
  }
  if (t > fa('p2e')) {
    // linha do tempo 2000 -> 2013
    const a = vis(t, fa('p2e'), Infinity);
    const q = K(t, fa('p2e') + 0.2, fa('p2e') + 2.0, easeInOutCubic);
    const x0 = 1080, x1 = 1780, y = 250;
    ctx.save();
    ctx.globalAlpha = a;
    ctx.fillStyle = 'rgba(255,255,255,0.15)';
    F.roundRect(ctx, x0, y - 8, x1 - x0, 16, 8); ctx.fill();
    ctx.fillStyle = '#6f86ff';
    F.roundRect(ctx, x0, y - 8, (x1 - x0) * q, 16, 8); ctx.fill();
    ctx.font = F.font(34, 900, 'Orbitron'); ctx.textBaseline = 'middle'; ctx.fillStyle = '#fff';
    ctx.textAlign = 'left'; ctx.fillText('2000', x0, y - 50);
    ctx.textAlign = 'right'; ctx.globalAlpha = a * K(t, fa('p2e') + 1.6, fa('p2e') + 2.0); ctx.fillText('2013', x1, y - 50);
    ctx.globalAlpha = a; ctx.textAlign = 'left'; ctx.font = F.font(30, 800); ctx.fillStyle = '#c9d4ff';
    ctx.fillText('FABRICADO POR QUASE 13 ANOS', x0, y + 52);
    ctx.restore();
    F.counter(ctx, t, ev.ps2_linha + 0.3, 160, 1430, 470, { size: 200, glow: '#6f86ff', fam: 'Orbitron', depth: 8 });
    F.title(ctx, t, { at: ev.ps2_linha + 0.6, x: 1430, y: 590, lines: [{ t: 'MILHÕES', size: 58, fill: '#8fa2ff', weight: 800 }] });
    if (t > ev.ps2_coroa) {
      const q2 = easeOutBack(clamp((t - ev.ps2_coroa) / 0.45), 2);
      ctx.save();
      ctx.translate(1430, 850);
      ctx.scale(q2, q2);
      coroaDesenho(ctx, 0, -115, 62);
      F.pill(ctx, 'O CONSOLE MAIS VENDIDO DA HISTÓRIA', 0, 0, { size: 38, bg: '#ffcc33', color: '#1a1200' });
      ctx.restore();
    }
  }
}
function bola(ctx, x, y, s) {
  ctx.save();
  ctx.fillStyle = '#fff';
  ctx.beginPath(); ctx.arc(x, y, s * 0.5, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = '#111';
  for (let k = 0; k < 5; k++) {
    const a = k * 1.2566 - Math.PI / 2;
    ctx.beginPath(); ctx.arc(x + Math.cos(a) * s * 0.32, y + Math.sin(a) * s * 0.32, s * 0.1, 0, Math.PI * 2); ctx.fill();
  }
  ctx.beginPath(); ctx.arc(x, y, s * 0.13, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}
function coroaDesenho(ctx, x, y, s) {
  ctx.save();
  ctx.translate(x, y);
  ctx.shadowColor = '#ffcc33';
  ctx.shadowBlur = 30;
  ctx.fillStyle = '#ffcc33';
  ctx.beginPath();
  ctx.moveTo(-s, s * 0.5); ctx.lineTo(-s, -s * 0.3); ctx.lineTo(-s * 0.5, s * 0.1); ctx.lineTo(0, -s * 0.6);
  ctx.lineTo(s * 0.5, s * 0.1); ctx.lineTo(s, -s * 0.3); ctx.lineTo(s, s * 0.5); ctx.closePath();
  ctx.fill();
  ctx.restore();
}

// =================================================================== PORTÁTEIS
function initPortateis() {
  const s = T.newScene(1);
  T.studioLights(s, { rim: 0xb05bff, rim2: 0x33c7ff, rimI: 50 });
  const psp = M.buildPortatil('psp'), vita = M.buildPortatil('vita');
  s.add(psp, vita);
  C.port = { s, psp, vita, cam: T.camera(30) };
}
function portateis(ctx, t) {
  const p = C.port, c = cen('portateis');
  F.gradientBg(ctx, '#2a1450', '#04020c', W / 2, H * 0.45, W * 0.7);
  F.particles(ctx, t, 41, { n: 70, color: '#c9a2ff', alpha: 0.5 });
  const a = easeOutCubic(clamp((t - ev.psp) / 0.9)), b = easeOutCubic(clamp((t - ev.vita) / 0.9));
  p.psp.position.set(lerp(-9, -1.9, a), 1.2 + Math.sin(t * 1.1) * 0.06, 0);
  p.psp.rotation.set(0.08, lerp(-3, 0.28, a) + Math.sin(t * 0.7) * 0.05, lerp(0.6, 0.04, a));
  p.vita.position.set(lerp(9, 1.95, b), 1.2 + Math.sin(t * 1.1 + 1) * 0.06, 0);
  p.vita.rotation.set(0.08, lerp(3, -0.28, b) + Math.sin(t * 0.7 + 1) * 0.05, lerp(-0.6, -0.04, b));
  p.vita.visible = t > ev.vita - 0.6;
  T.orbit(p.cam, v3(0, 1.2, 0), 8.2 - (t - c.ini) * 0.08, Math.sin(t * 0.2) * 0.06, 0.06);
  offset(p.cam, 0, -40);
  T.draw3D(ctx, p.s, p.cam, 1.05);
  F.bloom(ctx, T.renderer.domElement, 0.35);
  F.title(ctx, t, { at: fa('pp1'), y: 90, anim: 'rise', lines: [{ t: 'PLAYSTATION NO BOLSO', size: 80 }] });
  datePill(ctx, t, ev.psp + 1.0, Infinity, 'PSP · 2004', W / 2 - 400, 860, '#33c7ff', { align: 'center', from: 0, size: 40 });
  datePill(ctx, t, ev.vita + 0.6, Infinity, 'PS VITA · 2011', W / 2 + 400, 860, '#c07bff', { align: 'center', from: 0, size: 40 });
}

// =================================================================== PS3
function initPS3() {
  const p = stage(M.buildPS3, { aro: 0xe8e8f0, rim: 0xff3346, rim2: 0xc0c8ff, rimI: 45, pedR: 2.5, env: 1.2 });
  const bd = M.buildDisc('bd', 0.6);
  bd.rotation.x = -Math.PI / 2;
  p.s.add(bd);
  p.bd = bd;
  C.ps3 = p;
  C.ps3shelf = makeShelf(['Uncharted', 'LittleBigPlanet', "Demon's Souls", 'The Last of Us', 'Metal Gear Solid 4', 'God of War III'], 'ps3', { rim: 0xff3346, seed: 4 });
}
function grafico(ctx, t, t0, tVirada, x, y, w, h, out = Infinity) {
  // linha que desce e depois sobe
  const a = vis(t, t0, out);
  if (a <= 0) return;
  const q1 = K(t, t0, t0 + 1.2), q2 = K(t, tVirada, tVirada + 1.6, easeInOutCubic);
  ctx.save();
  ctx.globalAlpha = a;
  ctx.fillStyle = 'rgba(8,10,18,0.75)';
  F.roundRect(ctx, x - 30, y - 30, w + 60, h + 60, 24); ctx.fill();
  ctx.lineWidth = 8; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  const pts = [];
  const N = 40;
  for (let i = 0; i <= N; i++) {
    const u = i / N;
    const desce = Math.min(u / 0.45, 1);
    let v = 0.25 + desce * 0.55;
    if (u > 0.45) v = 0.8 - (u - 0.45) / 0.55 * 0.75;
    pts.push([x + u * w, y + v * h, u]);
  }
  const lim1 = 0.45 * q1, lim2 = 0.45 + 0.55 * q2;
  ctx.strokeStyle = '#ff3346';
  ctx.beginPath();
  pts.filter((p) => p[2] <= lim1 + 1e-6).forEach((p, i) => ctx[i ? 'lineTo' : 'moveTo'](p[0], p[1]));
  ctx.stroke();
  if (q2 > 0) {
    ctx.strokeStyle = '#2ee6a8';
    ctx.shadowColor = '#2ee6a8'; ctx.shadowBlur = 20;
    ctx.beginPath();
    pts.filter((p) => p[2] >= 0.45 - 1e-6 && p[2] <= lim2 + 1e-6).forEach((p, i) => ctx[i ? 'lineTo' : 'moveTo'](p[0], p[1]));
    ctx.stroke();
  }
  ctx.restore();
}
function ps3(ctx, t) {
  const p = C.ps3, c = cen('ps3'), S = c.ini, obj = p.obj;
  F.gradientBg(ctx, '#2a0a12', '#020203', W * 0.4, H * 0.5, W * 0.7);
  F.waves(ctx, t, { color: 'rgba(255,255,255,0.09)', y: H * 0.7 });
  const jogos0 = ev.ps3_jogos, jogos1 = fa('p3e') - 0.2;
  const emJogos = t > jogos0 && t < jogos1;
  // Blu-ray entrando
  const tb = ev.ps3_bluray;
  const q = K(t, tb, tb + 1.0, easeInOutCubic);
  p.bd.position.set(0.1, lerp(1.6, 0.46, K(t, tb - 0.6, tb)), lerp(2.6, 0.4, q));
  p.bd.rotation.z = t * 2;
  p.bd.visible = t > tb - 0.6 && q < 1;
  obj.userData.luzFenda.material.opacity = K(t, tb + 0.6, tb + 1.0) * (0.6 + 0.4 * Math.sin(t * 6));
  // câmera
  const rev = K(t, S - 0.2, ev.ps3_titulo + 0.6, easeInOutCubic);
  let alvo = v3(0, lerp(0.8, 0.45, rev), lerp(0.5, 0, rev));
  let dist = lerp(3.4, 8.0, rev), yaw = lerp(-0.9, 0.55, rev) - (t - S) * 0.02, pitch = lerp(0.55, 0.32, rev), dx = lerp(0, -330, rev);
  if (t > ev.ps3_599 + 0.3) dx = lerp(dx, -420, K(t, ev.ps3_599 + 0.3, ev.ps3_599 + 1.2, easeInOutCubic) * (1 - K(t, jogos0 - 0.4, jogos0)));
  if (t > tb - 0.6) {
    const z = K(t, tb - 0.6, tb + 0.3, easeInOutCubic) * (1 - K(t, ev.ps3_599 - 0.3, ev.ps3_599 + 0.3));
    dist = lerp(dist, 5.2, z); yaw = lerp(yaw, 0.25, z); pitch = lerp(pitch, 0.2, z); alvo.z = lerp(0, 1.0, z);
  }
  if (t > jogos1) {
    const z = K(t, jogos1, jogos1 + 0.7, easeInOutCubic);
    obj.position.y = 0.3 * z;
    yaw = lerp(yaw, -0.5 + (t - jogos1) * 0.06, z); dx = lerp(dx, -400, z);
  } else obj.position.y = 0;
  T.orbit(p.cam, alvo, dist, yaw, pitch);
  const [sx, sy] = F.shake(t, ev.ps3_599, 0.45, 20);
  offset(p.cam, dx + sx, sy);
  if (emJogos) drawShelf(ctx, C.ps3shelf, t, jogos0, fe('p3d') + 0.2);
  else render(ctx, p, 1.1, 0.35);
  // textos (lado esquerdo)
  const XL = 110;
  consoleTitle(ctx, t, ev.ps3_titulo, tb - 0.5, 'PLAYSTATION 3', '2006', '#ff5566', XL, 250);
  datePill(ctx, t, fa('p3a') + 0.2, tb - 0.5, '11 · 11 · 2006 · JAPÃO', XL + 5, 560, '#ff5566');
  info(ctx, t, tb + 0.3, ev.ps3_599 - 0.3, 'BLU-RAY', XL, 300, { size: 40, border: '#5b8cff' });
  info(ctx, t, tb + 0.9, ev.ps3_599 - 0.3, 'PROCESSADOR CELL', XL, 400, { size: 36, border: '#c0c8ff' });
  if (t > ev.ps3_599 - 0.1 && t < jogos0) {
    const q2 = clamp((t - ev.ps3_599 + 0.1) / 0.2);
    const a = 1 - K(t, jogos0 - 0.4, jogos0);
    ctx.save();
    ctx.globalAlpha = a;
    ctx.translate(480, lerp(-200, 300, easeInCubic(q2)));
    ctx.rotate(-0.05 + (t > ev.ps3_599 + 0.5 ? Math.sin((t - ev.ps3_599) * 40) * 0.02 * (1 - K(t, ev.ps3_599 + 0.5, ev.ps3_599 + 1.2)) : 0));
    F.text3D(ctx, 'US$ 599', 0, 0, { size: 170, fill: '#ff3346', glow: '#ff0022', depth: 12 });
    // rachadura
    if (t > ev.ps3_599 + 0.5) {
      const k = K(t, ev.ps3_599 + 0.5, ev.ps3_599 + 0.8, easeOutCubic);
      const pts = [[-360, -6], [-250, 14], [-170, -18], [-80, 10], [10, -14], [90, 16], [180, -8], [260, 12], [360, -4]];
      const n = Math.max(2, Math.round(pts.length * k));
      ctx.lineJoin = 'miter';
      for (const [cor, lw] of [['#14000a', 9], ['rgba(255,255,255,0.85)', 2.5]]) {
        ctx.strokeStyle = cor; ctx.lineWidth = lw;
        ctx.beginPath();
        pts.slice(0, n).forEach(([x, y], i) => ctx[i ? 'lineTo' : 'moveTo'](x - 10, y - 8));
        ctx.stroke();
      }
    }
    ctx.restore();
  }
  info(ctx, t, ev.ps3_dificil, jogos0 - 0.3, 'O COMEÇO FOI DIFÍCIL', XL, 470, { size: 36, border: '#ff3346' });
  grafico(ctx, t, ev.ps3_dificil, ev.ps3_psn, 140, 590, 470, 170, jogos0 - 0.3);
  info(ctx, t, ev.ps3_psn, jogos0 - 0.3, 'PSN GRÁTIS', XL, 860, { size: 34, border: '#2ee6a8' });
  info(ctx, t, ev.ps3_formatos, jogos0 - 0.3, 'BLU-RAY VENCEU A GUERRA DOS FORMATOS', XL, 950, { size: 30, border: '#5b8cff' });
  if (emJogos) F.title(ctx, t, { at: jogos0 + 0.1, out: jogos1 - 0.3, y: 70, anim: 'rise', lines: [{ t: 'A VIRADA DO PS3', size: 50, fill: '#ff7788', weight: 800, tracking: 4 }] });
  if (t > jogos1) {
    F.title(ctx, t, { at: ev.ps3_virada, x: XL, y: 240, align: 'left', anim: 'slide', lines: [{ t: 'A VIRADA!', size: 120, fill: '#2ee6a8' }] });
    F.counter(ctx, t, ev.ps3_virada + 0.4, 87.4, XL, 520, { size: 190, glow: '#ff5566', fam: 'Orbitron', align: 'left', dec: 1, depth: 8 });
    F.title(ctx, t, { at: ev.ps3_virada + 0.7, x: XL, y: 630, align: 'left', lines: [{ t: 'MILHÕES DE CONSOLES', size: 54, fill: '#ff8899', weight: 800 }] });
    grafico(ctx, t, ev.ps3_virada + 0.9, ev.ps3_virada + 1.0, 140, 770, 420, 140);
  }
}

// =================================================================== PS4
function initPS4() {
  const p = stage(M.buildPS4, { aro: 0x2f6bff, rim: 0x2f6bff, rim2: 0x7aa2ff, rimI: 55, pedR: 2.5 });
  const ds4 = M.buildPad('ds4');
  p.s.add(ds4);
  p.ds4 = ds4;
  const disc = M.buildDisc('bd', 0.5);
  p.s.add(disc);
  p.disc = disc;
  C.ps4 = p;
  C.ps4shelf = makeShelf(['Bloodborne', 'Horizon Zero Dawn', 'God of War', "Marvel's Spider-Man", 'Uncharted 4', 'Ghost of Tsushima'], 'ps4', { rim: 0x2f6bff, seed: 6 });
}
function ps4(ctx, t) {
  const p = C.ps4, c = cen('ps4'), S = c.ini, obj = p.obj;
  F.gradientBg(ctx, '#071a46', '#000105', W * 0.62, H * 0.5, W * 0.7);
  F.beams(ctx, t, { n: 5, seed: 44, color: 'rgba(60,110,255,0.16)', alpha: 0.4 + 0.6 * K(t, ev.ps4_luz, ev.ps4_luz + 0.8) });
  const jogos0 = ev.ps4_jogos, jogos1 = fe('p4d') + 0.3;
  const emJogos = t > jogos0 && t < jogos1;
  // luz azul acende
  const luz = K(t, ev.ps4_luz, ev.ps4_luz + 0.25) * (0.85 + 0.15 * Math.sin(t * 3));
  obj.userData.luz.material.color.setRGB(0.04 + 0.14 * luz, 0.04 + 0.38 * luz, 0.06 + 0.94 * luz);
  p.L.rim1.intensity = 15 + 50 * luz;
  // disco passando (jogo usado)
  const tu = ev.ps4_usado;
  const qd = K(t, tu, tu + 1.6, easeInOutCubic);
  p.disc.visible = t > tu && t < tu + 1.7;
  p.disc.position.set(lerp(-4.5, 4.5, qd), 1.4 + Math.sin(qd * Math.PI) * 0.6, 1.6);
  p.disc.rotation.set(0, qd * 6, 0);
  // DualShock 4
  const tsh = ev.ps4_share;
  const qc = K(t, tsh - 0.4, tsh + 0.3, easeOutCubic) * (1 - K(t, ev.ps4_real - 0.3, ev.ps4_real + 0.2));
  p.ds4.visible = qc > 0.01;
  p.ds4.scale.setScalar(1.25);
  p.ds4.position.set(-0.1, 1.05 + (1 - qc) * -2.5, 2.7);
  p.ds4.rotation.set(lerp(1.2, 0.8, qc), -0.42, 0);
  p.ds4.userData.lightbar.material.color.setRGB(0.2, 0.42, 1);
  const prs = clamp((t - tsh - 0.3) / 0.3);
  p.ds4.userData.share.position.y = p.ds4.userData.top + 0.01 - 0.012 * Math.sin(prs * Math.PI);
  // câmera
  const rev = K(t, S, ev.ps4_titulo + 0.8, easeInOutCubic);
  let yaw = lerp(1.1, -0.42, rev) + (t - S) * 0.015, dist = lerp(10, 9.2, rev), pitch = lerp(0.12, 0.2, rev), dx = lerp(0, -410, rev);
  const alvo = v3(0, 1.45, 0);
  T.orbit(p.cam, alvo, dist, yaw, pitch);
  const [sx, sy] = F.shake(t, ev.ps4_meme, 0.35, 14);
  offset(p.cam, dx + sx, sy);
  if (emJogos) drawShelf(ctx, C.ps4shelf, t, jogos0, jogos1 - 0.3);
  else render(ctx, p, 1.05, 0.55);
  const XL = 110;
  consoleTitle(ctx, t, ev.ps4_titulo, fa('p4b') - 0.2, 'PLAYSTATION 4', '2013', '#4f8bff', XL, 230);
  datePill(ctx, t, fa('p4a') + 0.2, fa('p4b') - 0.2, '15 · 11 · 2013 · EUA', XL + 5, 540, '#4f8bff');
  info(ctx, t, fa('p4a') + 2.4, fa('p4b') - 0.2, 'PENSANDO NO JOGADOR', XL, 640, { size: 34, border: '#2ee6a8' });
  if (t > ev.ps4_399 && t < ev.ps4_real - 0.2) {
    const a = 1 - K(t, ev.ps4_real - 0.6, ev.ps4_real - 0.2);
    const q2 = easeOutBack(clamp((t - ev.ps4_399) / 0.4), 2);
    ctx.save(); ctx.globalAlpha = a; ctx.translate(420, 280); ctx.scale(q2, q2);
    F.text3D(ctx, 'US$ 399', 0, 0, { size: 150, fill: '#ffffff', glow: '#4f8bff', depth: 10 });
    ctx.restore();
    info(ctx, t, ev.ps4_usado, ev.ps4_real - 0.4, 'JOGO USADO LIBERADO', XL, 440, { size: 36, border: '#4f8bff' });
    info(ctx, t, tsh + 0.3, ev.ps4_real - 0.4, 'BOTÃO SHARE NO CONTROLE', XL, 540, { size: 36, border: '#ff6ad5' });
    if (t > tsh + 0.3 && p.ds4.visible) {
      const [x, y] = T.toScreen(p.ds4.userData.share, p.cam);
      const r = 20 + ((t - tsh - 0.3) % 0.8) * 90;
      ctx.save(); ctx.strokeStyle = '#ff6ad5'; ctx.lineWidth = 4; ctx.globalAlpha = a * (1 - ((t - tsh - 0.3) % 0.8) / 0.8);
      ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
    }
  }
  if (t > ev.ps4_real && t < jogos0) {
    const a = 1 - K(t, jogos0 - 0.4, jogos0);
    const q2 = easeOutBack(clamp((t - ev.ps4_real) / 0.4), 1.8);
    ctx.save(); ctx.globalAlpha = a; ctx.translate(460, 360); ctx.rotate(-0.04); ctx.scale(q2, q2);
    F.pill(ctx, 'LANÇAMENTO NO BRASIL', 0, -150, { size: 34, bg: '#009c3b', color: '#ffdf00' });
    F.text3D(ctx, 'R$ 3.999', 0, 0, { size: 170, fill: '#ffdf00', glow: '#ff9900', depth: 12 });
    ctx.restore();
    F.stamp(ctx, [{ t: 'VIROU MEME', size: 80 }], 470, 560, t - ev.ps4_meme, { color: '#ff3d5a', rot: -0.12, alpha: a });
  }
  if (emJogos) F.title(ctx, t, { at: jogos0 + 0.1, out: jogos1 - 0.3, y: 70, anim: 'rise', lines: [{ t: 'CLÁSSICOS DO PS4', size: 50, fill: '#7aa2ff', weight: 800, tracking: 4 }] });
  if (t > jogos1) {
    F.counter(ctx, t, ev.ps4_conta + 0.1, 117, 480, 440, { size: 210, glow: '#4f8bff', fam: 'Orbitron', depth: 8 });
    F.title(ctx, t, { at: ev.ps4_conta + 0.4, x: 480, y: 560, lines: [{ t: 'MILHÕES DE CONSOLES', size: 54, fill: '#7aa2ff', weight: 800 }] });
  }
}

// =================================================================== PS5
function initPS5() {
  const p = stage(M.buildPS5, { aro: 0xffffff, rim: 0x3d7bff, rim2: 0x9fb4ff, rimI: 40, pedR: 2.3, env: 0.5, key: 0.85, amb: 0.18 });
  const ds = M.buildPad('dualsense');
  p.s.add(ds);
  p.ds = ds;
  // placa do SSD
  const ssd = new THREE.Group();
  T.mesh(T.rbox(0.9, 0.06, 2.0, 0.02), new THREE.MeshStandardMaterial({ color: 0x0d3a2a, roughness: 0.5 }), 0, 0, 0, ssd);
  for (let i = 0; i < 4; i++) T.mesh(T.rbox(0.6, 0.06, 0.32, 0.02), T.mat.plastic(0x111114, 0.4, { cc: 0.4 }), 0, 0.06, -0.7 + i * 0.46, ssd);
  const brilho = T.mesh(T.rbox(0.94, 0.01, 2.04, 0.01), T.mat.glow(0x3d7bff, { transparent: true, opacity: 0.8 }), 0, -0.04, 0, ssd);
  ssd.userData.brilho = brilho;
  p.s.add(ssd);
  p.ssd = ssd;
  p.cinza = new THREE.Color(0x8b8c91);
  p.branco = new THREE.Color(0xd9dade);
  C.ps5 = p;
}
function ps5(ctx, t) {
  const p = C.ps5, c = cen('ps5'), S = c.ini, obj = p.obj;
  F.gradientBg(ctx, '#0e1838', '#000000', W * 0.5, H * 0.55, W * 0.7);
  // névoa
  const neb = ctx.createLinearGradient(0, H * 0.55, 0, H);
  neb.addColorStop(0, 'rgba(120,150,255,0)');
  neb.addColorStop(1, `rgba(120,150,255,${0.18 * (1 - K(t, ev.ps5_titulo, ev.ps5_titulo + 2))})`);
  ctx.fillStyle = neb; ctx.fillRect(0, H * 0.55, W, H * 0.45);
  F.particles(ctx, t, 51, { n: 60, alpha: 0.45 });
  // sobe
  const sobe = K(t, ev.ps5_sobe, ev.ps5_luz + 0.3, easeOutCubic);
  obj.position.y = lerp(-4.5, 0, sobe);
  p.ped.position.y = lerp(-0.6, 0, sobe);
  const luz = K(t, ev.ps5_luz, ev.ps5_luz + 0.3) * (0.85 + 0.15 * Math.sin(t * 2.4));
  obj.userData.luzes.forEach((l) => l.material.color.setRGB(0.24 * luz, 0.48 * luz, 1 * luz));
  // vista explodida (SSD)
  const tss = ev.ps5_ssd;
  const ex = K(t, tss, tss + 0.7, easeInOutCubic) * (1 - K(t, ev.ps5_dualsense - 0.3, ev.ps5_dualsense + 0.4, easeInOutCubic));
  obj.userData.asas[0].position.x = -1.2 * ex;
  obj.userData.asas[1].position.x = 1.2 * ex;
  obj.userData.core.position.z = 0;
  p.ssd.visible = ex > 0.01;
  p.ssd.position.set(0, 2.1, 0.3 + 1.6 * ex);
  p.ssd.rotation.set(Math.PI / 2 - 0.15, 0.25 + Math.sin(t * 1.3) * 0.08, 0);
  p.ssd.scale.setScalar(Math.max(0.001, ex) * 1.15);
  p.ssd.userData.brilho.material.opacity = 0.5 + 0.5 * Math.sin(t * 10);
  // DualSense
  const tds = ev.ps5_dualsense;
  const qd = K(t, tds - 0.2, tds + 0.6, easeOutCubic) * (1 - K(t, ev.ps5_esgotado - 0.3, ev.ps5_esgotado + 0.2));
  p.ds.visible = qd > 0.01;
  p.ds.scale.setScalar(1.2);
  p.ds.position.set(1.6, 1.2 + (1 - qd) * -2.5, 2.2);
  p.ds.rotation.set(lerp(1.1, 0.7, qd), 0.4, Math.sin(t * 9) * 0.01 * qd);
  const trig = Math.max(0, Math.sin((t - tds) * 3)) * 0.35;
  p.ds.userData.l2e.rotation.x = trig;
  p.ds.userData.l2d.rotation.x = trig;
  // 30 anos: fica cinza
  const cz = K(t, ev.ps5_30anos, ev.ps5_30anos + 0.9) * (1 - K(t, ev.ps5_cem - 1.8, ev.ps5_cem - 1.0));
  obj.userData.branco.color.copy(p.branco).lerp(p.cinza, cz);
  // câmera
  const rev = K(t, S, ev.ps5_titulo + 0.8, easeInOutCubic);
  let alvo = v3(0, lerp(2.6, 2.0, rev), 0);
  let dist = lerp(7.5, 11.5, rev), yaw = lerp(0.0, 0.55, rev) + (t - S) * 0.012, pitch = lerp(-0.05, 0.14, rev), dx = lerp(0, 330, rev);
  if (ex > 0) { yaw = lerp(yaw, 0.15, ex); dist = lerp(dist, 10.0, ex); }
  if (t > ev.ps5_cem - 1.8) {
    const z = K(t, ev.ps5_cem - 1.8, ev.ps5_cem - 1.0, easeInOutCubic);
    yaw = lerp(yaw, -0.55 - (t - ev.ps5_cem) * 0.03, z); dx = lerp(dx, -330, z);
  }
  T.orbit(p.cam, alvo, dist, yaw, pitch);
  offset(p.cam, dx, 0);
  render(ctx, p, 0.92, 0.2);
  // ondas do háptico
  if (p.ds.visible && t > tds + 0.4) {
    const [x, y] = T.toScreen(p.ds, p.cam, [0, 0.2, 0]);
    for (let k = 0; k < 3; k++) {
      const ph = ((t - tds - 0.4) * 1.4 + k / 3) % 1;
      ctx.save(); ctx.globalAlpha = (1 - ph) * 0.6 * qd; ctx.strokeStyle = '#7aa2ff'; ctx.lineWidth = 4;
      ctx.beginPath(); ctx.ellipse(x, y, 120 + ph * 260, (120 + ph * 260) * 0.45, 0, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
    }
  }
  // linhas de velocidade do SSD
  if (ex > 0.3) {
    const r = rng(Math.floor(t * 30));
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = (ex - 0.3) * 0.8;
    for (let i = 0; i < 26; i++) {
      const y = H * 0.15 + r() * H * 0.6, x = r() * W, len = 200 + r() * 500;
      const g = ctx.createLinearGradient(x, 0, x + len, 0);
      g.addColorStop(0, 'rgba(80,140,255,0)'); g.addColorStop(1, 'rgba(160,200,255,0.8)');
      ctx.fillStyle = g; ctx.fillRect(x, y, len, 2 + r() * 3);
    }
    ctx.restore();
  }
  const XR = 1010;
  consoleTitle(ctx, t, ev.ps5_titulo, tss - 0.2, 'PLAYSTATION 5', '2020', '#ffffff', XR, 230);
  datePill(ctx, t, fa('p5a') + 0.2, tss - 0.2, '12 · 11 · 2020 · EUA', XR + 5, 540, '#3d7bff');
  info(ctx, t, fa('p5a') + 2.6, tss - 0.2, 'EM PLENA PANDEMIA', XR, 640, { size: 34, border: '#ff3d5a' });
  info(ctx, t, tss + 0.4, tds - 0.3, 'SSD ULTRARRÁPIDO', W / 2, 150, { size: 44, align: 'center', from: 0, border: '#3d7bff' });
  info(ctx, t, tds + 0.3, ev.ps5_esgotado - 0.2, 'DUALSENSE', XR, 300, { size: 44, border: '#ffffff' });
  info(ctx, t, tds + 0.8, ev.ps5_esgotado - 0.2, 'VIBRAÇÃO HÁPTICA', XR, 410, { size: 34, border: '#7aa2ff' });
  info(ctx, t, tds + 1.2, ev.ps5_esgotado - 0.2, 'GATILHOS ADAPTÁVEIS', XR, 500, { size: 34, border: '#7aa2ff' });
  if (t > ev.ps5_esgotado && t < ev.ps5_30anos - 0.2) {
    const a = 1 - K(t, ev.ps5_30anos - 0.7, ev.ps5_30anos - 0.2);
    [[1250, 330, -0.14], [1550, 560, 0.08], [1180, 760, -0.05]].forEach(([x, y, r], k) =>
      F.stamp(ctx, [{ t: 'ESGOTADO', size: 92 }], x, y, t - (ev.ps5_esgotado + k * 0.38), { color: '#ff3d5a', rot: r, alpha: a, seed: k + 3 }));
    info(ctx, t, ev.ps5_slimpro, ev.ps5_30anos - 0.3, '2023: PS5 SLIM   ·   2024: PS5 PRO', XR, 930, { size: 34 });
  }
  if (t > ev.ps5_30anos - 0.2 && t < ev.ps5_cem - 1.6) {
    const out = ev.ps5_cem - 2.0;
    F.title(ctx, t, { at: ev.ps5_30anos, out, x: XR, y: 260, align: 'left', anim: 'pop', lines: [
      { t: '30 ANOS', size: 150, fill: '#ffffff' },
    ] });
    datePill(ctx, t, ev.ps5_30anos + 0.4, out, '03 · 12 · 2024', XR + 5, 480, '#a0a1a6');
    info(ctx, t, ev.ps5_30anos + 0.9, out, 'EDIÇÃO CINZA EM HOMENAGEM AO PRIMEIRO', XR, 580, { size: 28, border: '#a0a1a6' });
    if (t > ev.ps5_30anos) {
      ctx.save(); ctx.globalAlpha = vis(t, ev.ps5_30anos + 0.4, out);
      M.SIMB.forEach((k, i) => F.drawSymbol(ctx, k, XR + 30 + i * 70, 700, 22, F.SIMB_HEX[k], 7));
      ctx.restore();
    }
  }
  if (t > ev.ps5_cem - 1.6) {
    const x = 460;
    F.counter(ctx, t, ev.ps5_cem - 1.6, 100, x, 400, { size: 220, glow: '#3d7bff', fam: 'Orbitron', depth: 8 });
    F.title(ctx, t, { at: ev.ps5_cem - 1.2, x, y: 520, lines: [{ t: 'MILHÕES', size: 58, fill: '#9fc0ff', weight: 800 }] });
    datePill(ctx, t, ev.ps5_cem - 0.8, Infinity, 'NOVEMBRO DE 2026', x, 680, '#3d7bff', { align: 'center', from: 0 });
    info(ctx, t, ev.ps5_cem + 0.3, Infinity, 'O 4º PLAYSTATION A PASSAR DE 100 MILHÕES', x, 790, { size: 30, align: 'center', from: 0, border: '#ffd400' });
  }
}

// =================================================================== FINAL
const FILA = [
  ['ps1', M.buildPS1, '1994', 0x2ee6a8], ['ps2', M.buildPS2, '2000', 0x3d6bff], ['ps3', M.buildPS3, '2006', 0xff3346],
  ['ps4', M.buildPS4, '2013', 0x2f6bff], ['ps5', M.buildPS5, '2020', 0xffffff],
];
const GAP = 5.2;
function initFinal() {
  const s = T.newScene(0.5);
  const L = T.studioLights(s, { rim: 0x5b8cff, rimI: 45, key: 1.2 });
  const itens = FILA.map(([id, b, ano, cor], i) => {
    const g = new THREE.Group();
    const ped = M.buildPedestal(2.2, cor);
    g.add(ped);
    const obj = b();
    if (id === 'ps4') obj.scale.setScalar(0.85);
    if (id === 'ps5') obj.scale.setScalar(0.72);
    g.add(obj);
    g.position.x = i * GAP;
    s.add(g);
    return { g, ped, obj, ano };
  });
  const vazio = M.buildPedestal(2.2, 0xffffff);
  vazio.position.x = 5 * GAP;
  s.add(vazio);
  const spot = new THREE.SpotLight(0xffffff, 0, 30, 0.35, 0.6, 1.2);
  spot.position.set(5 * GAP, 9, 3);
  spot.target.position.set(5 * GAP, 0, 0);
  s.add(spot, spot.target);
  C.final = { s, L, itens, vazio, spot, cam: T.camera(32) };
}
function coracao(u) {
  // curva do coração (u em 0..1)
  const a = u * Math.PI * 2;
  return [16 * Math.pow(Math.sin(a), 3), -(13 * Math.cos(a) - 5 * Math.cos(2 * a) - 2 * Math.cos(3 * a) - Math.cos(4 * a))];
}
function final(ctx, t) {
  const f = C.final, c = cen('final'), S = c.ini;
  F.gradientBg(ctx, '#141a30', '#000000', W / 2, H * 0.45, W * 0.75);
  F.particles(ctx, t, 61, { n: 50, alpha: 0.4 });
  const prox = K(t, ev.proximo, ev.proximo + 0.8);
  const cor = K(t, ev.coracao, ev.coracao + 0.8);
  // câmera: passeio do PS1 ao PS5, depois mostra a fila toda e o pedestal vazio
  const passeio = K(t, S, ev.total - 0.2, easeInOutCubic);
  const abre = K(t, ev.total - 0.4, ev.total + 1.6, easeInOutCubic);
  let alvoX = lerp(-1, 4 * GAP + 1, passeio);
  alvoX = lerp(alvoX, 2.5 * GAP, abre);
  alvoX = lerp(alvoX, 4.4 * GAP, prox * 0.9);
  let dist = lerp(9.5, 30, abre);
  dist = lerp(dist, 20, prox);
  const yaw = lerp(-0.45, -0.08, abre) + Math.sin(t * 0.2) * 0.03;
  T.orbit(f.cam, v3(alvoX, 1.2, 0), dist, yaw, lerp(0.22, 0.2, abre));
  offset(f.cam, 0, lerp(lerp(0, 60, abre), -70, prox * (1 - cor)));
  f.itens.forEach((it, i) => { it.obj.rotation.y = Math.sin(t * 0.4 + i) * 0.25 + 0.35; });
  f.L.key.intensity = 2.2 * (1 - prox * 0.75);
  f.L.amb.intensity = 0.5 * (1 - prox * 0.7);
  f.spot.intensity = prox * 260;
  T.draw3D(ctx, f.s, f.cam, 1.0 - cor * 0.45);
  F.bloom(ctx, T.renderer.domElement, 0.35);
  // anos embaixo de cada console
  const aAnos = (1 - K(t, ev.proximo - 0.2, ev.proximo + 0.3)) * K(t, S + 0.5, S + 1.2);
  if (aAnos > 0) f.itens.forEach((it) => {
    const [x, y, z] = T.toScreen(it.g, f.cam, [0, -0.25, 2.3]);
    if (z > 1) return;
    ctx.save(); ctx.globalAlpha = aAnos; ctx.font = F.font(abre > 0.5 ? 34 : 52, 900, 'Orbitron'); ctx.textAlign = 'center';
    ctx.fillStyle = '#fff'; ctx.shadowColor = '#000'; ctx.shadowBlur = 12; ctx.fillText(it.ano, x, y + 40); ctx.restore();
  });
  // interrogação no pedestal vazio
  if (prox > 0) {
    const [x, y] = T.toScreen(f.vazio, f.cam, [0, 2.2, 0]);
    ctx.save(); ctx.globalAlpha = prox * (1 - cor * 0.85);
    ctx.translate(x, y + Math.sin(t * 2) * 8);
    F.text3D(ctx, '?', 0, 0, { size: 260, fill: '#ffffff', glow: '#9fc0ff', depth: 10 });
    ctx.restore();
  }
  // textos
  F.title(ctx, t, { at: ev.total, out: ev.proximo - 0.2, y: 120, anim: 'pop', lines: [{ t: '5 CONSOLES', size: 96 }] });
  if (t > ev.total + 0.3 && t < ev.proximo) {
    ctx.save(); ctx.globalAlpha = 1 - K(t, ev.proximo - 0.4, ev.proximo);
    F.counter(ctx, t, ev.total + 0.4, 560, W / 2 - 40, H - 200, { size: 140, prefix: '+', glow: '#5b8cff', fam: 'Orbitron', depth: 6 });
    F.title(ctx, t, { at: ev.total + 0.8, y: H - 110, lines: [{ t: 'MILHÕES DE CONSOLES VENDIDOS', size: 46, fill: '#9fc0ff', weight: 800 }] });
    ctx.restore();
  }
  F.title(ctx, t, { at: ev.proximo + 0.2, out: ev.coracao - 0.2, x: 120, y: 165, align: 'left', anim: 'rise', stagger: 0.25, lines: [
    { t: 'E O PRÓXIMO CAPÍTULO…', size: 72 }, { t: 'JÁ ESTÁ SENDO ESCRITO.', size: 72, fill: '#9fc0ff' },
  ] });
  // coração de símbolos
  if (cor > 0) {
    F.fadeBlack(ctx, cor * 0.35);
    const n = 44, cx = W / 2, cy = H * 0.36, sc = 15.5;
    const r = rng(9);
    for (let i = 0; i < n; i++) {
      const [hx, hy] = coracao(i / n);
      const kind = M.SIMB[i % 4];
      const x0 = r() * W, y0 = H + 100 + r() * 300;
      const ti = ev.coracao + (i / n) * 0.6;
      const q = easeOutCubic(clamp((t - ti) / 1.0));
      const x = lerp(x0, cx + hx * sc, q), y = lerp(y0, cy + hy * sc, q);
      const pul = 1 + 0.06 * Math.sin((t - ev.coracao) * 6);
      ctx.save();
      ctx.globalAlpha = clamp((t - ti) / 0.3);
      ctx.shadowColor = F.SIMB_HEX[kind]; ctx.shadowBlur = 20;
      F.drawSymbol(ctx, kind, cx + (x - cx) * pul, cy + (y - cy) * pul, 16, F.SIMB_HEX[kind], 5);
      ctx.restore();
    }
    F.title(ctx, t, { at: fa('f3'), y: H * 0.64, anim: 'pop', lines: [{ t: 'QUAL FOI O SEU PRIMEIRO PLAYSTATION?', size: 70 }] });
    F.title(ctx, t, { at: fa('f3') + 1.4, y: H * 0.64 + 100, anim: 'pop', lines: [{ t: 'COMENTA AÍ!', size: 60, fill: '#ffd400' }] });
    F.title(ctx, t, { at: fe('f3') + 0.5, y: H * 0.64 + 190, anim: 'rise', lines: [{ t: 'DE UM FÃ, DE CORAÇÃO', size: 40, fill: '#ff6ad5', weight: 800, tracking: 6 }] });
  }
  if (t > ev.aviso) {
    ctx.save();
    ctx.globalAlpha = 0.75 * K(t, ev.aviso, ev.aviso + 0.6);
    ctx.font = F.font(24, 700); ctx.textAlign = 'center'; ctx.fillStyle = '#c9cfe0';
    ctx.fillText('Vídeo de fã, sem vínculo com a Sony. PlayStation é marca da Sony Interactive Entertainment.', W / 2, H - 44);
    ctx.restore();
  }
  F.fadeBlack(ctx, K(t, TL.duracao - 1.0, TL.duracao - 0.05));
}

// =================================================================== montagem
const SCENES = { gancho, origem, ps1, ps2, portateis, ps3, ps4, ps5, final };
export async function init(tl) {
  TL = tl;
  ev = TL.ev;
  F.initFx();
  initGancho(); initOrigem(); initPS1(); initPS2(); initPortateis(); initPS3(); initPS4(); initPS5(); initFinal();
  const c = (id) => cen(id).ini;
  ANOS.push([c('origem'), 1988], [ev.ces, 1991], [c('ps1'), 1994], [ev.ps1_palco, 1995], [c('ps2'), 2000], [ev.psp, 2004],
    [c('ps3'), 2006], [c('ps4'), 2013], [c('ps5'), 2020], [ev.ps5_30anos, 2024], [ev.ps5_cem - 1.6, 2026]);
  ANOS.sort((a, b) => a[0] - b[0]);
}
export async function frame(ctx, t) {
  const cena = TL.cenas.find((c) => t >= c.ini && t < c.fim) ?? TL.cenas[TL.cenas.length - 1];
  ctx.save();
  SCENES[cena.id](ctx, t);
  ctx.restore();
  hudAno(ctx, t);
  for (const tc of TL.transicoes) F.symbolSweep(ctx, t, tc);
  F.finish(ctx, t, { scan: cena.id === 'ps1' ? 0.5 : 0, grain: 0.05 });
  F.fadeBlack(ctx, 1 - K(t, 0, 0.5));
}
