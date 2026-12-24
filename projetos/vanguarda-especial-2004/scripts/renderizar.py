"""Renderiza os quadros da vinheta em PNG de 16 bits. Pode parar e continuar depois: os quadros prontos sao pulados.

    python scripts/renderizar.py --largura 1280 --amostras 8 --processos 2
    python scripts/renderizar.py --largura 3840 --amostras 16 --processos 2 --quadros 0:120,200:361
    blender -b -P scripts/renderizar.py -- --largura 1920        (sem o modulo bpy no Python)
    python scripts/renderizar.py --motor eevee --amostras 64      (precisa de placa de video; use 1 processo)

Os arquivos vao para quadros/<largura>/0000.png ... 0360.png (numero = quadro do video original; no Blender e o numero + 1).
Cada quadro e gravado com nome provisorio e so recebe o nome final quando esta inteiro.
"""
import argparse, json, os, subprocess, sys, time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); QUADROS = 361


def opcoes():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]; p = argparse.ArgumentParser(); p.add_argument('--largura', type=int, default=1280); p.add_argument('--amostras', type=int, default=8); p.add_argument('--quadros', default='0:%d' % QUADROS, help='trechos inicio:fim (fim fora) ou quadros soltos, separados por virgula'); p.add_argument('--pasta'); p.add_argument('--processos', type=int, default=1); p.add_argument('--motor', choices=('cycles', 'eevee'), default='cycles', help='cycles = render final; eevee = rapido com placa de video, com um pouco de grao no vidro'); p.add_argument('--fios', type=int, default=0, help='fios por processo (0 = divide os nucleos)'); p.add_argument('--raios', type=int, default=960, help='largura em que o compositor calcula os raios'); p.add_argument('--todas', action='store_true', help='renderiza todas as camadas em todos os quadros (para conferir)'); p.add_argument('--parte', type=int, default=-1, help='uso interno')
    o = p.parse_args(a); o.pasta = o.pasta or os.path.join(RAIZ, 'quadros', str(o.largura)); o.lista = []
    for t in o.quadros.split(','): q = t.split(':'); o.lista += list(range(int(q[0]), int(q[1]))) if len(q) > 1 else [int(q[0])]
    return o


arquivo = lambda o, i: os.path.join(o.pasta, '%04d.png' % i)


def inteiro(f):
    """o PNG existe e termina com o bloco final"""
    if not os.path.exists(f): return False
    with open(f, 'rb') as h: c = h.read(8); h.seek(max(0, os.path.getsize(f) - 12)); return c == b'\x89PNG\r\n\x1a\n' and h.read()[4:8] == b'IEND'


def prepara(cena, o):
    r = cena.render; r.resolution_x, r.resolution_y, r.resolution_percentage = o.largura, o.largura * 9 // 16, 100; cena.cycles.samples = o.amostras; r.engine = 'CYCLES' if o.motor == 'cycles' else 'BLENDER_EEVEE'; cena.eevee.taa_render_samples = o.amostras; im = r.image_settings; im.file_format = 'PNG'; im.color_mode = 'RGB'; im.color_depth = '16'; im.compression = 15
    for vl in cena.view_layers: vl.samples = 3 * o.amostras if vl.name.startswith('OURO') else min(vl.samples or o.amostras, o.amostras)   # o ouro tem muito contraste nas quinas e ocupa pouco da tela
    if o.fios: r.threads_mode = 'FIXED'; r.threads = o.fios


def ligadas(i):
    """camadas de render que fazem falta no quadro i do video. As outras sairiam vazias: desligar poupa tempo e a imagem e igual
    ponto a ponto (conferido com --todas). O ouro so aparece no fim e os raios coloridos so depois que as laterais acendem"""
    from ve_curvas import valor
    d = lambda n: json.load(open(os.path.join(RAIZ, 'dados', n + '.json'), encoding='utf-8')); R, E = d('raios'), d('animacao')['especial']; perto = lambda c: any(abs(valor(c, q)) > 0 for q in (i - 1, i, i + 1))
    L = {'LETRAS'}
    if perto(R['letra_opaca']) or any(perto(c) for c in R['fundo']['forca'].values()): L.add('FONTE_RAIOS')
    if perto(E['opacidade']): L |= {'OURO', 'OURO_A'}
    if perto(R['ouro']['a']['opacidade']) or perto(R['ouro']['palavra']['opacidade']): L.add('FONTE_OURO')
    return L


def trabalha(o):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bpy, montar_cena, ve_compositor
    cena, _, _ = montar_cena.montar(compositor=False); ve_compositor.criar(cena, largura=o.raios); cena.render.use_compositing = True; prepara(cena, o); minha = o.lista if o.parte < 0 else o.lista[o.parte::o.processos]
    for i in minha:
        if inteiro(arquivo(o, i)): continue
        p = os.path.join(o.pasta, '.p%d_%04d.png' % (o.parte, i)); fica = ligadas(i)
        for vl in cena.view_layers: vl.use = o.todas or vl.name in fica
        cena.frame_set(i + 1); cena.render.filepath = p; bpy.ops.render.render(write_still=True)
        if not inteiro(p): raise RuntimeError('quadro %d nao foi gravado' % i)
        os.replace(p, arquivo(o, i))


def acompanha(o):
    """abre os processos, mostra o andamento e reabre os que cairem"""
    os.makedirs(o.pasta, exist_ok=True); n = len(o.lista); prontos = lambda: sum(inteiro(arquivo(o, i)) for i in o.lista); antes = prontos(); t0 = time.time(); fios = o.fios or max(1, (os.cpu_count() or 1) // o.processos); resto = [a for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])]
    abre = lambda k: subprocess.Popen([sys.executable, os.path.abspath(__file__)] + resto + ['--parte', str(k), '--fios', str(fios)], stdout=open(os.path.join(o.pasta, 'processo_%d.log' % k), 'a'), stderr=subprocess.STDOUT)
    P = {k: abre(k) for k in range(o.processos)}; quedas = 0; dito = -1; print('%d de %d quadros ja prontos' % (antes, n), flush=True)
    while P:
        time.sleep(4); f = prontos()
        for k, p in list(P.items()):
            if p.poll() is None: continue
            del P[k]
            if p.returncode and f < n:
                quedas += 1; print('o processo %d caiu (codigo %s), queda %d' % (k, p.returncode, quedas), flush=True)
                if quedas <= 3 * o.processos: P[k] = abre(k)
        pc = 100 * f // n
        if pc // 5 != dito // 5 and f > antes: dito = pc; falta = (n - f) * (time.time() - t0) / (f - antes); print('%d%% pronto: %d de %d quadros, faltam %d; fim por volta de %s UTC' % (pc, f, n, n - f, time.strftime('%H:%M', time.gmtime(time.time() + falta))), flush=True)
    f = prontos(); print('FIM: %d de %d quadros inteiros em %.0f min' % (f, n, (time.time() - t0) / 60), flush=True); sys.exit(0 if f == n else 1)


if __name__ == '__main__':
    o = opcoes(); acompanha(o) if o.parte < 0 and o.processos > 1 else (os.makedirs(o.pasta, exist_ok=True), trabalha(o))
