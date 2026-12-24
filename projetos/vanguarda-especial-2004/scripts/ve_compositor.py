"""Compositor da vinheta. Refaz a montagem de 2004 em camadas, de baixo para cima:

  1. FUNDO: raios coloridos que saem das letras, ocas e abertas na frente: um zoom radial curto, quatro zooms maiores feitos sobre
     ele e dois brilhos difusos, cada um com a sua forca animada
  2. LETRAS: VANGUARDA renderizada em 3D sobre a imagem que gera os raios (as mesmas letras, solidas), que por isso aparece
     atraves do vidro das laterais. A colagem usa alfa "reto": a cor e multiplicada pelo alfa mais uma vez. Era um engano comum de
     montagem em 2004, e o original so se explica assim (o vidro sobre o fundo e mais apagado do que sobre o metal). Aqui isso vale
     so dentro do contorno da letra, para o recorte continuar limpo em 4K
  3. RAIOS DOURADOS, em duas camadas independentes que passam por cima de VANGUARDA:
       a) da palavra ESPECIAL: bloco branco-rosado e riscos que abrem para a esquerda
       b) do ultimo A: branco cheio na haste e na travessa, halo laranja e um veu avermelhado na tela inteira
     Sobre o branco de VANGUARDA (canal BRANCO) so passa uma parte delas, para o branco nao ficar rosado; D e o ultimo A, que se apagam
     no clarao, recebem tudo. Cada uma tem o seu ponto de luz, preso ao letreiro, que anda devagar (o "source point" animado dos efeitos de raios de
     2004), e a sua escala de cor pela intensidade (vermelho > laranja > branco).
  4. OURO: a palavra ESPECIAL e, por cima dela, o ultimo A. Cada um e uma imagem solida que aparece por inteiro (nao se ve uma
     letra atraves da outra), com a mesma curva de entrada
  5. SAIDA

O programa de 2004 misturava as camadas na escala de video (sRGB), nao em luz linear. Aqui a conta e a mesma: os materiais
ja saem na escala de video e a cena usa a transformacao de cor "Raw", que grava os valores sem converter.
Os numeros vem de dados/raios.json, medidos quadro a quadro no original."""
import bpy, json, os
import ve_camera
from ve_nos import Nos
from ve_curvas import anima, valor

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RW, RH = 960, 540                    # os raios sao calculados neste tamanho e ampliados: mesmo resultado em 720p e em 4K
BORDA = {'Extension X': 'Extend', 'Extension Y': 'Extend'}   # ao mudar de tamanho, repete o ultimo pixel; sem isso a borda da tela escurece
CAMADAS = ('LETRAS', 'OURO', 'OURO_A', 'FONTE_RAIOS', 'FONTE_OURO')


