"""Materiais da vinheta, medidos no video original. As cores saem na ESCALA DE VIDEO (0 a 1, como no programa de 2004):
transparencias, bordas e raios sao somados nessa escala, e por isso a cena usa a transformacao de cor "Raw".

METAL (faces) e METAL_CHANFRO: aceso por luzes pontuais com brilho Blinn, como nos programas de 2004. As posicoes, a forca e o
    foco das luzes foram recuperados do original (dados/luzes.json): um so conjunto explica as faces e os chanfros. Cada luz e um
    Empty da colecao LUZES e um no "LUZ BLINN": arrastar o Empty ou mudar o no muda o brilho na hora. O brilho depende da posicao
    real da camera e de cada ponto, por isso corre pelas letras quando a camera anda.
    Por tras, o metal e escuro com reflexos prateados, como na abertura original. Pela frente ele e BRANCO ACETINADO: as mesmas luzes,
    com os tons, o degrade e os pontos de brilho da esfera branca que o cliente mandou de referencia.
OURO CROMADO: ESPECIAL e o ultimo A, medidos na esfera de ouro que o cliente mandou: reflexo nitido, cores do marrom quase preto ao
    branco-amarelado. Os chanfros guardam as luzes do original (dados/reflexos.json): topo claro, fio brilhante nas quinas. No
    ultimo A so a face e o chanfro viram ouro: as laterais dele continuam a ser o vidro colorido do A de VANGUARDA, que esta no mesmo
    lugar, e por isso o A dourado tem a lateral invisivel (material SEM_LATERAL).
    Os numeros dos dois acabamentos estao em dados/acabamentos.json e os mapas das esferas em texturas/esfera_*.exr.
METAL POR DENTRO: as tampas da letra vistas atraves do vidro, com as suas proprias luzes Blinn; sao elas que dao o brilho
    branco-rosado das laterais do original.
LATERAL: vidro colorido. O arco-iris foi medido por altura, por fora e por dentro da letra. O vidro soma a sua luz e deixa passar
    o que esta atras conforme o angulo: de frente quase tudo, de raspao quase nada.
RAIOS_FONTE e OURO_FONTE: usados so nas camadas que alimentam os raios no compositor. A RAIOS_FONTE tambem grava o canal
    LETRA_OPACA: a letra solida que, no original, aparece atras do vidro (ver ve_compositor).

Nada disso depende de lampadas nem de rebatimentos: o Cycles sai sem ruido e o Eevee da as mesmas cores. No Eevee a transparencia e
sorteada por amostra (DITHERED), a unica forma que acerta a ordem dos vidros sobrepostos; por isso ele precisa de mais amostras.

Propriedades animaveis em cada letra (painel Object > Custom Properties):
    opacidade 0..1   ouro 0..1 (prata -> ouro)   fonte_raios 0..1 (quanto a letra alimenta os raios; o L de ESPECIAL nao emite)
    branco 0..1 (0 = metal claro de 2004, 1 = branco acetinado)   sem_veu 0..1 (1 = os raios laranja quase nao tingem a letra)
"""
import bpy, json, math, os
from ve_nos import Nos, grupo, material

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OURO = (1.0, .655, .245, 1)                 # refletancia medida no ultimo A (linear)


def _dados(nome): return json.load(open(os.path.join(RAIZ, 'dados', nome + '.json'), encoding='utf-8'))


def _imagem(arq):
    im = bpy.data.images.get(arq) or bpy.data.images.load(os.path.join(RAIZ, 'texturas', arq), check_existing=True); im.name = arq; im.colorspace_settings.name = 'Non-Color'
    if not im.packed_file: im.pack()
    return im


def _na_esfera(N, normal):
    """que ponto da esfera de referencia (x para a direita, y para cima, -1 a 1) reflete para a camera a mesma direcao que esta superficie. Muda
    com a camera e com a posicao: por isso o reflexo corre pelas letras quando a camera anda"""
    V = N.no('ShaderNodeNewGeometry').outputs['Incoming']; h = N.separa(N.vet('NORMALIZE', N.vet('ADD', N.vet('REFLECT', N.vet('SCALE', V, -1.), normal, nome='raio refletido'), (0, -1, 0)), nome='inclinacao equivalente')); return N.junta(h[0], h[2], 0.)


def _le_esfera(N, arq, ponto, borda=.93):
    """luz do mapa da esfera nesse ponto. Pontos longe do centro encostam na borda aos poucos, sem corte (borda=None: leitura direta)"""
    if borda: d = N.mat('MAXIMUM', N.vet('LENGTH', ponto), .0001); ponto = N.vet('SCALE', ponto, N.mat('DIVIDE', N.mat('MULTIPLY', N.mat('TANH', N.mat('DIVIDE', d, borda)), borda), d), nome='encosta na borda')
    return N.separa(N.no('ShaderNodeTexImage', arq, {0: N.vet('ADD', N.vet('SCALE', ponto, .5), (.5, .5, 0))}, image=_imagem(arq), extension='EXTEND', interpolation='Cubic').outputs[0])[0]


