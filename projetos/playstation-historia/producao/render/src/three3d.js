// Base 3D (Three.js): renderizador, materiais, etiquetas em textura, sombra de contato e utilidades.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { W, H, canvas } from './util.js';

export { THREE };
export let renderer, envTex;

export function initThree() {
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setSize(W, H, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.setClearColor(0x000000, 0);
  const pm = new THREE.PMREMGenerator(renderer);
  envTex = pm.fromScene(new RoomEnvironment(), 0.04).texture;
}

export function newScene(envIntensity = 0.65) {
  const s = new THREE.Scene();
  s.environment = envTex;
  s.environmentIntensity = envIntensity;
  return s;
}
export function camera(fov = 30) {
  return new THREE.PerspectiveCamera(fov, W / H, 0.05, 300);
}
/** Renderiza a cena 3D e desenha por cima do canvas 2D. */
export function draw3D(ctx, scene, cam, exposure = 1.0) {
  renderer.toneMappingExposure = exposure;
  renderer.render(scene, cam);
  ctx.drawImage(renderer.domElement, 0, 0);
}

// ------------------------------------------------------------------ materiais
export const mat = {
  plastic: (color, rough = 0.5, o = {}) => new THREE.MeshPhysicalMaterial({
    color, roughness: rough, metalness: 0, clearcoat: o.cc ?? 0, clearcoatRoughness: o.ccr ?? 0.15,
    envMapIntensity: o.env ?? 1, side: o.side ?? THREE.FrontSide, transparent: !!o.transparent, opacity: o.opacity ?? 1,
  }),
  gloss: (color, o = {}) => new THREE.MeshPhysicalMaterial({
    color, roughness: o.rough ?? 0.18, metalness: 0, clearcoat: 1, clearcoatRoughness: o.ccr ?? 0.04, envMapIntensity: o.env ?? 1.3,
  }),
  metal: (color = 0xdddddd, rough = 0.18) => new THREE.MeshStandardMaterial({ color, metalness: 1, roughness: rough }),
  glow: (color, o = {}) => new THREE.MeshBasicMaterial({ color, toneMapped: false, transparent: !!o.transparent, opacity: o.opacity ?? 1, side: o.side ?? THREE.FrontSide }),
  dark: () => new THREE.MeshStandardMaterial({ color: 0x050506, roughness: 0.9 }),
};

// ------------------------------------------------------------------ geometrias
export function rbox(w, h, d, r = 0.03, seg = 3) {
  return new RoundedBoxGeometry(w, h, d, seg, Math.min(r, w / 2 - 1e-4, h / 2 - 1e-4, d / 2 - 1e-4));
}
export function mesh(geo, material, x = 0, y = 0, z = 0, parent = null) {
  const m = new THREE.Mesh(geo, material);
  m.position.set(x, y, z);
  if (parent) parent.add(m);
  return m;
}
export function cyl(r, h, seg = 40) {
  return new THREE.CylinderGeometry(r, r, h, seg);
}
/** Extrusão de um Shape 2D (x, y) deitado: a espessura vai para cima (eixo y). */
export function extrudeFlat(shape, depth, bevel = 0.02, segs = 3, curve = 24) {
  const g = new THREE.ExtrudeGeometry(shape, {
    depth, bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel, bevelSegments: segs, curveSegments: curve,
  });
  g.rotateX(-Math.PI / 2);
  g.translate(0, bevel, 0);
  return g;
}
export function roundedRectShape(w, h, r) {
  const s = new THREE.Shape(), x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y);
  s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  return s;
}

