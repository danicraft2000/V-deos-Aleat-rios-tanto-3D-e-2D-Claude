"""Materiais físicos (Principled BSDF) com imperfeições: é o que faz a imagem parecer filmada."""
import math

import bpy

from .base import AMBAR, COBRE, CORAL, LUZ_AMBAR, MARFIM, PETROLEO, cor
from .texturas import textura


class Nos:
    """Atalho para montar árvores de nós: n('TexNoise', Scale=5) cria o nó e já liga ou preenche as entradas."""

    def __init__(self, arvore, plana=False):
        self.a = arvore
        self.proj = 'FLAT' if plana else 'BOX'          # em piso plano basta uma consulta de textura (3x mais rápido)

    def __call__(self, tipo, **kw):
        no = self.a.nodes.new('ShaderNode' + tipo)
        for k, v in kw.items():                      # propriedades do nó (com _ na frente) vêm primeiro
            if k.startswith('_'):
                setattr(no, k[1:], v)
        for k, v in kw.items():
            if not k.startswith('_'):
                self.poe(no.inputs[k.replace('_', ' ')], v)
        return no

    def liga(self, de, para):
        self.a.links.new(de if isinstance(de, bpy.types.NodeSocket) else de.outputs[0], para)

    def poe(self, entrada, v):
        if isinstance(v, (bpy.types.NodeSocket, bpy.types.Node)):
            self.liga(v, entrada)
        elif hasattr(entrada, 'default_value'):
            if entrada.type == 'RGBA' and len(v) == 3:
                v = (*v, 1)
            entrada.default_value = v

    def conta(self, op, a, b=None, c=None, prende=False):
        no = self('Math', _operation=op, _use_clamp=prende)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.poe(no.inputs[i], v)
        return no.outputs[0]

    def vconta(self, op, a, b=None, escala=None):
        no = self('VectorMath', _operation=op)
        self.poe(no.inputs[0], a)
        if b is not None:
            self.poe(no.inputs[1], b)
        if escala is not None:
            self.poe(no.inputs['Scale'], escala)
        return no.outputs['Value'] if op in ('LENGTH', 'DISTANCE', 'DOT_PRODUCT') else no.outputs[0]

    def mistura(self, fac, a, b, modo='MIX'):
        no = self('Mix', _data_type='RGBA', _blend_type=modo)
        for i, v in ((0, fac), (6, a), (7, b)):
            self.poe(no.inputs[i], v)
        return no.outputs[2]

    def misturaf(self, fac, a, b):
        no = self('Mix', _data_type='FLOAT')
        for i, v in ((0, fac), (2, a), (3, b)):
            self.poe(no.inputs[i], v)
        return no.outputs[0]

    def faixa(self, v, a0, a1, b0=0.0, b1=1.0, tipo='SMOOTHSTEP'):
        """Leva o intervalo a0-a1 para b0-b1, com bordas suaves."""
        no = self('MapRange', _interpolation_type=tipo, _clamp=True) if tipo == 'LINEAR' else self('MapRange', _interpolation_type=tipo)
        if a1 < a0:                                  # o smoothstep do Blender não aceita intervalo invertido
            a0, a1, b0, b1 = a1, a0, b1, b0
        for i, x in enumerate((v, a0, a1, b0, b1)):
            self.poe(no.inputs[i], x)
        return no.outputs[0]

    def rampa(self, fac, paradas, interp='LINEAR'):
        no = self('ValToRGB')
        self.poe(no.inputs[0], fac)
        cr = no.color_ramp
        cr.interpolation = interp
        while len(cr.elements) < len(paradas):
            cr.elements.new(.5)
        for e, (p, c) in zip(cr.elements, paradas):
            e.position = p
        for e, (p, c) in zip(cr.elements, paradas):
            e.color = (*tuple(c)[:3], 1) if hasattr(c, '__len__') else (c, c, c, 1)
        return no.outputs[0]

    def cinza(self, v):
        no = self('CombineColor')
        for i in range(3):
            self.poe(no.inputs[i], v)
        return no.outputs[0]

    def ruido_exato(self, vet, escala=5.0, det=4.0, rug=.55, dist=0.0):
        """Ruído procedural do Blender: caro, só para o que precisa mudar com o tempo (vapor, nuvens)."""
        return self('TexNoise', Vector=vet, Scale=escala, Detail=det, Roughness=rug, Distortion=dist).outputs[0]

    def tex(self, nome, vet, escala=1.0, projecao=None):
        """Textura ladrilhável de nucleo/texturas.py. escala = quantas vezes ela se repete por unidade."""
        projecao = projecao or self.proj
        no = self('TexImage', _projection=projecao, Vector=self('VectorMath', _operation='SCALE'))
        self.poe(no.inputs[0].links[0].from_node.inputs[0], vet)
        no.inputs[0].links[0].from_node.inputs['Scale'].default_value = escala
        no.image = textura(nome)
        if projecao == 'BOX':
            no.projection_blend = .2
        return no.outputs[0]

    def ruido(self, vet, escala=5.0, det=4.0, rug=.55, dist=0.0):
        """Mesmo papel do ruído do Blender (média 0,5), mas lido de uma textura pronta."""
        if escala >= 60:
            return self.tex('grao', vet, escala / 400)
        return self.tex('liso' if det < 3.5 else 'medio' if rug < .6 else 'aspero', vet, escala / 8)

    def coord(self, qual='Object'):
        return self('TexCoord').outputs[qual]

    def mapa(self, vet, esc=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)):
        return self('Mapping', Vector=vet, Location=loc, Rotation=rot, Scale=esc).outputs[0]

    def relevo(self, altura, forca=.3, dist=.02, normal=None):
        no = self('Bump', Height=altura, Strength=forca, Distance=dist)
        if normal is not None:
            self.liga(normal, no.inputs['Normal'])
        return no.outputs[0]

    def atributo(self, nome, tipo='INSTANCER'):
        return self('Attribute', _attribute_name=nome, _attribute_type=tipo)


