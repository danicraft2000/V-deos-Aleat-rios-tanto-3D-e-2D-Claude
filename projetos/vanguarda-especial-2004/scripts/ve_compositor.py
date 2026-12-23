"""Compositor da vinheta. Refaz a montagem de 2004 em cinco camadas, de baixo para cima:

  1. FUNDO: raios coloridos que saem das laterais das letras (zoom radial em cascata + brilho largo)
  2. LETRAS: VANGUARDA renderizada em 3D
  3. RAIOS DOURADOS: raios da palavra ESPECIAL e do ultimo A, coloridos pela intensidade (vermelho > laranja > branco).
     Passam por cima de VANGUARDA: sao eles que tingem o metal de laranja e deixam o D "fantasma".
  4. OURO: ESPECIAL e o ultimo A em 3D
  5. GLARE / LENS FLARE do clarao

O programa de 2004 misturava as camadas na escala de video (sRGB), nao em luz linear. Aqui a mistura e feita na mesma
escala e so no fim volta para luz linear, por isso a cena usa a transformacao de cor "Standard".
Os numeros vem de dados/raios.json, medidos quadro a quadro no original."""
import bpy, json, os
from ve_nos import Nos
from ve_curvas import anima

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RW, RH = 960, 540                    # os raios sao calculados neste tamanho e ampliados: mesmo resultado em 720p e em 4K
CAMADAS = ('LETRAS', 'OURO', 'FONTE_RAIOS', 'FONTE_OURO')


class Comp(Nos):
    def rl(s, cena, camada): return s.no('CompositorNodeRLayers', camada, scene=cena, layer=camada).outputs

    def zoom(s, im, centro, escala, amostras, nome=None):
        """media de 2^amostras+1 copias da imagem, ampliadas de 1 ate 'escala' em volta do centro"""
        return s.no('CompositorNodeDBlur', nome or 'raio x%.2f' % escala, {'Image': im, 'Samples': amostras, 'Center': centro, 'Scale': escala}).outputs[0]

    def reduz(s, im): return s.no('CompositorNodeScale', 'reduz para %dx%d' % (RW, RH), {'Image': im, 'Type': 'Absolute', 'X': float(RW), 'Y': float(RH), 'Interpolation': 'Anisotropic'}).outputs[0]

    def amplia(s, im): return s.no('CompositorNodeScale', 'amplia para o render', {'Image': im, 'Type': 'Render Size', 'Frame Type': 'Stretch', 'Interpolation': 'Bicubic'}).outputs[0]

    def desfoca(s, im, sigma, nome=None): return s.no('CompositorNodeBlur', nome or 'desfoque', {'Image': im, 'Size': (3. * sigma, 3. * sigma), 'Type': 'Fast Gaussian'}).outputs[0]

    def cor(s, im, de, para): return s.no('CompositorNodeConvertColorSpace', '%s > %s' % (de, para), {'Image': im}, from_color_space=de, to_color_space=para).outputs[0]

    def video(s, im, alfa):
        """camada 3D (linear, alfa pre-multiplicado) -> cor na escala de video, sem alfa"""
        return s.cor(s.vet('SCALE', im, s.mat('DIVIDE', 1., s.mat('MAXIMUM', alfa, 1e-4))), 'Linear Rec.709', 'sRGB')

    def curva(s, nome, c, degrau=False):
        v = s.no('ShaderNodeValue', nome); anima(v.outputs[0], 'default_value', c, degrau=degrau); return v.outputs[0]

    def centro(s, nome, c): return s.junta(s.curva(nome + ': x', [(q, x) for q, x, y in c]), s.curva(nome + ': y', [(q, 1. - y) for q, x, y in c]))


def rampa(no, pos, cores, opac):
    cr = no.color_ramp; cr.interpolation = 'LINEAR'; e = cr.elements
    while len(e) > 1: e.remove(e[-1])
    for k, (p, c, a) in enumerate(zip(pos, cores, opac)): q = e[0] if k == 0 else e.new(p); q.position = p; q.color = tuple(c) + (a,)


