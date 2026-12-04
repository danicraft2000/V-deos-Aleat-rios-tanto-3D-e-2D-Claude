// Núcleo 3D (Three.js): renderizador, luz de estúdio (reflexos), câmera e "bloom" barato.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { W, H, canvas } from './util.js';

export { THREE };
export let renderer, envStudio, envRoom;

// Estúdio escuro com softboxes: dá reflexos bonitos em plástico preto brilhante e metal.
function studioScene() {
  const s = new THREE.Scene();
  const room = new THREE.Mesh(new THREE.SphereGeometry(30, 32, 16),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(0.018, 0.02, 0.028), side: THREE.BackSide }));
  s.add(room);
  const softbox = (w, h, c, pos) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide }));
    m.position.set(...pos);
    m.lookAt(0, 0, 0);
    s.add(m);
  };
  softbox(14, 7, new THREE.Color(3.4, 3.4, 3.5), [0, 14, 3]); // grande, em cima
  softbox(3.2, 16, new THREE.Color(2.4, 2.5, 2.8), [-13, 4, 5]); // faixa à esquerda
  softbox(3.2, 16, new THREE.Color(1.5, 1.8, 2.6), [13, 4, -3]); // faixa fria à direita
  softbox(10, 3, new THREE.Color(1.3, 1.05, 0.8), [0, 0.5, 15]); // rebatedor quente na frente
  softbox(6, 2, new THREE.Color(0.9, 0.9, 1.1), [-6, -6, -10]); // contraluz baixa
  return s;
}

export function initThree() {
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setSize(W, H, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.setClearColor(0x000000, 0);
  renderer.localClippingEnabled = true;
  const pm = new THREE.PMREMGenerator(renderer);
  envStudio = pm.fromScene(studioScene(), 0.02).texture;
  envRoom = pm.fromScene(new RoomEnvironment(), 0.04).texture;
}

export function newScene(env = 'studio') {
  const s = new THREE.Scene();
  s.environment = env === 'room' ? envRoom : env === 'none' ? null : envStudio;
  return s;
}
export function camera(fov = 35) {
  return new THREE.PerspectiveCamera(fov, W / H, 0.05, 300);
}

// "bloom" barato: copia a camada 3D pequena, deixa só o que é claro, desfoca e soma por cima
const _bl = canvas(W / 4, H / 4);
export function bloom(ctx, src, o = {}) {
  const b = _bl.getContext('2d');
  b.clearRect(0, 0, _bl.width, _bl.height);
  b.filter = `brightness(${o.brightness ?? 0.85}) contrast(${o.contrast ?? 3.2}) blur(${o.blur ?? 7}px)`;
  b.drawImage(src, 0, 0, _bl.width, _bl.height);
  b.filter = 'none';
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  ctx.globalAlpha = o.strength ?? 0.55;
  ctx.drawImage(_bl, 0, 0, W, H);
  ctx.restore();
}

/** Renderiza a cena 3D e desenha por cima do canvas 2D. */
export function draw3D(ctx, scene, cam, o = {}) {
  renderer.toneMappingExposure = o.exposure ?? 1.0;
  renderer.render(scene, cam);
  ctx.save();
  ctx.globalAlpha = o.alpha ?? 1;
  ctx.drawImage(renderer.domElement, 0, 0);
  ctx.restore();
  if (o.bloom) bloom(ctx, renderer.domElement, o.bloom === true ? {} : o.bloom);
}

/** Posição na tela (px) de um ponto 3D, para pendurar textos 2D em objetos 3D. */
const _v = new THREE.Vector3();
export function toScreen(obj, cam, offset = [0, 0, 0]) {
  obj.updateWorldMatrix(true, false);
  _v.set(...offset).applyMatrix4(obj.matrixWorld).project(cam);
  return [(_v.x + 1) / 2 * W, (1 - _v.y) / 2 * H, _v.z];
}
export function pointToScreen(p, cam) {
  _v.copy(p).project(cam);
  return [(_v.x + 1) / 2 * W, (1 - _v.y) / 2 * H, _v.z];
}

/** Câmera olhando para um ponto. */
export function aim(cam, pos, target) {
  cam.position.set(...pos);
  cam.lookAt(...target);
  cam.updateMatrixWorld();
}

/** Luzes básicas (chave + recorte + ambiente). */
export function lights(scene, o = {}) {
  const key = new THREE.DirectionalLight(o.keyColor ?? '#ffffff', o.key ?? 2.0);
  key.position.set(...(o.keyPos ?? [-3, 5, 5]));
  const rim = new THREE.DirectionalLight(o.rimColor ?? '#9fc4ff', o.rim ?? 1.6);
  rim.position.set(...(o.rimPos ?? [4, 3, -4]));
  const amb = new THREE.AmbientLight('#ffffff', o.amb ?? 0.15);
  scene.add(key, rim, amb);
  return { key, rim, amb };
}

/** Sombra de contato falsa (degradê radial no chão): barata e suave. */
let _shadowTex = null;
export function contactShadow(w, d, opacity = 0.6) {
  if (!_shadowTex) {
    const c = canvas(256, 256), x = c.getContext('2d');
    const g = x.createRadialGradient(128, 128, 0, 128, 128, 128);
    g.addColorStop(0, 'rgba(0,0,0,1)');
    g.addColorStop(0.45, 'rgba(0,0,0,0.55)');
    g.addColorStop(1, 'rgba(0,0,0,0)');
    x.fillStyle = g;
    x.fillRect(0, 0, 256, 256);
    _shadowTex = new THREE.CanvasTexture(c);
  }
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshBasicMaterial({
    map: _shadowTex, transparent: true, opacity, depthWrite: false, color: '#000',
  }));
  m.rotation.x = -Math.PI / 2;
  m.renderOrder = -1;
  return m;
}

