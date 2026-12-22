// Renderiza o trailer. Uso:
//   node render.mjs                      -> filme inteiro em build/video.mp4 (sem som)
//   node render.mjs --fotos 1.2,3.4      -> quadros parados em build/teste/
//   node render.mjs --folha 0,36,24      -> folha de contato (início, fim, quantos quadros)
//   node render.mjs --trecho 10,15 --rapido -> trecho em 960x540 para conferir movimento
import fs from 'node:fs';
import path from 'node:path';
import { spawn, fork } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { createCanvas, W, H } from './src/nucleo.js';
import { quadro, CENAS, DURACAO, FPS } from './src/filme.js';

const AQUI = path.dirname(fileURLToPath(import.meta.url)),
  B = path.join(AQUI, 'build'),
  args = process.argv.slice(2);
const val = (n) => {
    const i = args.indexOf(n);
    return i >= 0 ? args[i + 1] : null;
  },
  tem = (n) => args.includes(n);
fs.mkdirSync(path.join(B, 'teste'), { recursive: true });
fs.mkdirSync(path.join(B, 'partes'), { recursive: true });

async function fotos() {
  const c = createCanvas(W, H),
    g = c.getContext('2d');
  for (const t of val('--fotos').split(',').map(Number)) {
    const a = Date.now();
    quadro(g, c, t);
    c.data();
    const ms = Date.now() - a,
      arq = path.join(B, 'teste', `t${t.toFixed(2)}.jpg`);
    fs.writeFileSync(arq, await c.encode('jpeg', 90));
    console.log(arq, ms + 'ms');
  }
}
async function folha() {
  const [a, b, n] = val('--folha').split(',').map(Number),
    col = +(val('--col') ?? 4),
    lw = +(val('--larg') ?? 480),
    lh = (lw * 9) / 16,
    lin = Math.ceil(n / col),
    f = createCanvas(col * lw, lin * lh),
    q = f.getContext('2d'),
    c = createCanvas(W, H),
    g = c.getContext('2d');
  let tot = 0;
  for (let i = 0; i < n; i++) {
    const t = a + ((b - a) * (i + 0.5)) / n,
      z = Date.now();
    quadro(g, c, t);
    c.data();
    tot += Date.now() - z;
    q.drawImage(c, (i % col) * lw, Math.floor(i / col) * lh, lw, lh);
    q.font = '20px Fredoka';
    q.fillStyle = '#000';
    q.fillRect((i % col) * lw, Math.floor(i / col) * lh, 64, 24);
    q.fillStyle = '#ff0';
    q.fillText(t.toFixed(2), (i % col) * lw + 6, Math.floor(i / col) * lh + 18);
    q.getImageData(0, 0, 1, 1);
  }
  const arq = path.join(B, 'teste', (val('--nome') ?? 'folha') + '.jpg');
  fs.writeFileSync(arq, await f.encode('jpeg', 88));
  console.log(arq, `${(tot / n).toFixed(0)} ms/quadro`);
}
/** renderiza os quadros [i0, i1) para um arquivo de vídeo */
async function parte(i0, i1, saida, rapido) {
  const w = rapido ? 960 : W,
    h = rapido ? 540 : H,
    fps = rapido ? 30 : FPS,
    passo = FPS / fps,
    c = createCanvas(W, H),
    g = c.getContext('2d'),
    p = rapido ? createCanvas(w, h) : null,
    pg = p?.getContext('2d');
  const ff = spawn(
    'ffmpeg',
    [
      '-y',
      '-loglevel',
      'error',
      '-f',
      'rawvideo',
      '-pix_fmt',
      'rgba',
      '-s',
      `${w}x${h}`,
      '-r',
      String(fps),
      '-i',
      '-',
      '-c:v',
      'libx264',
      '-preset',
      rapido ? 'veryfast' : 'medium',
      '-crf',
      rapido ? '24' : '19',
      '-pix_fmt',
      'yuv420p',
      '-colorspace',
      'bt709',
      '-color_primaries',
      'bt709',
      '-color_trc',
      'bt709',
      '-vf',
      'scale=out_color_matrix=bt709:out_range=tv',
      '-threads',
      '2',
      '-g',
      '120',
      saida,
    ],
    { stdio: ['pipe', 'inherit', 'inherit'] },
  );
  for (let i = i0; i < i1; i += passo) {
    quadro(g, c, i / FPS + 1e-6);
    let d = c;
    if (p) {
      pg.drawImage(c, 0, 0, w, h);
      d = p;
    }
    const buf = Buffer.from(d.data());
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    process.send?.({ i });
  }
  ff.stdin.end();
  await new Promise((r, x) => ff.on('close', (k) => (k ? x(new Error('ffmpeg ' + k)) : r())));
}
async function tudo() {
  const rapido = tem('--rapido'),
    [a, b] = (val('--trecho') ?? `0,${DURACAO}`).split(',').map(Number),
    n0 = Math.round(a * FPS),
    n1 = Math.round(b * FPS),
    nP = +(val('--proc') ?? 4),
    tam = rapido ? 120 : 150,
    partes = [];
  for (let i = n0; i < n1; i += tam) partes.push([i, Math.min(n1, i + tam)]);
  const nome = val('--nome') ?? 'video',
    feitos = new Map(),
    T0 = Date.now(),
    log = path.join(B, 'progresso.txt');
  let prox = 0;
  const conta = () => [...feitos.values()].reduce((x, y) => x + y, 0),
    diz = () => {
      const f = conta(),
        t = (n1 - n0) / (rapido ? 2 : 1),
        s = (Date.now() - T0) / 1000,
        r = f ? (s / f) * (t - f) : 0;
      fs.writeFileSync(
        log,
        `${((f / t) * 100).toFixed(0)}% pronto | ${f} quadros feitos | faltam ${Math.max(0, Math.round(t - f))} | mais uns ${Math.ceil(r / 60)} min\n`,
      );
    };
  await Promise.all(
    Array.from({ length: nP }, async () => {
      while (prox < partes.length) {
        const k = prox++,
          [x, y] = partes[k],
          s = path.join(B, 'partes', `${nome}_${String(k).padStart(4, '0')}.mp4`);
        await new Promise((r, e) => {
          const f = fork(fileURLToPath(import.meta.url), ['--parte', `${x},${y}`, '--saida', s, ...(rapido ? ['--rapido'] : [])]);
          feitos.set(k, 0);
          f.on('message', () => {
            feitos.set(k, feitos.get(k) + 1);
            if (conta() % 20 === 0) diz();
          });
          f.on('exit', (q) => (q ? e(new Error('parte ' + k)) : r()));
        });
      }
    }),
  );
  const l = path.join(B, 'partes', nome + '.txt');
  fs.writeFileSync(l, partes.map((_, k) => `file '${nome}_${String(k).padStart(4, '0')}.mp4'`).join('\n'));
  const s = path.join(B, nome + '.mp4');
  await new Promise((r, e) =>
    spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', l, '-c', 'copy', '-movflags', '+faststart', s], {
      stdio: 'inherit',
    }).on('close', (k) => (k ? e(k) : r())),
  );
  diz();
  console.log(s, `${((Date.now() - T0) / 1000).toFixed(0)}s`);
}
if (tem('--parte')) {
  const [a, b] = val('--parte').split(',').map(Number);
  await parte(a, b, val('--saida'), tem('--rapido'));
  process.disconnect?.();
} else if (tem('--fotos')) await fotos();
else if (tem('--folha')) await folha();
else if (tem('--cenas')) CENAS.forEach((c) => console.log(c.ini.toFixed(2), c.fim.toFixed(2), c.nome));
else await tudo();