class Comp(Nos):
    def rl(s, cena, camada): return s.no('CompositorNodeRLayers', camada, scene=cena, layer=camada).outputs

    def zoom(s, im, centro, escala, amostras, nome=None):
        """media de 2^amostras+1 copias da imagem, ampliadas de 1 ate 'escala' em volta do centro"""
        return s.no('CompositorNodeDBlur', nome or 'raio x%.2f' % escala, {'Image': im, 'Samples': amostras, 'Center': centro, 'Scale': escala}).outputs[0]

    def cascata(s, fonte, centro, raios):
        """raios = [[entrada, escala, amostras], ...]; entrada -1 = fonte, ou o indice de um raio anterior: o zoom de um zoom
        termina suave e nao mostra as copias"""
        Z = []
        for q, e, n in raios: Z.append(s.zoom(fonte if q < 0 else Z[q], centro, e, n))
        return Z

    def reduz(s, im): return s.no('CompositorNodeScale', 'reduz para %dx%d' % (RW, RH), {'Image': im, 'Type': 'Absolute', 'X': float(RW), 'Y': float(RH), 'Interpolation': 'Anisotropic', **BORDA}).outputs[0]

    def amplia(s, im): return s.no('CompositorNodeScale', 'amplia para o render', {'Image': im, 'Type': 'Render Size', 'Frame Type': 'Stretch', 'Interpolation': 'Bicubic', **BORDA}).outputs[0]

    def desfoca(s, im, sigma, nome=None): return s.no('CompositorNodeBlur', nome or 'desfoque', {'Image': im, 'Size': (3. * sigma, 3. * sigma), 'Type': 'Fast Gaussian'}).outputs[0]

    def sobre(s, camada, fundo, nome, entrada):
        """poe a camada 3D (alfa ja multiplicado) sobre o fundo, na escala de video; entrada = opacidade da camada inteira"""
        return s.vet('ADD', s.vet('SCALE', camada['Image'], entrada), s.vet('SCALE', fundo, s.mat('SUBTRACT', 1., s.mat('MULTIPLY', camada['Alpha'], entrada))), nome=nome)

    def cola_reta(s, camada, opaca, contorno, fundo, nome):
        """letra de vidro sobre a letra opaca (as duas tem o mesmo contorno) e tudo isso sobre o fundo"""
        t = s.mat('DIVIDE', camada['Alpha'], s.mat('MAXIMUM', contorno, .0001), nome='alfa dentro do contorno', limita=True)
        letra = s.vet('ADD', s.vet('SCALE', camada['Image'], t, nome='alfa reto: cor x alfa'), s.vet('SCALE', opaca, s.mat('SUBTRACT', 1., t)), nome='vidro sobre a letra opaca')
        return s.vet('ADD', letra, s.vet('SCALE', fundo, s.mat('SUBTRACT', 1., contorno)), nome=nome)

    def curva(s, nome, c, degrau=False):
        v = s.no('ShaderNodeValue', nome); anima(v.outputs[0], 'default_value', c, degrau=degrau); return v.outputs[0]

    def centro(s, nome, c): return s.junta(s.curva(nome + ': x', [(q, x) for q, x, y in c]), s.curva(nome + ': y', [(q, 1. - y) for q, x, y in c]))

    def soma(s, imagens, curvas, nome):
        """soma das imagens, cada uma com a sua forca animada; curvas = [(titulo, curva), ...]"""
        t = None
        for im, (n, c) in zip(imagens, curvas): v = s.vet('SCALE', im, s.curva('%s: %s' % (nome, n), c)); t = v if t is None else s.vet('ADD', t, v)
        return t


def ponto_na_tela(ponto, quadros):
    """trajeto na tela (x, y de 0 a 1, y para baixo) de um ponto do plano do letreiro. ponto = [[quadro, x, y], ...]"""
    cv, _ = ve_camera.carregar(); x, y = ([[p[0], p[k]] for p in ponto] for k in (1, 2)); return [(q,) + ve_camera.projeta(cv, (valor(x, q), valor(y, q), 0.), q) for q in quadros]


def rampa(no, pos, cores, opac):
    """escala de cor pela intensidade; devolve o fator que recupera cores acima de 1 (a rampa do Blender guarda ate 1)"""
    mx = max(1., max(max(c) for c in cores)); cr = no.color_ramp; cr.interpolation = 'LINEAR'; e = cr.elements
    while len(e) > 1: e.remove(e[-1])
    for k, (p, c, a) in enumerate(zip(pos, cores, opac)): q = e[0] if k == 0 else e.new(p); q.position = p; q.color = tuple(v / mx for v in c) + (a,)
    return mx


