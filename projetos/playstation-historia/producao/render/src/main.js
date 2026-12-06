// Ponto de entrada: carrega tudo e expõe window.__frame(t) -> JPEG (data URL) do quadro no tempo t.
import { W, H } from './util.js';
import * as T from './three3d.js';
import { vitrine } from './vitrine.js';

const tela = document.getElementById('tela');
const ctx = tela.getContext('2d');
let TL = null, cenas = null;

window.__init = async () => {
  await Promise.all(['400', '700', '800', '900'].map((w) => document.fonts.load(`${w} 80px "Montserrat"`))
    .concat([document.fonts.load('700 80px "Orbitron"'), document.fonts.load('900 80px "Orbitron"'), document.fonts.load('400 80px "VT323"')]));
  TL = await (await fetch('/producao/timeline.json')).json();
  T.initThree();
  try {
    cenas = await import('./scenes.js');
    await cenas.init(TL);
  } catch (e) { console.warn('cenas ainda não carregadas: ' + e.message); }
  return { duracao: TL.duracao, fps: TL.fps };
};

function reset() {
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalAlpha = 1;
  ctx.globalCompositeOperation = 'source-over';
  ctx.filter = 'none';
  ctx.fillStyle = '#000';
  ctx.fillRect(0, 0, W, H);
}

window.__frame = async (t, quality = 0.92) => {
  reset();
  await cenas.frame(ctx, t);
  return quality ? tela.toDataURL('image/jpeg', quality) : null;
};

window.__vitrine = async (nome, yaw, pitch, dist) => {
  reset();
  vitrine(ctx, nome, yaw, pitch, dist);
  return tela.toDataURL('image/jpeg', 0.9);
};
