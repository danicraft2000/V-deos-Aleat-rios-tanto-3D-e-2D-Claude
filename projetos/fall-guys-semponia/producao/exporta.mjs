// Escreve build/tempo.json: cenas, efeitos e falas com o tempo absoluto. É o que os scripts de áudio leem.
import fs from 'node:fs';
import { CENAS, DURACAO } from './src/filme.js';
const r = (x) => Math.round(x * 1e4) / 1e4,
  cenas = [],
  sons = [],
  vozes = [];
for (const c of CENAS) {
  cenas.push({ nome: c.nome, ini: r(c.ini), fim: r(c.fim) });
  for (const [t, nome, vol = 1, pan = 0] of c.sons ?? []) sons.push({ t: r(c.ini + t), nome, vol, pan, cena: c.nome });
  for (const [t, nome] of c.vozes ?? []) vozes.push({ t: r(c.ini + t), nome, cena: c.nome });
}
sons.sort((a, b) => a.t - b.t);
vozes.sort((a, b) => a.t - b.t);
fs.mkdirSync('build', { recursive: true });
fs.writeFileSync('build/tempo.json', JSON.stringify({ duracao: r(DURACAO), cenas, sons, vozes }, null, 1));
console.log('build/tempo.json', cenas.length, 'cenas', sons.length, 'efeitos', vozes.length, 'falas', DURACAO.toFixed(2), 's');