def novo(nome, plana=False):
    m = bpy.data.materials.new(nome)
    return m, Nos(m.node_tree, plana), m.node_tree.nodes['Principled BSDF']


def simples(nome, base, rug=.5, metal=0.0, **extra):
    m, n, p = novo(nome)
    n.poe(p.inputs['Base Color'], base)
    p.inputs['Roughness'].default_value, p.inputs['Metallic'].default_value = rug, metal
    for k, v in extra.items():
        n.poe(p.inputs[k.replace('_', ' ')], v)
    return m


def metal(nome, base, rug=.22, sujeira=.10, riscos=.12, escovado=None, escala=1.0, mancha=None, ondula=.055, plana=False):
    """Metal com manchas leves de dedo, micro riscos e, se quiser, escovado em um eixo ('X', 'Y' ou 'Z')."""
    m, n, p = novo(nome, plana)
    v = n.coord()
    s = n.ruido(v, 3.1 * escala, 5, .6)
    r = n.conta('ADD', rug, n.conta('MULTIPLY', n.conta('SUBTRACT', s, .5), sujeira * 2))
    c = base
    if mancha is not None:
        c = n.mistura(n.faixa(n.ruido(v, 2.2 * escala, 7, .65), .46, .74), base, mancha)
    if escovado:
        e = {'X': (1.2, 90, 90), 'Y': (90, 1.2, 90), 'Z': (90, 90, 1.2)}[escovado]
        f = n.tex('medio', n.mapa(v, tuple(x * escala for x in e)), .4)
        r = n.conta('ADD', r, n.conta('MULTIPLY', n.conta('SUBTRACT', f, .5), .22))
        n.poe(p.inputs['Normal'], n.relevo(f, .10, .004))
    else:
        h = n.conta('MULTIPLY', n.tex('liso', v, .24 * escala), ondula / escala)      # fundição: a face nunca é um espelho perfeito
        if riscos:
            w = n.tex('riscos', v, .55 * escala)
            h = n.conta('SUBTRACT', h, n.conta('MULTIPLY', w, riscos * .008 / escala))
            r = n.conta('ADD', r, n.conta('MULTIPLY', w, .10))
        n.poe(p.inputs['Normal'], n.relevo(h, 1.0, 1.0))
    n.poe(p.inputs['Roughness'], n.conta('MAXIMUM', r, .03))
    n.poe(p.inputs['Base Color'], c)
    p.inputs['Metallic'].default_value = 1
    return m