def branco_acetinado(D):
    """grupo: a luz de 2004 (dados/luzes.json) batendo num branco acetinado como o da esfera de referencia. 'Luz' = soma das luzes medidas no video;
    a curva a leva para a faixa de tons da esfera, o mapa poe o degrade e os dois pontos de brilho dela, e o final satura aos poucos"""
    g = grupo('BRANCO ACETINADO', entradas=(('Normal', 'NodeSocketVector'), ('Luz', 'NodeSocketVector'), ('Ampliacao', 'NodeSocketFloat'))); N = Nos(g); e = N.no('NodeGroupInput').outputs; l = N.mat('MAXIMUM', N.separa(e[1])[1], 0.); q, b, (j, t) = D['luz'], D['brilho'], D['limite']
    tom = N.mat('SUBTRACT', q['teto'], N.mat('MULTIPLY', N.mat('EXPONENT', N.mat('DIVIDE', l, -q['joelho'])), q['queda']), nome='luz de 2004 no branco'); tom = N.mat('ADD', tom, N.mat('MULTIPLY', N.no('ShaderNodeMapRange', 'brilho forte', {0: l, 1: b['de'], 2: b['ate'], 3: 0., 4: 1.}, interpolation_type='SMOOTHSTEP').outputs[0], b['forca']))
    w = N.mat('MULTIPLY', tom, N.mat('DIVIDE', _le_esfera(N, D['mapa'], N.vet('SCALE', _na_esfera(N, e[0]), e[2], nome='amplia o reflexo')), D['neutro']), nome='x degrade da esfera'); w = N.mat('ADD', N.mat('MINIMUM', w, j), N.mat('MULTIPLY', N.mat('TANH', N.mat('DIVIDE', N.mat('MAXIMUM', N.mat('SUBTRACT', w, j), 0.), t - j)), t - j), nome='satura aos poucos')
    s = N.no('NodeGroupOutput'); g.links.new(N.junta(w, w, w), s.inputs[0]); return g


def paleta_do_ouro(D):
    """grupo: cor da esfera de ouro para cada nivel de luz, do marrom quase preto ao branco-amarelado. 'Exposicao' clareia sem estourar"""
    g = grupo('PALETA DO OURO', entradas=(('Luz', 'NodeSocketFloat'), ('Exposicao', 'NodeSocketFloat'))); N = Nos(g); e = N.no('NodeGroupInput').outputs; r = N.no('ShaderNodeValToRGB', 'cores da esfera de ouro', {0: N.mat('DIVIDE', N.mat('MULTIPLY', e[0], e[1]), N.mat('MULTIPLY_ADD', e[0], N.mat('SUBTRACT', e[1], 1.), 1.), nome='exposicao', limita=True)}); cr = r.color_ramp; cr.interpolation = 'LINEAR'; p = cr.elements
    while len(p) > 1: p.remove(p[-1])
    for k, (v, *c) in enumerate(D['paleta']): q = p[0] if k == 0 else p.new(v); q.position = v; q.color = tuple(c) + (1,)
    s = N.no('NodeGroupOutput'); g.links.new(r.outputs[0], s.inputs[0]); return g


def _paleta(N, luz, exposicao=1.):
    q = N.no('ShaderNodeGroup', 'PALETA DO OURO'); q.node_tree = bpy.data.node_groups['PALETA DO OURO']; N.liga(luz, q.inputs[0]); N.liga(exposicao, q.inputs[1]); return q.outputs[0]


def ouro_na_face(D):
    """grupo: ouro cromado nas faces. Uma face plana refletiria so um pedacinho do ambiente; aqui cada letra reflete como se fosse levemente
    curva de cima a baixo (mapa_na_base ate mapa_no_topo), com os riscos de luz inclinados (giro) e correndo na horizontal com a camera"""
    g = grupo('OURO CROMADO: face'); N = Nos(g); a = _atributo(N, 'eh_o_A'); P, A = D['palavra'], D['ultimo_a']; v = lambda k: N.mat('MULTIPLY_ADD', a, A[k] - P[k], P[k], nome=k); h = N.separa(_na_esfera(N, (0, -1, 0))); z = N.separa(N.no('ShaderNodeNewGeometry').outputs['Position'])[2]; t = N.mat('DIVIDE', N.mat('SUBTRACT', z, v('base')), N.mat('SUBTRACT', v('topo'), v('base')), nome='altura na letra')
    x = N.mat('ADD', N.mat('MULTIPLY_ADD', h[0], v('amplia_x'), v('desloca_x')), N.mat('MULTIPLY', N.mat('SUBTRACT', t, .5), v('giro'))); y = N.mat('ADD', N.mat('MULTIPLY_ADD', t, N.mat('SUBTRACT', v('mapa_no_topo'), v('mapa_na_base')), v('mapa_na_base')), N.mat('ADD', h[1], .09)); s = N.no('NodeGroupOutput'); g.links.new(_paleta(N, _le_esfera(N, D['mapa'], N.junta(x, y, 0.)), D['exposicao']), s.inputs[0]); return g


