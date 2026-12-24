"""Codifica os quadros renderizados em MP4 (4K, Full HD e 720p) com a trilha original e confere cada arquivo.

    python scripts/vmt_entrega.py PASTA_DOS_QUADROS [--saida entregas] [--nome vanguarda_motor_2004] [--tamanhos 2160,1080,720] [--crf 16]

Sao 313 quadros a 30 fps (10,433 s).  1-2 e 303-313 sao pretos, como no original.  Precisa de ffmpeg e ffprobe.
O Full HD e o 720p saem do mestre em 4K, reduzido com filtro Lanczos.
"""
import argparse, hashlib, json, os, subprocess, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); AUDIO = os.path.join(RAIZ, 'audio', 'trilha_original_sincronia.m4a'); FIM = 313; PRETOS = [1, 2] + list(range(303, 314))


def roda(*c): return subprocess.run(c, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True).stdout


def sequencia(pasta):
    """confere a pasta antes de codificar: nada faltando, nada vazio e tudo do mesmo tamanho"""
    q = [os.path.join(pasta, 'q%04d.png' % f) for f in range(1, FIM + 1)]; falta = [i + 1 for i, a in enumerate(q) if not os.path.exists(a) or os.path.getsize(a) < 200]
    if falta: sys.exit('Faltam %d quadros: %s' % (len(falta), falta[:20]))
    tam = set()
    for a in q:
        with open(a, 'rb') as h: b = h.read(26)
        if b[:8] != b'\x89PNG\r\n\x1a\n': sys.exit('Nao e PNG: ' + a)
        tam.add((int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big')))
    if len(tam) != 1: sys.exit('Quadros de tamanhos diferentes: %s' % tam)
    return tam.pop()


def codifica(pasta, sai, alt, crf, preset):
    larg = alt * 16 // 9; nivel = {2160: '5.1', 1080: '4.1', 720: '4.0'}.get(alt, '5.1'); marca = ['-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv']
    roda('ffmpeg', '-v', 'error', '-y', '-framerate', '30', '-start_number', '1', '-i', os.path.join(pasta, 'q%04d.png'), '-i', AUDIO, '-map', '0:v', '-map', '1:a', '-frames:v', str(FIM), '-vf', 'scale=%d:%d:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,format=yuv420p' % (larg, alt),
         '-c:v', 'libx264', '-profile:v', 'high', '-level', nivel, '-preset', preset, '-crf', str(crf), '-x264-params', 'aq-mode=3:deblock=-1,-1', *marca, '-c:a', 'copy', '-movflags', '+faststart', sai)


def confere(sai, alt):
    """abre o arquivo pronto, decodifica todos os quadros e compara com o esperado"""
    J = json.loads(roda('ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', sai)); v = next(s for s in J['streams'] if s['codec_type'] == 'video'); a = next((s for s in J['streams'] if s['codec_type'] == 'audio'), None)
    y = [float(l.split('=')[1]) for l in roda('ffmpeg', '-v', 'error', '-i', sai, '-vf', 'signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-', '-an', '-f', 'null', '-').splitlines() if 'YAVG' in l]; pr = [y[f - 1] for f in PRETOS if f <= len(y)]; cl = [y[f - 1] for f in range(8, 303) if f <= len(y)]
    r = dict(arquivo=os.path.basename(sai), tamanho='%dx%d' % (v['width'], v['height']), pixel=v.get('sample_aspect_ratio', '1:1'), quadros=int(v['nb_read_frames']), fps=v['r_frame_rate'], duracao_video=round(float(v['duration']), 3), codec=v['codec_name'], audio=a and '%s %s Hz %d canais %.3f s' % (a['codec_name'], a['sample_rate'], a['channels'], float(a['duration'])),
             megabytes=round(int(J['format']['size']) / 1e6, 1), brilho_medio_8_a_302=[round(min(cl), 1), round(max(cl), 1)], brilho_quadros_pretos=[round(min(pr), 1), round(max(pr), 1)], sha256=hashlib.sha256(open(sai, 'rb').read()).hexdigest())
    r['ok'] = r['tamanho'] == '%dx%d' % (alt * 16 // 9, alt) and r['pixel'] in ('1:1', 'N/A') and r['quadros'] == FIM and r['fps'] == '30/1' and a is not None and abs(r['duracao_video'] - FIM / 30) < .01 and min(cl) > 16.6 and max(pr) < 16.5; return r


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('quadros'); p.add_argument('--saida', default=os.path.join(RAIZ, 'entregas')); p.add_argument('--nome', default='vanguarda_motor_2004'); p.add_argument('--tamanhos', default='2160,1080,720'); p.add_argument('--crf', type=int, default=16); p.add_argument('--preset', default='slow'); a = p.parse_args(); os.makedirs(a.saida, exist_ok=True); R = []; w, h = sequencia(a.quadros)
    for alt in (int(x) for x in a.tamanhos.split(',')):
        if alt > h: print('pulei %dp: os quadros tem so %d linhas' % (alt, h)); continue
        sai = os.path.join(a.saida, '%s_%s.mp4' % (a.nome, {2160: '4K', 1080: 'FullHD', 720: 'previa_720p'}.get(alt, '%dp' % alt))); codifica(a.quadros, sai, alt, a.crf, a.preset); R.append(confere(sai, alt)); print(json.dumps(R[-1], ensure_ascii=False), flush=True)
    json.dump(R, open(os.path.join(a.saida, 'verificacao.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False); sys.exit(0 if R and all(r['ok'] for r in R) else 1)