def criar(cena, R=None):
    R = R or json.load(open(os.path.join(RAIZ, 'dados', 'raios.json'), encoding='utf-8')); nt = bpy.data.node_groups.new('COMPOSITOR', 'CompositorNodeTree'); cena.compositing_node_group = nt; nt.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); N = Comp(nt, 220); F = R['fundo']; O = R['ouro']; K = lambda: len(nt.nodes)
    # 1. fundo
    k = K(); src = N.reduz(N.rl(cena, 'FONTE_RAIOS')['Image']); c = N.centro('centro dos raios coloridos', F['centro']); b = N.zoom(src, c, *F['base']); soma = N.vet('SCALE', b, F['pesos'][0])
    for (e, n), p in zip(F['zooms'], F['pesos'][1:]): soma = N.vet('ADD', soma, N.vet('SCALE', N.zoom(b, c, e, n), p))
    fundo = N.vet('ADD', N.vet('SCALE', soma, N.curva('forca dos raios', F['raios'])), N.vet('SCALE', N.desfoca(src, F['brilho_sigma'] * RW, 'brilho largo'), N.curva('forca do brilho largo', F['brilho']))); fundo = N.amplia(N.vet('MINIMUM', fundo, (1, 1, 1), nome='satura no branco')); N.moldura('1. FUNDO: raios coloridos das laterais', k)
    # 2. letras
    k = K(); L = N.rl(cena, 'LETRAS'); im = N.mistura(L['Alpha'], fundo, N.video(L['Image'], L['Alpha']), nome='VANGUARDA sobre o fundo'); N.moldura('2. LETRAS 3D', k)
    # 3. raios dourados (vermelho da fonte = ESPECIAL, verde = ultimo A)
    k = K(); src = N.reduz(N.rl(cena, 'FONTE_OURO')['Image']); c = N.centro('centro dos raios dourados', O['centro']); b = N.zoom(src, c, *O['base']); Z = [N.zoom(b, c, e, n) for e, n in O['zooms']]; H = N.desfoca(src, O['halo_sigma'] * RW, 'halo do A'); total = None
    def nucleo(p):
        v = None
        for im_, q in zip([b] + Z, p):
            if q > 0: w = N.vet('SCALE', im_, q); v = w if v is None else N.vet('ADD', v, w)
        return v
    for nome, im_, ge, ga in (('curto', nucleo(O['curto']), O['curto_especial'], O['curto_a']), ('longo', nucleo(O['longo']), O['longo_especial'], O['longo_a']), ('halo', H, [(0, 0.)], O['halo_a'])):
        w = N.vet('DOT_PRODUCT', im_, N.junta(N.curva('raio %s de ESPECIAL' % nome, ge), N.curva('raio %s do A' % nome, ga), 0.)); total = w if total is None else N.mat('ADD', total, w)
    total = N.amplia(total); rp = N.no('ShaderNodeValToRGB', 'cor e opacidade pela intensidade', {0: N.mat('DIVIDE', total, O['intensidade'][-1])}); rampa(rp, [v / O['intensidade'][-1] for v in O['intensidade']], O['cor'], O['opacidade']); im = N.mistura(N.mat('MULTIPLY', rp.outputs[1], N.curva('opacidade dos raios dourados', O['forca'])), im, rp.outputs[0], nome='raios sobre VANGUARDA'); N.moldura('3. RAIOS DOURADOS de ESPECIAL e do ultimo A', k)
    # 4. ouro
    k = K(); L = N.rl(cena, 'OURO'); im = N.mistura(L['Alpha'], im, N.video(L['Image'], L['Alpha']), nome='ESPECIAL sobre tudo'); N.moldura('4. ESPECIAL e ultimo A em ouro', k)
    # 6. saida
    k = K(); im = N.vet('SCALE', im, N.curva('luz geral', R['luz_geral'], degrau=True)); im = N.cor(N.vet('MINIMUM', N.vet('MAXIMUM', im, (0, 0, 0)), (1, 1, 1)), 'sRGB', 'Linear Rec.709'); im = N.no('CompositorNodeSetAlpha', 'fundo opaco', {'Image': im, 'Alpha': 1., 'Type': 'Replace Alpha'}).outputs[0]; s = N.no('NodeGroupOutput'); nt.links.new(im, s.inputs[0]); N.moldura('6. SAIDA: escala de video > luz linear', k); return nt