def ouro_na_quina(D):
    """grupo: ouro cromado nos chanfros: um pouco do reflexo da esfera e as luzes medidas no original (topo claro, fio brilhante), na paleta da esfera"""
    g = grupo('OURO CROMADO: quina', entradas=(('Normal', 'NodeSocketVector'), ('Luz', 'NodeSocketVector'))); N = Nos(g); e = N.no('NodeGroupInput').outputs; Q = D['quina']; m = _le_esfera(N, D['mapa'], N.vet('SCALE', _na_esfera(N, e[0]), Q['ampliacao'])); x = D['exposicao']; m = N.mat('DIVIDE', N.mat('MULTIPLY', m, x), N.mat('MULTIPLY_ADD', m, x - 1., 1.))
    l = N.mat('POWER', N.mat('MINIMUM', N.mat('MAXIMUM', N.mat('DIVIDE', N.mat('SUBTRACT', N.vet('DOT_PRODUCT', e[1], (.2126, .7152, .0722)), Q['luz_de']), Q['luz_ate'] - Q['luz_de']), 0.), 1.2), Q['curva'], nome='luz de 2004 na quina'); s = N.no('NodeGroupOutput'); g.links.new(_paleta(N, N.mat('ADD', N.mat('MULTIPLY', m, Q['reflexo']), N.mat('MULTIPLY', l, Q['luz']))), s.inputs[0]); return g


def _luz_blinn():
    """grupo: soma o brilho de uma luz pontual. Brilha onde a normal aponta para o meio do caminho entre a luz e a camera
    (Blinn). Foco = tamanho do brilho; Suavidade = quanto ele se apaga quando a luz bate de raspao"""
    g = bpy.data.node_groups.get('LUZ BLINN')
    if g: return g
    g = grupo('LUZ BLINN', saidas=(('Soma', 'NodeSocketVector'),), entradas=(('Soma', 'NodeSocketVector'), ('Normal', 'NodeSocketVector'), ('Ponto visto da luz', 'NodeSocketVector'), ('Cor', 'NodeSocketVector'), ('Foco', 'NodeSocketFloat'), ('Suavidade', 'NodeSocketFloat'))); N = Nos(g); e = N.no('NodeGroupInput').outputs
    d = N.vet('NORMALIZE', N.vet('SCALE', e[2], -1.), nome='direcao da luz'); h = N.vet('NORMALIZE', N.vet('ADD', d, N.no('ShaderNodeNewGeometry').outputs['Incoming']), nome='meio do caminho'); foco = N.mat('EXPONENT', N.mat('MULTIPLY', N.mat('SUBTRACT', N.vet('DOT_PRODUCT', e[1], h), 1.), e[4])); raspao = N.no('ShaderNodeMapRange', 'raspao', {0: N.vet('DOT_PRODUCT', e[1], d), 1: 0., 2: e[5], 3: 0., 4: 1.}, interpolation_type='SMOOTHSTEP').outputs[0]
    s = N.no('NodeGroupOutput'); g.links.new(N.vet('ADD', e[0], N.vet('SCALE', e[3], N.mat('MULTIPLY', foco, raspao))), s.inputs[0]); return g


def _acende(N, soma, n, lista, prefixo, suave=None):
    """soma as luzes da lista sobre a normal n. Cada luz e um Empty da colecao LUZES, com o seu no LUZ BLINN"""
    col = bpy.data.collections.get('LUZES')
    if col is None: col = bpy.data.collections.new('LUZES'); bpy.context.scene.collection.children.link(col)
    for k, l in enumerate(lista, 1):
        nome = 'LUZ_%s_%02d' % (prefixo, k); e = bpy.data.objects.new(nome, None); e.empty_display_type = 'SPHERE'; e.empty_display_size = .06; x, y, z = l['pos']; e.location = (x, -z, y); col.objects.link(e); q = N.no('ShaderNodeGroup', nome); q.node_tree = _luz_blinn(); f = l.get('forca')
        for i, v in enumerate((soma, n, N.no('ShaderNodeTexCoord', 'posicao ' + nome, object=e).outputs['Object'], tuple(l['cor']) if f is None else (f, f, f), l['foco'], l.get('suave', suave))): N.liga(v, q.inputs[i])
        soma = q.outputs[0]
    return soma


