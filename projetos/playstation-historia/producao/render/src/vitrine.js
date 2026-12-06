// Vitrine: renderiza um modelo isolado para conferir com a foto de referência.
import * as T from './three3d.js';
import * as M from './models.js';

const BUILD = {
  ps1: M.buildPS1, ps2: M.buildPS2, ps3: M.buildPS3, ps4: M.buildPS4, ps5: M.buildPS5,
  psp: () => M.buildPortatil('psp'), vita: () => M.buildPortatil('vita'),
  pad1: () => M.buildPad('ps1'), ds4: () => M.buildPad('ds4'), dualsense: () => M.buildPad('dualsense'),
  chip: M.buildChip, proto: M.buildPrototipo, disco: () => M.buildDisc('cd'), dvd: () => M.buildDisc('dvd'),
  caixa: () => M.buildCase('Final Fantasy VII', 'ps1', 3), caixa2: () => M.buildCase('Shadow of the Colossus', 'ps2', 1),
  simbolos: () => { const g = new T.THREE.Group(); M.SIMB.forEach((k, i) => { const s = M.buildSymbol(k, 0.4); s.position.x = (i - 1.5) * 1.1; s.position.y = 0.5; g.add(s); }); return g; },
};
const cache = {};
export function vitrine(ctx, nome, yaw, pitch, dist) {
  if (!cache[nome]) {
    const s = T.newScene();
    T.studioLights(s, { rim: 0x4f7bff });
    const obj = BUILD[nome]();
    s.add(obj);
    const box = new T.THREE.Box3().setFromObject(obj);
    cache[nome] = { s, obj, c: box.getCenter(new T.THREE.Vector3()), r: box.getSize(new T.THREE.Vector3()).length() };
  }
  const { s, c, r } = cache[nome];
  const cam = T.camera(30);
  T.orbit(cam, c, dist ?? r * 1.7, yaw, pitch);
  const g = ctx.createRadialGradient(960, 500, 0, 960, 540, 1100);
  g.addColorStop(0, '#3a3d48'); g.addColorStop(1, '#0a0b0e');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 1920, 1080);
  T.draw3D(ctx, s, cam);
}