def criar(cena, R=None, largura=RW):
    """largura: tamanho em que os raios sao calculados"""
    global RW, RH
    RW, RH = largura, largura * 9 // 16; R = R or json.load(open(os.path.join(RAIZ, 'dados', 'raios.json'), encoding='utf-8')); nt = bpy.data.node_groups.new('COMPOSITOR', 'CompositorNodeTree'); cena.compositing_node_group = nt; nt.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); N = Comp(nt, 220); F = R['fundo']; O = R['ouro']; K = lambda: len(nt.nodes)
    # 1. fundo
    k = K(); fonte = N.rl(cena, 'FONTE_RAIOS'); src = N.reduz(fonte['Image']); c = N.centro('centro dos raios coloridos', F['centro']); b = N.zoom(src, c, *F['base']); Z = [b] + [N.zoom(b, c, e, n) for e, n in F['zooms']] + [N.desfoca(src, g * RW, 'brilho %.3f' % g) for g in F['brilhos']]
    fundo = N.amplia(N.vet('MINIMUM', N.soma(Z, list(F['forca'].items()), 'fundo'), (1, 1, 1), nome='satura no branco')); N.moldura('1. FUNDO: raios coloridos das laterais', k)
    # 2. letras
    k = K(); letras = N.rl(cena, 'LETRAS'); im = N.cola_reta(letras, N.vet('SCALE', fonte['LETRA_OPACA'], N.curva('letra opaca: entrada', R['letra_opaca'])), fonte['Alpha'], fundo, 'VANGUARDA sobre o fundo'); N.moldura('2. LETRAS 3D', k)
    # 3. raios dourados (na fonte: vermelho = ESPECIAL, verde = ultimo A)
    k = K(); src = N.desfoca(N.reduz(N.vet('MINIMUM', N.rl(cena, 'FONTE_OURO')['Image'], (1, 1, 1), nome='junta as letras sobrepostas')), O['suaviza'] * RW, 'suaviza a fonte'); N.moldura('3. RAIOS DOURADOS: fonte', k); topo = O['intensidade'][-1]
    veu = N.curva('quanto do veu fica sobre o branco', json.load(open(os.path.join(RAIZ, 'dados', 'acabamentos.json'), encoding='utf-8'))['branco']['veu']); passa = N.mat('SUBTRACT', 1., N.mat('MULTIPLY', letras['BRANCO'], N.mat('SUBTRACT', 1., veu)), nome='raios sobre o branco')
    for canal, chave, nome in ((0, 'palavra', 'palavra'), (1, 'a', 'ultimo A')):
        k = K(); D = O[chave]; c = N.centro('ponto de luz: ' + nome, ponto_na_tela(D['centro'], range(236, 361, 2))); Z = N.cascata(src, c, D['raios']) + [N.desfoca(src, s * RW, 'brilho') for s in D['brilhos']]
        t = N.separa(N.amplia(N.soma(Z, [('raio x%.2f' % e, f) for (q, e, n), f in zip(D['raios'], D['forca'])] + [('brilho', f) for f in D['forca'][len(D['raios']):]], nome)))[canal]
        if 'veu' in D: t = N.mat('ADD', t, N.curva(nome + ': veu na tela inteira', D['veu']))
        rp = N.no('ShaderNodeValToRGB', nome + ': cor e opacidade pela intensidade', {0: N.mat('DIVIDE', t, topo, limita=True)}); mx = rampa(rp, [v / topo for v in O['intensidade']], D['rampa']['cor'], D['rampa']['opacidade']); f = N.mat('MULTIPLY', N.curva(nome + ': entrada da camada', D['opacidade']), passa)
        im = N.vet('ADD', N.vet('SCALE', im, N.mat('SUBTRACT', 1., N.mat('MULTIPLY', rp.outputs[1], f))), N.vet('SCALE', rp.outputs[0], N.mat('MULTIPLY', f, mx)), nome='raios (%s) sobre VANGUARDA' % nome); N.moldura('3. RAIOS DOURADOS: ' + nome, k)
    # 4. ouro
    k = K(); f = N.curva('entrada do ouro', json.load(open(os.path.join(RAIZ, 'dados', 'animacao.json'), encoding='utf-8'))['especial']['opacidade']); im = N.sobre(N.rl(cena, 'OURO'), im, 'ESPECIAL sobre os raios', f); im = N.sobre(N.rl(cena, 'OURO_A'), im, 'ultimo A sobre ESPECIAL', f); N.moldura('4. ESPECIAL e ultimo A em ouro', k)
    # 5. saida
    k = K(); im = N.vet('SCALE', im, N.curva('luz geral', R['luz_geral'], degrau=True)); im = N.vet('MINIMUM', N.vet('MAXIMUM', im, (0, 0, 0)), (1, 1, 1)); im = N.no('CompositorNodeSetAlpha', 'fundo opaco', {'Image': im, 'Alpha': 1., 'Type': 'Replace Alpha'}).outputs[0]; s = N.no('NodeGroupOutput'); nt.links.new(im, s.inputs[0]); N.moldura('5. SAIDA (escala de video)', k); return nt