def luzes(lado, D):
    """grupo: luz recebida por uma superficie com a normal dada, somando as luzes de um lado do letreiro (escala de video)"""
    g = grupo('Luzes ' + lado, entradas=(('Normal', 'NodeSocketVector'),)); N = Nos(g); soma = _acende(N, tuple(D['base']), N.no('NodeGroupInput').outputs[0], D['luzes'], lado.upper(), D.get('suave')); s = N.no('NodeGroupOutput'); g.links.new(soma, s.inputs[0]); return g


def normal_do_chanfro(lado, D, nome=None):
    """grupo: normal do chanfro, que gira da face ate a lateral (sombreamento suave de 2004). D['angulos'] = inclinacao em graus, a
    partir da face, em pontos igualmente espacados do chanfro. D['perfil'] 'redondo' = quina arredondada: a posicao e contada ao longo do
    arco, tirada da profundidade exata, e o brilho fica liso com qualquer numero de segmentos. Sem perfil = corte reto"""
    g = grupo('Normal do chanfro ' + (nome or lado), saidas=(('Normal', 'NodeSocketVector'),)); N = Nos(g); sg = 1. if lado == 'verso' else -1.; z = N.separa(N.no('ShaderNodeTexCoord', 'coordenada da letra').outputs['Object'])[2]; prof = N.mat('MULTIPLY', z, -1.) if lado == 'frente' else N.mat('ADD', z, _atributo(N, 'profundidade'))
    t = N.mat('DIVIDE', prof, _atributo(N, 'chanfro_' + lado), limita=True); t = N.mat('DIVIDE', N.mat('ARCCOSINE', N.mat('SUBTRACT', 1., t)), math.pi / 2, nome='posicao no arco') if D.get('perfil') == 'redondo' else t; A = [math.radians(v) for v in D['angulos']]; n = len(A) - 1; a = A[0]
    for k in range(n): a = N.mat('MULTIPLY_ADD', N.mat('MULTIPLY_ADD', t, float(n), -float(k), limita=True), A[k + 1] - A[k], a, nome='giro da normal, trecho %d' % (k + 1))
    h = N.vet('NORMALIZE', N.vet('MULTIPLY', N.no('ShaderNodeNewGeometry').outputs['True Normal'], (1, 0, 1)))
    s = N.no('NodeGroupOutput'); g.links.new(N.vet('ADD', N.vet('SCALE', h, N.mat('SINE', a)), N.junta(0., N.mat('MULTIPLY', N.mat('COSINE', a), sg), 0.)), s.inputs[0]); return g


def interior(D):
    """grupo: as tampas da letra vistas por dentro, atraves do vidro (escala de video). A tampa de tras, vista por dentro, olha para
    a frente do letreiro, e vice-versa: cada uma tem a sua luz de base e a sua curva de entrada. Por dentro o chanfro nao se destaca
    da tampa: no original os dois tem a mesma luz"""
    g = grupo('Interior do metal'); N = Nos(g); tras = N.mat('LESS_THAN', N.separa(N.no('ShaderNodeNewGeometry').outputs['True Normal'])[1], 0., nome='e a tampa de tras'); n = N.junta(0., N.mat('MULTIPLY_ADD', tras, -2., 1.), 0.); q = lambda a, b: N.mat('ADD', N.mat('MULTIPLY', a, tras), N.mat('MULTIPLY', b, N.mat('SUBTRACT', 1., tras))); b = q(D['base_tras'], D['base_frente'])
    luz = N.vet('SCALE', _acende(N, N.junta(b, b, b), n, D['luzes'], 'DENTRO', D['suave']), q(N.valor('interior_tras', 1.), N.valor('interior_frente', 1.))); s = N.no('NodeGroupOutput'); g.links.new(luz, s.inputs[0]); return g


def _atributo(N, nome): return N.no('ShaderNodeAttribute', nome, attribute_type='OBJECT', attribute_name=nome).outputs['Fac']


def _grupo(N, g, *entradas):
    n = N.no('ShaderNodeGroup', g.name); n.node_tree = g
    for i, v in enumerate(entradas): N.liga(v, n.inputs[i])
    return n.outputs[0]


