"""Junta os quadros renderizados em MP4, com a trilha do video original, e confere cada arquivo.

    python scripts/codificar.py PASTA_DOS_QUADROS --audio VIDEO_ORIGINAL.mp4 [--saida entregas] [--tamanhos 2160,1080,720] [--crf 16]

Sai um H.264 de 8 bits por tamanho, que toca em qualquer aparelho, e mais um HEVC de 10 bits no tamanho maior, com degrades mais
lisos nos escuros (--sem10 dispensa). A pasta tem 0000.png a 0360.png (numero = quadro do video). Tamanhos maiores que os quadros
sao pulados: nada e ampliado. O audio e copiado sem recodificar. Precisa de ffmpeg e ffprobe.
"""
import argparse, json, os, subprocess, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TOTAL, FPS = 361, 30
NOMES = {2160: '4K', 1080: 'FullHD', 720: 'previa_720p'}; NIVEL = {2160: '5.1', 1080: '4.1', 720: '4.0'}


def roda(*c): return subprocess.run(c, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True).stdout


def quadros(pasta):
    """confere se os 361 quadros existem e tem o mesmo tamanho"""
    falta = [i for i in range(TOTAL) if not os.path.exists(os.path.join(pasta, '%04d.png' % i))]
    if falta: sys.exit('Faltam %d quadros: %s' % (len(falta), falta[:20]))
    t = {tuple(map(int, roda('ffprobe', '-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', os.path.join(pasta, '%04d.png' % i)).strip().split(',')[:2])) for i in range(0, TOTAL, 40)}
    if len(t) != 1: sys.exit('Quadros de tamanhos diferentes: %s' % t)
    return t.pop()


def filtro(alt, bits):
    """reduz o tamanho e converte RGB de 16 bits para video BT.709. O zscale difunde o erro de arredondamento e evita faixas nos escuros"""
    w, fim = alt * 16 // 9, 'yuv420p' if bits == 8 else 'yuv420p10le'
    if ' zscale ' in roda('ffmpeg', '-hide_banner', '-filters'): return 'zscale=w=%d:h=%d:filter=lanczos:matrix=709:range=limited:dither=error_diffusion,format=%s' % (w, alt, fim)
    return 'scale=%d:%d:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,format=%s' % (w, alt, fim)


def codifica(pasta, audio, sai, alt, crf, bits=8):
    som = ['-i', audio, '-map', '0:v', '-map', '1:a:0', '-c:a', 'copy', '-t', '%.6f' % (TOTAL / FPS)] if audio else ['-an']
    cod = ['-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf), '-profile:v', 'high', '-level', NIVEL.get(alt, '5.1'), '-x264-params', 'aq-mode=3'] if bits == 8 else ['-c:v', 'libx265', '-preset', 'medium', '-crf', str(crf), '-x265-params', 'log-level=error:aq-mode=3', '-tag:v', 'hvc1']
    roda('ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', '0', '-i', os.path.join(pasta, '%04d.png'), *som, '-frames:v', str(TOTAL), '-vf', filtro(alt, bits), *cod, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', sai)


def confere(sai, alt, com_audio):
    """abre o arquivo pronto, decodifica tudo e compara com o esperado"""
    J = json.loads(roda('ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', sai)); v = next(s for s in J['streams'] if s['codec_type'] == 'video'); a = next((s for s in J['streams'] if s['codec_type'] == 'audio'), None); k = 4 if '10' in v['pix_fmt'] else 1
    y = [float(l.split('=')[1]) / k for l in roda('ffmpeg', '-v', 'error', '-i', sai, '-vf', 'signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-', '-an', '-f', 'null', '-').splitlines() if 'YAVG' in l]
    r = dict(arquivo=os.path.basename(sai), tamanho='%dx%d' % (v['width'], v['height']), quadros=int(v['nb_read_frames']), fps=v['r_frame_rate'], duracao=round(float(v['duration']), 3), codec='%s %s' % (v['codec_name'], v['pix_fmt']), audio=a and '%s %s Hz %d canais %.3f s' % (a['codec_name'], a['sample_rate'], a['channels'], float(a['duration'])), megabytes=round(int(J['format']['size']) / 1e6, 2), luz_media=[round(min(y), 1), round(max(y), 1)], luz_ultimo_quadro=round(y[-1], 1))
    r['ok'] = r['tamanho'] == '%dx%d' % (alt * 16 // 9, alt) and r['quadros'] == TOTAL == len(y) and r['fps'] == '%d/1' % FPS and abs(r['duracao'] - TOTAL / FPS) < .01 and (a is not None) == com_audio and max(y) > 60 and y[-1] < 20; return r


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0]); p.add_argument('pasta'); p.add_argument('--audio'); p.add_argument('--saida', default=os.path.join(RAIZ, 'entregas')); p.add_argument('--nome', default='vanguarda_especial_2004'); p.add_argument('--tamanhos', default='2160,1080,720'); p.add_argument('--crf', type=int, default=16); p.add_argument('--sem10', action='store_true'); a = p.parse_args(); os.makedirs(a.saida, exist_ok=True); w, h = quadros(a.pasta); R = []
    T = [(alt, 8) for alt in map(int, a.tamanhos.split(',')) if alt <= h]; T += [] if a.sem10 or not T else [(max(T)[0], 10)]
    for alt, bits in T:
        sai = os.path.join(a.saida, '%s_%s%s.mp4' % (a.nome, NOMES.get(alt, '%dp' % alt), '' if bits == 8 else '_10bits')); codifica(a.pasta, a.audio, sai, alt, a.crf + (0 if bits == 8 else 2), bits); r = confere(sai, alt, bool(a.audio)); R.append(r); print(json.dumps(r, ensure_ascii=False), flush=True)
    json.dump(R, open(os.path.join(a.saida, 'verificacao.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False); sys.exit(0 if R and all(r['ok'] for r in R) else 'Algum arquivo nao passou na conferencia')
