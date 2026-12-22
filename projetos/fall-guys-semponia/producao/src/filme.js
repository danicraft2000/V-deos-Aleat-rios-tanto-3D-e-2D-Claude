// Linha do tempo do trailer: junta os atos, as legendas, as barras de cinema e o acabamento.
import { W, H, clamp, smooth, E } from './nucleo.js';
import { barras, bloom, legenda } from './fx.js';
import { ATO1 } from './ato1.js';
import { ATO2 } from './ato2.js';
import { ATO3 } from './ato3.js';
import { FINAL } from './final.js';

export const FPS = 60;
export const ATOS = [ATO1, ATO2, ATO3, FINAL];
let t0 = 0;
export const CENAS = ATOS.flat().map((c) => {
  const q = { ...c, ini: t0, fim: t0 + c.dur };
  t0 += c.dur;
  return q;
});
export const DURACAO = t0;

/** legendas: [início, fim, quem, texto] */
const D = 'DANICRAFT2000',
  A = 'AMONGO',
  N = 'NARRADOR',
  J = 'JORNAL';
export const LEGENDAS = [
  [1.35, 4.2, N, 'Era só mais uma noite... em São Paulo.'],
  [11.9, 13.55, J, 'Atenção! Plantão urgente!'],
  [13.55, 16.42, J, 'O jogo Fall Guys está sendo hackeado agora mesmo!'],
  [17.3, 18.4, D, 'O quê?!'],
  [19.85, 21.5, D, 'Ué... acabou a luz?'],
  [24.25, 26.7, A, 'O jogo agora é meu! E você vem comigo!'],
  [26.75, 28.1, A, 'Rá! Rá! Rá! Rá!'],
  [31.8, 33.4, D, 'NÃÃÃO!'],
  [36.12, 37.5, D, 'AAAAAH!'],
  [45.22, 46.4, D, 'Bora, gente!'],
  [48.05, 48.9, A, 'Rá! Rá!'],
  [52.45, 53.6, A, 'Muito fácil!'],
  [58.95, 59.75, D, 'Ih, ferrou!'],
  [64.95, 66.0, A, 'Tchau, tchau!'],
  [66.45, 67.44, D, 'NÃÃÃO!'],
  [71.0, 73.3, D, 'Eu só quero voltar pra casa.'],
  [75.55, 76.98, D, 'Agora, é a minha vez!'],
  [77.02, 78.16, D, 'Modo cachorro...'],
  [78.2, 79.2, D, '...ativar!'],
  [89.15, 90.2, A, 'Impossível!'],
  [94.35, 95.38, A, 'Ei! Sai daqui!'],
  [95.4, 96.12, D, 'Acabou!'],
  [96.6, 97.75, A, 'NÃÃÃO!'],
  [98.6, 100.4, D, 'Eu vou voltar pra casa!'],
];
/** altura das barras de cinema */
export const alturaBarras = (T) => 90 * (1 - E.io(clamp((T - 82.25) / 0.5)));

export function quadro(g, canvas, T) {
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.globalAlpha = 1;
  g.globalCompositeOperation = 'source-over';
  g.fillStyle = '#000';
  g.fillRect(0, 0, W, H);
  const c = CENAS.find((q) => T >= q.ini && T < q.fim) ?? CENAS[CENAS.length - 1];
  g.save();
  c.f(g, canvas, T - c.ini, T);
  g.restore();
  bloom(g, canvas, c.bloom ?? 0.2, 8, 1);
  barras(g, alturaBarras(T));
  for (const [a, b, q, s] of LEGENDAS) if (T >= a && T < b) legenda(g, q, s, smooth((T - a) * 9) * smooth((b - T) * 9), a > 82.5);
}