def _fecha(m, N, fator, bsdf, cor=None):
    """cor: enquanto a letra esta translucida usa so a emissao desta cor; assim a transparencia sai sem ruido no Cycles"""
    if cor is not None: bsdf = N.no('ShaderNodeMixShader', 'translucido / opaco', {0: N.mat('GREATER_THAN', fator, .999), 1: N.no('ShaderNodeEmission', entradas={0: cor, 1: 1.}).outputs[0], 2: bsdf}).outputs[0]
    t = N.no('ShaderNodeBsdfTransparent'); mx = N.no('ShaderNodeMixShader', 'opacidade final', {0: fator, 1: t.outputs[0], 2: bsdf}); o = N.no('ShaderNodeOutputMaterial'); m.node_tree.links.new(mx.outputs[0], o.inputs[0]); m.surface_render_method = 'DITHERED'; m.cycles.emission_sampling = 'NONE'; return m


def _metal(nome, luz, dentro, acaba, normais=None, L=None, rug=.12):
    """metal das faces (normais=None) ou dos chanfros. Quatro peles, cada uma com o seu Principled: frente (branco acetinado), verso (metal
    escuro), ouro cromado e metal visto por dentro. Os nos Mix Shader escolhem uma so, e o Cycles calcula apenas a escolhida. O chanfro
    de tras, visto pela frente do letreiro, tem as suas proprias luzes e uma tinta com a cor da lateral, medidas no original (L = dados
    das laterais). acaba = os grupos dos dois acabamentos e as ampliacoes do branco. O canal BRANCO marca, para o compositor, as faces e os
    chanfros brancos que ficam livres do veu laranja"""
    m = material(nome); N = Nos(m.node_tree); ge = N.no('ShaderNodeNewGeometry'); costas = ge.outputs['Backfacing']; au = _atributo(N, 'ouro'); op = N.mat('MULTIPLY', _atributo(N, 'opacidade'), N.mat('SUBTRACT', 1., N.mat('MULTIPLY', costas, au))); opaco = N.mat('GREATER_THAN', op, .999)
    def pele(rotulo, cor, tinta=(1, 1, 1, 1)):   # translucida: so a emissao, para a transparencia sair sem ruido no Cycles
        b = N.no('ShaderNodeBsdfPrincipled', rotulo, {'Base Color': tinta, 'Metallic': 1., 'Roughness': rug, 'Emission Color': cor, 'Emission Strength': 1.}); return N.no('ShaderNodeMixShader', 'translucido / opaco', {0: opaco, 1: N.no('ShaderNodeEmission', entradas={0: cor, 1: 1.}).outputs[0], 2: b.outputs[0]}).outputs[0]
    escolhe = lambda rotulo, f, a, b: N.no('ShaderNodeMixShader', rotulo, {0: f, 1: a, 2: b}).outputs[0]
    fr, ve = (_grupo(N, luz[k], _grupo(N, normais[k]) if normais else (0, y, 0)) for k, y in (('frente', -1.), ('verso', 1.)))
    n = _grupo(N, normais['frente']) if normais else (0, -1, 0); fr = N.mistura(_atributo(N, 'branco'), fr, _grupo(N, acaba['branco'], n, fr, acaba['amplia'][1 if normais else 0]), nome='metal de 2004 / branco acetinado')
    if normais: n = _grupo(N, normais['ouro']); dourado = _grupo(N, acaba['ouro_quina'], n, _grupo(N, luz['ouro'], n))
    else: dourado = _grupo(N, acaba['ouro_face'])
    N.no('ShaderNodeOutputAOV', 'mascara do branco, sem o veu', {'Value': N.mat('MULTIPLY', N.mat('MULTIPLY', _atributo(N, 'sem_veu'), N.mat('LESS_THAN', N.separa(ge.outputs['True Normal'])[1], 0.)), N.mat('SUBTRACT', 1., costas))}, aov_name='BRANCO')
    if normais:
        fr = N.vet('SCALE', fr, N.mat('SUBTRACT', 1., N.mat('MULTIPLY_ADD', N.separa(ge.outputs['Incoming'])[1], 4., -.4, limita=True)), nome='some com a camera atras do letreiro')
        O = L['opaca']; tinta = N.vet('SCALE', _grupo(N, arco_iris('Arco-iris do canto de tras', L['z'], O['cor'], O['sombra'])), N.mat('MULTIPLY', _grupo(N, entrada_das_cores(L)), _atributo(N, 'tinta_do_canto')), nome='tinta da lateral')
        ve = N.mistura(N.valor('canto_de_tras', 1.), ve, N.vet('ADD', _grupo(N, luz['canto'], _grupo(N, normais['verso'])), tinta), nome='canto de tras: visto por tras / pela frente')
    prata = escolhe('frente / verso', N.mat('GREATER_THAN', N.separa(ge.outputs['True Normal'])[1], 0.), pele('BRANCO ACETINADO', fr, (.8, .8, .8, 1)), pele('METAL VERSO', ve)); fora = escolhe('prata / ouro cromado', au, prata, pele('OURO CROMADO', dourado, OURO)); return _fecha(m, N, op, escolhe('por fora / por dentro', costas, fora, pele('METAL POR DENTRO', _grupo(N, dentro))))