// ------------------------------------------------------------------ texturas desenhadas em canvas
export function canvasTex(w, h, draw, o = {}) {
  const c = canvas(w, h);
  const x = c.getContext('2d');
  draw(x, w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = o.linear ? THREE.NoColorSpace : THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}
/** Etiqueta (texto pequeno) como decalque transparente. */
export function label(text, o = {}) {
  const size = o.size ?? 64, pad = 8;
  const fam = o.fam ?? 'Montserrat', weight = o.weight ?? 700;
  const mc = canvas(8, 8).getContext('2d');
  mc.font = `${weight} ${size}px "${fam}"`;
  const tw = Math.ceil(mc.measureText(text).width) + pad * 2 + (o.tracking ?? 0) * text.length;
  const th = Math.ceil(size * 1.3);
  const tex = canvasTex(tw, th, (x) => {
    x.font = `${weight} ${size}px "${fam}"`;
    x.textBaseline = 'middle';
    x.fillStyle = o.color ?? '#fff';
    if (o.tracking) {
      let cx = pad;
      for (const ch of text) { x.fillText(ch, cx, th / 2); cx += x.measureText(ch).width + o.tracking; }
    } else x.fillText(text, pad, th / 2);
  });
  const hgt = o.height ?? 0.05;
  const geo = new THREE.PlaneGeometry(hgt * (tw / th), hgt);
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, toneMapped: false, opacity: o.opacity ?? 1 }));
  return m;
}
/** Decalque deitado sobre uma superfície horizontal. */
export function labelFlat(text, o = {}) {
  const m = label(text, o);
  m.rotation.x = -Math.PI / 2;
  return m;
}

/** Sombra de contato (mancha escura suave no chão). */
let _shadowTex = null;
export function contactShadow(w, d, opacity = 0.7) {
  if (!_shadowTex) {
    _shadowTex = canvasTex(256, 256, (x) => {
      const g = x.createRadialGradient(128, 128, 0, 128, 128, 128);
      g.addColorStop(0, 'rgba(0,0,0,1)');
      g.addColorStop(0.45, 'rgba(0,0,0,0.65)');
      g.addColorStop(1, 'rgba(0,0,0,0)');
      x.fillStyle = g;
      x.fillRect(0, 0, 256, 256);
    });
  }
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d),
    new THREE.MeshBasicMaterial({ map: _shadowTex, transparent: true, depthWrite: false, opacity }));
  m.rotation.x = -Math.PI / 2;
  m.position.y = 0.002;
  m.renderOrder = -1;
  return m;
}

/** Luzes de estúdio: chave + preenchimento + recorte colorido. */
export function studioLights(scene, o = {}) {
  const amb = new THREE.HemisphereLight(o.sky ?? 0xbfd4ff, o.ground ?? 0x101018, o.amb ?? 0.25);
  scene.add(amb);
  const key = new THREE.DirectionalLight(0xffffff, o.key ?? 1.35);
  key.position.set(4, 7, 6);
  scene.add(key);
  const rim1 = new THREE.PointLight(o.rim ?? 0x4f7bff, o.rimI ?? 30, 30, 1.6);
  rim1.position.set(-6, 2.2, -6);
  scene.add(rim1);
  const rim2 = new THREE.PointLight(o.rim2 ?? o.rim ?? 0x4f7bff, (o.rimI ?? 30) * 0.6, 30, 1.6);
  rim2.position.set(6, 2.0, -5.5);
  scene.add(rim2);
  return { amb, key, rim1, rim2 };
}

/** Posiciona a câmera em órbita ao redor de um alvo. */
export function orbit(cam, target, dist, yaw, pitch, o = {}) {
  cam.position.set(
    target.x + dist * Math.sin(yaw) * Math.cos(pitch),
    target.y + dist * Math.sin(pitch),
    target.z + dist * Math.cos(yaw) * Math.cos(pitch),
  );
  cam.lookAt(target);
  if (o.roll) cam.rotateZ(o.roll);
  if (o.fov && cam.fov !== o.fov) { cam.fov = o.fov; cam.updateProjectionMatrix(); }
}

/** Projeta um ponto 3D para pixels da tela (para pôr textos 2D colados nos objetos). */
const _v = new THREE.Vector3();
export function toScreen(obj, cam, local = [0, 0, 0]) {
  _v.set(...local);
  obj.updateWorldMatrix(true, false);
  obj.localToWorld(_v);
  _v.project(cam);
  return [(_v.x + 1) / 2 * W, (1 - _v.y) / 2 * H, _v.z];
}

/** Opacidade de todos os materiais de um grupo (para aparecer/sumir). */
export function setOpacity(obj, a) {
  obj.traverse((o) => {
    if (!o.material) return;
    for (const m of [].concat(o.material)) {
      if (m.userData.op0 === undefined) { m.userData.op0 = m.opacity; m.userData.tr0 = m.transparent; }
      m.opacity = m.userData.op0 * a;
      const tr = m.userData.tr0 || a < 0.999;
      if (tr !== m.transparent) { m.transparent = tr; m.needsUpdate = true; }
    }
  });
  obj.visible = a > 0.001;
}