/** Máscara radial para o chão sumir suavemente no fundo (r1 e r2 em fração do lado do plano). */
const _fades = {};
export function fadeMap(r1 = 0.1, r2 = 0.28) {
  const k = `${r1}-${r2}`;
  if (_fades[k]) return _fades[k];
  const c = canvas(256, 256), x = c.getContext('2d');
  const g = x.createRadialGradient(128, 128, 0, 128, 128, 128);
  g.addColorStop(0, '#fff');
  g.addColorStop(Math.min(0.99, r1 * 2), '#fff');
  g.addColorStop(Math.min(1, r2 * 2), '#000');
  g.addColorStop(1, '#000');
  x.fillStyle = g;
  x.fillRect(0, 0, 256, 256);
  return (_fades[k] = new THREE.CanvasTexture(c));
}
export function fadeFloor(mat, r1, r2) {
  mat.alphaMap = fadeMap(r1, r2);
  mat.transparent = true;
  mat.needsUpdate = true;
  return mat;
}

/** Brilho aditivo (sprite plano) para luzes, LEDs e reflexos. */
let _glowTex = null;
export function glowSprite(color = '#ffffff', size = 1, opacity = 1) {
  if (!_glowTex) {
    const c = canvas(128, 128), x = c.getContext('2d');
    const g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, 'rgba(255,255,255,1)');
    g.addColorStop(0.25, 'rgba(255,255,255,0.45)');
    g.addColorStop(1, 'rgba(255,255,255,0)');
    x.fillStyle = g;
    x.fillRect(0, 0, 128, 128);
    _glowTex = new THREE.CanvasTexture(c);
  }
  const s = new THREE.Sprite(new THREE.SpriteMaterial({
    map: _glowTex, color, transparent: true, opacity, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false,
  }));
  s.scale.setScalar(size);
  return s;
}

/** Cone de luz de spot (volumétrico falso). */
export function lightCone(h = 6, r = 2.2, color = '#cfe3ff', opacity = 0.16) {
  const c = canvas(64, 256), x = c.getContext('2d');
  const g = x.createLinearGradient(0, 0, 0, 256);
  g.addColorStop(0, 'rgba(255,255,255,0.9)');
  g.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = g;
  x.fillRect(0, 0, 64, 256);
  const geo = new THREE.CylinderGeometry(0.08, r, h, 48, 1, true);
  geo.translate(0, -h / 2, 0);
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({
    map: new THREE.CanvasTexture(c), color, transparent: true, opacity, blending: THREE.AdditiveBlending,
    depthWrite: false, side: THREE.DoubleSide, toneMapped: false,
  }));
  return m;
}
