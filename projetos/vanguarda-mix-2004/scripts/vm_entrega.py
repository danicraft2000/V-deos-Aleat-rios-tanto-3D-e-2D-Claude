"""Codifica os quadros renderizados em MP4 (4K, Full HD e 720p) com a trilha original e confere cada arquivo.

    python3 scripts/vm_entrega.py PASTA_DOS_QUADROS [--saida entregas] [--nome vanguarda_mix_2004] [--tamanhos 2160,1080,720] [--crf 16]

Sequencia: 1 a 182 renderizados; 183 a 219 repetem o 182 (logotipo parado); 220 e 221 pretos. Total 221 quadros a 30 fps. Precisa de ffmpeg e ffprobe.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); AUDIO = os.path.join(RAIZ, 'audio', 'trilha_original_sincronia.m4a'); UNICOS, FIM_LOGO, FIM = 182, 219, 221


def roda(*c): return subprocess.run(c, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True).stdout


def ligar(origem, destino):
    """link em vez de copia; o Windows costuma barrar o simbolico, entao tenta o fisico e, por ultimo, copia"""
    for jeito in (os.symlink, os.link, shutil.copyfile):
        try: return jeito(origem, destino)
        except OSError: continue
    sys.exit('Nao consegui preparar o quadro ' + origem)


def sequencia(pasta, tmp):
    falta = [f for f in range(1, UNICOS + 1) if not os.path.exists(os.path.join(pasta, 'q%04d.png' % f))]
    if falta: sys.exit('Faltam %d quadros: %s' % (len(falta), falta[:20]))
    tam = {roda('ffprobe', '-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', os.path.join(pasta, 'q%04d.png' % f)).strip() for f in (1, UNICOS // 2, UNICOS)}
    if len(tam) != 1: sys.exit('Quadros de tamanhos diferentes: %s' % tam)
    w, h = map(int, tam.pop().split(',')); preto = os.path.join(tmp, 'preto.png'); roda('ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=black:s=%dx%d,format=rgb24' % (w, h), '-frames:v', '1', preto)
    for f in range(1, FIM + 1): ligar(preto if f > FIM_LOGO else os.path.abspath(os.path.join(pasta, 'q%04d.png' % min(f, UNICOS))), os.path.join(tmp, 's%04d.png' % f))
    return w, h


def codifica(tmp, sai, alt, crf):
    larg = alt * 16 // 9; nivel = {2160: '5.1', 1080: '4.1', 720: '4.0'}.get(alt, '5.1')
    roda('ffmpeg', '-v', 'error', '-y', '-framerate', '30', '-i', os.path.join(tmp, 's%04d.png'), '-i', AUDIO, '-map', '0:v', '-map', '1:a', '-vf', 'scale=%d:%d:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,format=yuv420p' % (larg, alt), '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf), '-profile:v', 'high', '-level', nivel, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'copy', '-movflags', '+faststart', sai)


def confere(sai, alt):
    """abre o arquivo pronto, decodifica tudo e compara com o esperado"""
    J = json.loads(roda('ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', sai)); v = next(s for s in J['streams'] if s['codec_type'] == 'video'); a = next((s for s in J['streams'] if s['codec_type'] == 'audio'), None)
    y = [float(l.split('=')[1]) for l in roda('ffmpeg', '-v', 'error', '-i', sai, '-vf', 'signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-', '-an', '-f', 'null', '-').splitlines() if 'YAVG' in l]
    r = dict(arquivo=os.path.basename(sai), tamanho='%dx%d' % (v['width'], v['height']), quadros=int(v['nb_read_frames']), fps=v['r_frame_rate'], duracao_video=round(float(v['duration']), 3), codec=v['codec_name'], audio=a and '%s %s Hz %d canais %.3f s' % (a['codec_name'], a['sample_rate'], a['channels'], float(a['duration'])), megabytes=round(int(J['format']['size']) / 1e6, 1), brilho_medio_1_a_219=[round(min(y[:FIM_LOGO]), 1), round(max(y[:FIM_LOGO]), 1)], brilho_220_221=[round(x, 1) for x in y[FIM_LOGO:]])
    r['ok'] = r['tamanho'] == '%dx%d' % (alt * 16 // 9, alt) and r['quadros'] == FIM and r['fps'] == '30/1' and a is not None and abs(r['duracao_video'] - FIM / 30) < .01 and min(y[:FIM_LOGO]) > 17 and max(y[FIM_LOGO:]) < 17; return r


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('quadros'); p.add_argument('--saida', default=os.path.join(RAIZ, 'entregas')); p.add_argument('--nome', default='vanguarda_mix_2004'); p.add_argument('--tamanhos', default='2160,1080,720'); p.add_argument('--crf', type=int, default=16); a = p.parse_args(); os.makedirs(a.saida, exist_ok=True); R = []
    with tempfile.TemporaryDirectory() as tmp:
        w, h = sequencia(a.quadros, tmp)
        for alt in (int(x) for x in a.tamanhos.split(',')):
            if alt > h: print('pulei %dp: os quadros tem so %d linhas' % (alt, h)); continue
            sai = os.path.join(a.saida, '%s_%s.mp4' % (a.nome, {2160: '4K', 1080: 'FullHD', 720: 'previa_720p'}.get(alt, '%dp' % alt))); codifica(tmp, sai, alt, a.crf); R.append(confere(sai, alt)); print(json.dumps(R[-1], ensure_ascii=False), flush=True)
    json.dump(R, open(os.path.join(a.saida, 'verificacao.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False); sys.exit(0 if R and all(r['ok'] for r in R) else 1)
