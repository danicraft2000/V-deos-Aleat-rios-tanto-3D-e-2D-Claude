// Ponto de entrada: carrega tudo e expõe window.__frame(t) -> JPEG (data URL) do quadro no tempo t.
import * as F from './fx.js';
import * as T from './three3d.js';
import { SCENES, prewarm } from './scenes.js';

const tela = document.getElementById('tela');
const ctx = tela.getContext('2d');
let TL, cortes;

window.__init = async () => {
  await Promise.all([600, 700, 800, 900].map((w) => document.fonts.load(`${w} 80px "Montserrat"`)));
  TL = await (await fetch('/producao/timeline.json')).json();
  // cortes com escurecida (as passagens 1->2 e 4->5 são contínuas, sem corte)
  cortes = TL.cenas.slice(1).map((c) => c.ini).filter((c) => ![8.4, 36.0].includes(c));
  F.initFx();
  T.initThree();
  await prewarm();
  return { duracao: TL.duracao, fps: TL.fps };
};

window.__frame = async (t, quality = 0.92) => {
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalAlpha = 1;
  ctx.globalCompositeOperation = 'source-over';
  ctx.filter = 'none';
  ctx.fillStyle = '#000';
  ctx.fillRect(0, 0, 1080, 1920);
  const cena = TL.cenas.find((c) => t >= c.ini && t < c.fim) ?? TL.cenas[TL.cenas.length - 1];
  await SCENES[cena.id](ctx, t, t - cena.ini);
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalAlpha = 1;
  ctx.globalCompositeOperation = 'source-over';
  F.dips(ctx, t, cortes);
  F.finish(ctx, t);
  // fim: escurece até o preto
  const fim = (t - (TL.duracao - 1.0)) / 1.0;
  if (fim > 0) { ctx.fillStyle = `rgba(0,0,0,${Math.min(1, fim)})`; ctx.fillRect(0, 0, 1080, 1920); }
  return quality ? tela.toDataURL('image/jpeg', quality) : null;
};