def _rampa(N, t, zs, cores, nome):
    """arco-iris por altura; devolve (cor, escala): a rampa do Blender guarda valores ate 1"""
    r = N.no('ShaderNodeValToRGB', nome, {0: t}); cr = r.color_ramp; cr.interpolation = 'LINEAR'; e = cr.elements; mx = max(1., max(max(c) for c in cores))
    while len(e) > 1: e.remove(e[-1])
    for k, (z, c) in enumerate(zip(zs, cores)): x = (z - zs[0]) / (zs[-1] - zs[0]); q = e[0] if k == 0 else e.new(x); q.position = x; q.color = tuple(v / mx for v in c) + (1,)
    return N.vet('SCALE', r.outputs[0], mx)


def _curva(N, x, Y, nome):
    """curva editavel com pontos a distancias iguais entre x = 0 e x = 1"""
    fc = N.no('ShaderNodeFloatCurve', nome, {1: x}); cv = fc.mapping.curves[0]; km = max(Y)
    while len(cv.points) < len(Y): cv.points.new(.5, .5)
    for i, v in enumerate(Y): cv.points[i].location = (i / (len(Y) - 1), v / km)
    fc.mapping.update(); return N.mat('MULTIPLY', fc.outputs[0], km)


def arco_iris(nome, zs, cores, sombra=None):
    """grupo: cor da parede pela altura; com 'sombra', muda tambem com a orientacao dela (valores medidos, escala de video)"""
    g = grupo(nome); N = Nos(g); ge = N.no('ShaderNodeNewGeometry'); cor = _rampa(N, N.mat('DIVIDE', N.mat('SUBTRACT', N.separa(ge.outputs['Position'])[2], zs[0]), zs[-1] - zs[0], limita=True), zs, cores, 'arco-iris por altura')
    if sombra: n = N.separa(ge.outputs['Normal']); cor = N.vet('SCALE', cor, _curva(N, N.mat('FRACT', N.mat('ADD', N.mat('DIVIDE', N.mat('ARCTAN2', n[2], n[0]), 2 * math.pi), 1.)), sombra + [sombra[0]], 'sombra por orientacao'))
    s = N.no('NodeGroupOutput'); g.links.new(cor, s.inputs[0]); return g


def entrada_das_cores(L):
    """grupo: quanto as cores das laterais ja acenderam. Elas acendem primeiro longe da camera e por ultimo na letra mais proxima"""
    g = bpy.data.node_groups.get('Entrada das cores')
    if g: return g
    g = grupo('Entrada das cores', saidas=(('Fator', 'NodeSocketFloat'),)); N = Nos(g); x, F = N.separa(N.no('ShaderNodeNewGeometry').outputs['Position'])[0], L['faixas_x']; liga = N.valor('acende_longe', 1.)
    for k, nome in enumerate(('acende_meio', 'acende_perto', 'acende_ultimo')): t = N.mat('DIVIDE', N.mat('SUBTRACT', x, F[k]), F[k + 1] - F[k], limita=True); liga = N.mat('ADD', N.mat('MULTIPLY', liga, N.mat('SUBTRACT', 1., t)), N.mat('MULTIPLY', N.valor(nome, 1.), t))
    s = N.no('NodeGroupOutput'); g.links.new(liga, s.inputs[0]); return g


