"""Comparacoes entre a vinheta nova e o video original. So usa o ffmpeg.

    python scripts/comparar.py quadros/3840 --original VIDEO_ORIGINAL.mp4 [--saida comparacoes] [--quadros 20,96,...]

Gera tres arquivos:
  lado_a_lado.mp4        original (4:3) a esquerda e versao nova (16:9) a direita, na mesma altura e com o audio
  sobreposicao.mp4       a versao nova com a metade de cima da faixa central trocada pelo original: mostra se tudo se encaixa
  quadros_chave.jpg      os quadros escolhidos, original em cima e novo embaixo, com os niveis do original corrigidos

Os arquivos mostram o video original, por isso a pasta comparacoes/ fica fora do repositorio.
"""
import argparse, os, subprocess
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FPS, TOTAL = 30, 361
LARGO, X0 = 960 / .9862, 639.5 - 486. / .9862          # largura do original em pixels quadrados e posicao dele no quadro 16:9 (em 1280 x 720)
NIVEIS = "lutrgb=r='clip((val-5)*255/185,0,255)':g='clip((val-10)*255/184,0,255)':b='clip((val-4)*255/185,0,255)'"   # preto e branco da captura


def roda(*c): subprocess.run(('ffmpeg', '-v', 'error', '-y') + c, check=True)


def texto(t, x, y, tam): return "drawtext=font=Sans:text='%s':x=%s:y=%s:fontsize=%d:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=8" % (t, x, y, tam)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0]); p.add_argument('pasta'); p.add_argument('--original', required=True); p.add_argument('--saida', default=os.path.join(RAIZ, 'comparacoes')); p.add_argument('--quadros', default='30,84,116,126,140,170,205,240,256,272,290,340'); a = p.parse_args(); os.makedirs(a.saida, exist_ok=True); sai = lambda n: os.path.join(a.saida, n)
    novo = ('-framerate', str(FPS), '-start_number', '0', '-i', os.path.join(a.pasta, '%04d.png')); velho = ('-i', a.original); h264 = ('-frames:v', str(TOTAL), '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart')
    h = 612; w1, w2 = round(LARGO / 720 * h / 2) * 2, round(h * 16 / 9 / 2) * 2
    roda(*velho, *novo, '-filter_complex', "[0:v]scale=%d:%d:flags=lanczos,setsar=1,%s[a];[1:v]scale=%d:%d:flags=lanczos:out_color_matrix=bt709,setsar=1,%s[b];[a][b]hstack,pad=1920:ih:(ow-iw)/2:0,format=yuv420p[v]" % (w1, h, texto('ORIGINAL 2004  4\\:3', 16, 16, 24), w2, h, texto('WIDESCREEN REMASTERED  16\\:9', 16, 16, 24)), '-map', '[v]', '-map', '0:a:0', *h264, sai('lado_a_lado.mp4'))
    e = 1080 / 720; ow = round(LARGO * e / 2) * 2
    roda(*velho, *novo, '-filter_complex', "[0:v]scale=%d:1080:flags=lanczos,setsar=1,%s,crop=%d:540:%d:0,%s[a];[1:v]scale=1920:1080:flags=lanczos:out_color_matrix=bt709,setsar=1[b];[b][a]overlay=%d:0,%s,format=yuv420p[v]" % (ow, NIVEIS, round(944 * e / 2) * 2, round(20 * e), texto('ORIGINAL', 12, 12, 26), round(X0 * e + 20 * e), texto('NOVO', '%d' % round(X0 * e + 20 * e + 12), 1030, 26)), '-map', '[v]', '-map', '0:a:0', *h264, sai('sobreposicao.mp4'))
    Q = [int(q) for q in a.quadros.split(',')]; lw = 480; lh = 270; esc = lh / 720; f = '+'.join('eq(n\\,%d)' % q for q in Q); col = 4; lin = (len(Q) + col - 1) // col
    roda(*velho, *novo, '-filter_complex', "[0:v]select='%s',scale=%d:%d:flags=lanczos,setsar=1,%s,pad=%d:%d:%d:0,%s[a];[1:v]select='%s',scale=%d:%d:flags=lanczos,setsar=1[b];[a][b]vstack,pad=iw+6:ih+10:3:5:color=0x202020,tile=%dx%d[v]" % (f, round(LARGO * esc / 2) * 2, lh, NIVEIS, lw, lh, round(X0 * esc), texto('%{frame_num}', 6, 6, 13).replace("%{frame_num}", 'original'), f, lw, lh, col, lin), '-map', '[v]', '-frames:v', '1', '-q:v', '2', sai('quadros_chave.jpg'))
    for n in ('lado_a_lado.mp4', 'sobreposicao.mp4', 'quadros_chave.jpg'): print(sai(n), '%.1f MB' % (os.path.getsize(sai(n)) / 1e6))