def cobre(rug=.20, **k):
    return metal('cobre', (.93, .44, .26, 1), rug, mancha=(.62, .24, .13, 1), **k)


def latao(rug=.22, **k):
    return metal('latao', (.88, .60, .25, 1), rug, mancha=(.62, .38, .13, 1), **k)


def aco(rug=.24, **k):
    return metal('aco', (.60, .60, .58, 1), rug, **k)


def esmalte(nome, base, rug=.18, verniz=.8, casca=.04):
    """Esmalte ou laca: cor sólida com verniz por cima e uma casca de laranja quase invisível."""
    m, n, p = novo(nome)
    v = n.coord()
    n.poe(p.inputs['Base Color'], base)
    n.poe(p.inputs['Roughness'], n.conta('ADD', rug, n.conta('MULTIPLY', n.ruido(v, 4, 4), .14)))
    p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = verniz, .06
    n.poe(p.inputs['Coat Normal'], n.relevo(n.ruido(v, 26, 2), casca, .01))
    return m


def porcelana(nome='porcelana', base=None, rug=.16):
    m, n, p = novo(nome)
    v = n.coord()
    n.poe(p.inputs['Base Color'], base or (.86, .80, .69, 1))
    n.poe(p.inputs['Roughness'], n.conta('ADD', rug, n.conta('MULTIPLY', n.ruido(v, 5, 4), .12)))
    p.inputs['Subsurface Weight'].default_value = .12
    p.inputs['Subsurface Radius'].default_value = (.9, .55, .32)
    p.inputs['Subsurface Scale'].default_value = .06
    p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = .7, .05
    n.poe(p.inputs['Coat Normal'], n.relevo(n.ruido(v, 14, 2), .05, .01))
    return m


def vidro(nome='vidro', base=(1, 1, 1, 1), rug=.0, ior=1.45, sombra=.85):
    """Vidro que deixa a luz passar na sombra (evita sombra preta sem precisar calcular cáustica)."""
    m, n, p = novo(nome)
    p.inputs['Transmission Weight'].default_value, p.inputs['IOR'].default_value = 1, ior
    n.poe(p.inputs['Base Color'], base)
    p.inputs['Roughness'].default_value = rug
    t = n('BsdfTransparent', Color=tuple(c * sombra for c in tuple(base)[:3]))
    lp = n('LightPath')
    k = n.conta('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray'])
    mx = n('MixShader', Fac=k)
    n.liga(p, mx.inputs[1])
    n.liga(t, mx.inputs[2])
    n.liga(mx, m.node_tree.nodes['Material Output'].inputs[0])
    return m


def madeira(nome, claro, escuro, escala=1.0, rug=.42, verniz=.25, eixo='X', veio=1.0, plana=False):
    m, n, p = novo(nome, plana)
    v = n.coord()
    e = {'X': (.35, 2.6, 2.6), 'Y': (2.6, .35, 2.6), 'Z': (2.6, 2.6, .35)}[eixo]
    f = {'X': (1.5, 70, 70), 'Y': (70, 1.5, 70), 'Z': (70, 70, 1.5)}[eixo]
    a = n.ruido(n.mapa(v, tuple(x * escala for x in e)), 1.6, 3, .5, .9)
    anel = n.conta('PINGPONG', n.conta('MULTIPLY', a, 11.0 * veio), 1.0)
    fib = n.tex('medio', n.mapa(v, tuple(x * escala for x in f)), .17)
    c = n.rampa(n.conta('ADD', n.conta('MULTIPLY', anel, .62), n.conta('MULTIPLY', fib, .42)),
                [(.18, claro), (.62, tuple(claro[i] * .55 + escuro[i] * .45 for i in range(3))), (.98, escuro)])
    n.poe(p.inputs['Base Color'], c)
    n.poe(p.inputs['Roughness'], n.conta('ADD', rug - .08, n.conta('MULTIPLY', fib, .22)))
    n.poe(p.inputs['Normal'], n.relevo(n.conta('ADD', fib, n.conta('MULTIPLY', anel, .25)), .16, .008))
    p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = verniz, .18
    return m