def _lateral(L):
    """vidro: luz propria + transmissao x o que esta atras. No Blender isso e um Mix Shader com Fac = 1 - transmissao e emissao =
    luz propria / Fac, que da a mesma conta"""
    m = material('LATERAL'); N = Nos(m.node_tree); ge = N.no('ShaderNodeNewGeometry'); dentro = ge.outputs['Backfacing']; q = lambda u, v, t: N.mat('ADD', N.mat('MULTIPLY', u, N.mat('SUBTRACT', 1., t)), N.mat('MULTIPLY', v, t))
    frontal = N.mat('ABSOLUTE', N.vet('DOT_PRODUCT', ge.outputs['Incoming'], ge.outputs['True Normal']), nome='1 = visto de frente, 0 = de raspao'); por = lambda k: q(_curva(N, frontal, L[k + '_fora'], k + ' por fora'), _curva(N, frontal, L[k + '_dentro'], k + ' por dentro'), dentro)
    brilho = _acende(N, (0., 0., 0.), ge.outputs['Normal'], [dict(l, forca=l['fora']) for l in L['luzes']], 'PAREDE', L['suave']); cor = N.mistura(dentro, _grupo(N, arco_iris('Arco-iris por fora', L['z'], L['cor_fora'], L['sombra_fora'])), _grupo(N, arco_iris('Arco-iris por dentro', L['z'], L['cor_dentro'], L['sombra_dentro'])), nome='por fora / por dentro')
    cor = N.vet('SCALE', N.vet('ADD', N.vet('SCALE', cor, por('emite')), N.vet('SCALE', brilho, N.mat('SUBTRACT', 1., dentro)), nome='arco-iris + brilho das luzes'), _grupo(N, entrada_das_cores(L)))
    fac = N.mat('MAXIMUM', N.mat('MAXIMUM', N.mat('SUBTRACT', 1., por('transmite')), N.valor('laterais_opacas', 0.)), .001, nome='opacidade do vidro'); cor = N.vet('SCALE', cor, N.mat('DIVIDE', 1., fac)); op = N.mat('MULTIPLY', _atributo(N, 'opacidade'), fac)
    b = N.no('ShaderNodeBsdfPrincipled', 'VIDRO PBR', {'Base Color': (0, 0, 0, 1), 'Roughness': .15, 'Specular IOR Level': 0., 'Emission Color': cor, 'Emission Strength': 1.}); return _fecha(m, N, op, b.outputs[0], cor)


def _lateral_ouro(D):
    """laterais de ESPECIAL: opacas, o mesmo ouro cromado com menos luz, como no original (laterais escuras). Por dentro nao aparecem"""
    m = material('LATERAL_OURO'); N = Nos(m.node_tree); ge = N.no('ShaderNodeNewGeometry'); cor = _paleta(N, N.mat('MULTIPLY_ADD', _le_esfera(N, D['mapa'], N.vet('SCALE', _na_esfera(N, ge.outputs['True Normal']), D['quina']['ampliacao'])), D['lateral']['reflexo'], D['lateral']['base'])); b = N.no('ShaderNodeBsdfPrincipled', 'OURO PBR', {'Base Color': OURO, 'Metallic': 1., 'Roughness': .08, 'Emission Color': cor, 'Emission Strength': 1.}); return _fecha(m, N, N.mat('MULTIPLY', _atributo(N, 'opacidade'), N.mat('SUBTRACT', 1., ge.outputs['Backfacing'])), b.outputs[0], cor)


def _sem_lateral():
    """lateral do A dourado: invisivel, para mostrar o vidro do ultimo A de VANGUARDA"""
    m = material('SEM_LATERAL'); N = Nos(m.node_tree); o = N.no('ShaderNodeOutputMaterial'); m.node_tree.links.new(N.no('ShaderNodeBsdfTransparent').outputs[0], o.inputs[0]); m.surface_render_method = 'DITHERED'; m.cycles.emission_sampling = 'NONE'; return m


def _raios(F, L):
    """fonte dos raios do fundo: letras OCAS, como caixas abertas na frente. As faces e os chanfros da frente sao invisiveis; aparecem
    as paredes por fora, as paredes por dentro e a tampa de tras, cada parte com o seu arco-iris por altura (medidos no fundo do
    original, onde letras macicas ou com a frente colorida erram mais). O contorno e o canal LETRA_OPACA (a mesma letra solida, com a
    cor que ela tem vista atraves do vidro) nao mudam com isso: por dentro nada e invisivel, e a parede de dentro nao entra no canal"""
    m = material('RAIOS_FONTE'); N = Nos(m.node_tree); g = N.no('ShaderNodeNewGeometry').outputs; fora = N.mat('SUBTRACT', 1., g['Backfacing'], nome='vista por fora')
    parede = N.mat('LESS_THAN', N.mat('ABSOLUTE', N.separa(g['True Normal'])[1]), .1, nome='so laterais'); O = L['opaca']; por_fora = N.mat('MULTIPLY', parede, fora, nome='parede por fora'); meio = json.load(open(os.path.join(RAIZ, 'dados', 'logo.json'), encoding='utf-8'))['VANGUARDA']['profundidade'] / 2
    N.no('ShaderNodeOutputAOV', 'letra opaca atras do vidro', {'Color': N.vet('SCALE', _grupo(N, arco_iris('Arco-iris da letra opaca', L['z'], O['cor'], O['sombra'])), por_fora)}, aov_name='LETRA_OPACA')
    frente = N.mat('MULTIPLY', N.mat('SUBTRACT', 1., parede), N.mat('LESS_THAN', N.separa(g['Position'])[1], meio), nome='face e chanfro da frente'); tampa = N.mat('SUBTRACT', N.mat('SUBTRACT', 1., parede), frente, nome='tampa de tras')
    partes = [N.vet('SCALE', _grupo(N, arco_iris('Arco-iris dos raios: ' + n, F['z'], F[c], so)), f) for n, c, so, f in (('paredes por fora', 'cor_fora', L['sombra_raios'], por_fora), ('paredes por dentro', 'cor_dentro', None, N.mat('SUBTRACT', N.mat('ADD', parede, frente), por_fora)), ('tampa de tras', 'cor_tampa', None, tampa))]
    return _fecha(m, N, N.mat('MULTIPLY', _atributo(N, 'fonte_raios'), N.mat('SUBTRACT', 1., N.mat('MULTIPLY', frente, fora)), nome='a frente nao aparece'), N.no('ShaderNodeEmission', entradas={0: N.vet('ADD', N.vet('ADD', partes[0], partes[1]), partes[2]), 1: 1.}).outputs[0])


def _ouro_fonte():
    """fonte dos raios dourados: silhueta da frente das letras, ESPECIAL em vermelho e o ultimo A em verde. Soma sem esconder o
    que esta atras: no comeco as letras de ESPECIAL estao umas sobre as outras e por cima do A"""
    m = material('OURO_FONTE'); N = Nos(m.node_tree); a = _atributo(N, 'eh_o_A'); g = N.no('ShaderNodeNewGeometry').outputs; frente = N.mat('MULTIPLY', N.mat('LESS_THAN', N.separa(g['True Normal'])[1], -.1), N.mat('SUBTRACT', 1., g['Backfacing']), nome='so a frente'); e = N.no('ShaderNodeEmission', entradas={0: N.junta(N.mat('SUBTRACT', 1., a), a, 0.), 1: N.mat('MULTIPLY', frente, _atributo(N, 'fonte_raios'))}); t = N.no('ShaderNodeBsdfTransparent'); s = N.no('ShaderNodeAddShader', 'soma sem esconder', {0: e.outputs[0], 1: t.outputs[0]}); o = N.no('ShaderNodeOutputMaterial'); m.node_tree.links.new(s.outputs[0], o.inputs[0]); m.surface_render_method = 'BLENDED'; m.cycles.emission_sampling = 'NONE'; return m


def criar(letras):
    D, L, Z, C = _dados('reflexos'), _dados('laterais'), _dados('luzes'), _dados('acabamentos'); lados = ('frente', 'verso'); luz = {k: luzes(k, Z[k]) for k in lados}; normais = {k: normal_do_chanfro(k, Z[k]) for k in lados}; luz['ouro'] = luzes('ouro', D['ouro']); normais['ouro'] = normal_do_chanfro('frente', D['ouro'], 'ouro'); luz['canto'] = luzes('canto', Z['canto']); it = interior(D['interior']); paleta_do_ouro(C['ouro']); acaba = dict(branco=branco_acetinado(C['branco']), ouro_face=ouro_na_face(C['ouro']), ouro_quina=ouro_na_quina(C['ouro']), amplia=(C['branco']['ampliacao_face'], C['branco']['ampliacao_quina']))
    M = dict(METAL=_metal('METAL', luz, it, acaba), CHANFRO=_metal('METAL_CHANFRO', luz, it, acaba, normais, L), LATERAL=_lateral(L), LATERAL_OURO=_lateral_ouro(C['ouro']), SEM_LATERAL=_sem_lateral(), RAIOS=_raios(_dados('raios')['fonte'], L), OURO_FONTE=_ouro_fonte())
    for nome, ob in letras.items():
        esp = nome.startswith('ESPECIAL')
        for k, v in dict(opacidade=0. if esp else 1., ouro=1. if esp else 0., fonte_raios=0. if nome == 'ESPECIAL_L' else 1., eh_o_A=1. if nome == 'ESPECIAL_A' else 0., tinta_do_canto=L['tinta_do_canto'].get(nome, L['tinta_do_canto']['*']), sem_veu=0. if esp or nome in ('D', 'A3') else 1., branco=1.).items(): ob[k] = float(v); ob.id_properties_ui(k).update(min=0., max=1., soft_min=0., soft_max=1.)
        for i, k in enumerate(('METAL', 'SEM_LATERAL' if nome == 'ESPECIAL_A' else 'LATERAL_OURO' if esp else 'LATERAL', 'CHANFRO')): ob.data.materials[i] = M[k]
        ob.visible_glossy = ob.visible_diffuse = ob.visible_transmission = False   # no original uma letra nao aparece refletida na outra
    w = bpy.context.scene.world or bpy.data.worlds.new('ESTUDIO_ESCURO'); bpy.context.scene.world = w; w.use_nodes = True
    for n in w.node_tree.nodes:
        if n.type == 'BACKGROUND': n.inputs[1].default_value = 0.
    w.cycles.sampling_method = 'NONE'; return M