def pedra(nome, base, escuro, escala=1.0, rug=.62, relevo=.5, plana=False):
    m, n, p = novo(nome, plana)
    v = n.coord()
    g = n.ruido(v, 2.4 * escala, 9, .62)
    f = n.ruido(v, 34 * escala, 5, .6)
    poro = n.conta('SUBTRACT', 1.0, n.tex('poros', v, .55 * escala))
    c = n.mistura(n.faixa(g, .30, .74), base, escuro)
    c = n.mistura(n.conta('MULTIPLY', n.faixa(f, .4, .75), .35), c, tuple(x * .55 for x in tuple(escuro)[:3]) + (1,))
    n.poe(p.inputs['Base Color'], c)
    n.poe(p.inputs['Roughness'], n.conta('ADD', rug, n.conta('MULTIPLY', f, .2)))
    h = n.conta('ADD', n.conta('MULTIPLY', g, .7), n.conta('ADD', n.conta('MULTIPLY', f, .3), n.conta('MULTIPLY', poro, .35)))
    n.poe(p.inputs['Normal'], n.relevo(h, relevo, .02 / escala))
    return m


def pintada(nome, c_, desgaste=.76):
    """Madeira pintada: tinta semibrilho com lascas que deixam ver a madeira. desgaste menor = mais lascas."""
    m, n, p = novo(nome)
    v = n.coord()
    g = n.tex('aspero', v, .55)
    d = n.faixa(g, desgaste - .03, desgaste + .03)
    tinta = n.mistura(n.conta('MULTIPLY', n.tex('medio', v, .3), .35), c_, tuple(x * .72 for x in c_[:3]) + (1,))
    n.poe(p.inputs['Base Color'], n.mistura(d, tinta, (.52, .32, .17, 1)))
    n.poe(p.inputs['Roughness'], n.conta('ADD', .26, n.conta('MULTIPLY', g, .2)))
    p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = .5, .12
    fibra = n.tex('medio', n.mapa(v, (1.5, 40, 40)), .2)
    n.poe(p.inputs['Normal'], n.relevo(n.conta('SUBTRACT', fibra, n.conta('MULTIPLY', d, .6)), .10, .010))
    return m


def papel(nome, base, translucido=.25, escala=1.0, plana=False):
    m, n, p = novo(nome, plana)
    v = n.coord()
    f = n.ruido(n.mapa(v, (1, 1, 1)), 60 * escala, 6, .7)
    g = n.ruido(v, 9 * escala, 4, .6)
    c = n.mistura(n.conta('MULTIPLY', g, .28), base, tuple(x * .72 for x in tuple(base)[:3]) + (1,))
    n.poe(p.inputs['Base Color'], c)
    p.inputs['Roughness'].default_value, p.inputs['Specular IOR Level'].default_value = .88, .22
    nr = n.relevo(n.conta('ADD', f, n.conta('MULTIPLY', g, .8)), .22, .006 / escala)
    n.poe(p.inputs['Normal'], nr)
    if translucido:
        t = n('BsdfTranslucent', Color=base, Normal=nr)
        mx = n('MixShader', Fac=translucido)
        n.liga(p, mx.inputs[1])
        n.liga(t, mx.inputs[2])
        n.liga(mx, m.node_tree.nodes['Material Output'].inputs[0])
    return m


def brilho(nome, c=LUZ_AMBAR, forca=10.0):
    m = bpy.data.materials.new(nome)
    n = Nos(m.node_tree)
    m.node_tree.nodes.clear()
    e = n('Emission', Color=tuple(c)[:3] + (1,), Strength=forca)
    n.liga(e, n('OutputMaterial').inputs[0])
    m['forca'] = 1.0
    return m
