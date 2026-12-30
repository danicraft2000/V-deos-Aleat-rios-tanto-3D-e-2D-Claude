"""Materiais físicos. Nenhuma cor de metal é "pintada": alumínio, cromo, ouro, cobre e titânio usam
índices de refração/extinção medidos; o arco-íris vem de película fina (interferência) e de
dispersão espectral (número de Abbe)."""
import math

import bpy
import numpy as np

from . import recursos

# n e k (RGB) de condutores - valores publicados de refractiveindex.info
CONDUTORES = {
    "aluminio": ((1.345, 0.965, 0.617), (7.475, 6.400, 5.303)),
    "cromo": ((3.180, 3.180, 2.330), (3.310, 3.330, 3.130)),
    "titanio": ((2.740, 2.540, 2.270), (3.810, 3.430, 3.040)),
    "ouro": ((0.143, 0.375, 1.442), (3.983, 2.386, 1.603)),
    "cobre": ((0.200, 0.924, 1.102), (3.912, 2.452, 2.142)),
    "prata": ((0.155, 0.117, 0.138), (4.828, 3.122, 2.147)),
    "niquel": ((1.990, 1.700, 1.640), (3.740, 3.010, 2.390)),
}


class NT:
    """Atalho para montar árvores de nós em poucas linhas."""

    def __init__(self, arvore, limpa=False):
        self.t = arvore
        if limpa:
            arvore.nodes.clear()

    def no(self, tipo, ent=None, **props):
        n = self.t.nodes.new(tipo)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (ent or {}).items():
            self.poe(n, k, v)
        return n

    @staticmethod
    def soquete(n, k):
        """Entrada pelo nome, preferindo a que está ativa (nós com vários tipos repetem nomes)."""
        if isinstance(k, str):
            for s in n.inputs:
                if s.name == k and s.enabled:
                    return s
        return n.inputs[k]

    def poe(self, n, k, v):
        s = self.soquete(n, k)
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, s)
        elif isinstance(v, bpy.types.Node):
            self.t.links.new(saida(v), s)
        elif v is not None:
            if s.type == "RGBA" and hasattr(v, "__len__") and len(v) == 3:
                v = (*v, 1.0)
            s.default_value = v

    def conta(self, op, a, b=None, c=None, clamp=False):
        n = self.t.nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.poe(n, i, v)
        return n.outputs[0]

    def vet(self, op, a, b=None, c=None, esc=None):
        n = self.t.nodes.new("ShaderNodeVectorMath")
        n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.poe(n, i, v)
        if esc is not None:
            self.poe(n, "Scale", esc)
        return n.outputs["Value"] if op in {"DOT_PRODUCT", "LENGTH", "DISTANCE"} else n.outputs[0]

    def faixa(self, v, a, b, c=0.0, d=1.0, tipo="LINEAR"):
        n = self.t.nodes.new("ShaderNodeMapRange")
        n.interpolation_type = tipo
        for i, q in zip(("Value", "From Min", "From Max", "To Min", "To Max"), (v, a, b, c, d)):
            self.poe(n, i, q)
        return n.outputs[0]

    def rampa(self, v, pts, interp="LINEAR"):
        n = self.t.nodes.new("ShaderNodeValToRGB")
        cr = n.color_ramp
        cr.interpolation = interp
        while len(cr.elements) < len(pts):
            cr.elements.new(1.0)
        for e, (p, c) in zip(cr.elements, pts):
            e.position = p
            e.color = (*c, 1.0) if len(c) == 3 else c
        self.poe(n, 0, v)
        return n.outputs[0]

    def mistura(self, f, a, b, tipo="RGBA", modo="MIX"):
        n = self.t.nodes.new("ShaderNodeMix")
        n.data_type = tipo
        if tipo == "RGBA":
            n.blend_type = modo
        suf = {"RGBA": (6, 7, 2), "FLOAT": (2, 3, 0), "VECTOR": (4, 5, 1)}[tipo]
        self.poe(n, 0, f)
        self.poe(n, suf[0], a)
        self.poe(n, suf[1], b)
        return n.outputs[suf[2]]

    def atrib(self, nome, tipo="GEOMETRY"):
        n = self.t.nodes.new("ShaderNodeAttribute")
        n.attribute_type = tipo
        n.attribute_name = nome
        return n


def troca(o, mats):
    """Troca os materiais da peça sem perder qual face usa qual (materials.clear() sozinho zera o índice das faces)."""
    me = o.data
    ix = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", ix)
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", ix)


def saida(n):
    return next(s for s in n.outputs if s.enabled)


def novo(nome):
    m = bpy.data.materials.new(nome)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = NT(m.node_tree, limpa=True)
    out = nt.no("ShaderNodeOutputMaterial")
    return m, nt, out


def _coord(nt, escala=(1, 1, 1), espaco="Object"):
    tc = nt.no("ShaderNodeTexCoord")
    mp = nt.no("ShaderNodeMapping", {"Vector": tc.outputs[espaco], "Scale": escala})
    return mp.outputs[0]


def _escovado(nt, direcao="x", escala=1.0, forca=.35, espaco="Object"):
    """Riscos finos de escovação: devolve (rugosidade extra -1..1, normal)."""
    alto, baixo = 260 * escala, 2.2 * escala
    e = {"x": (baixo, baixo, alto), "z": (alto, alto, baixo), "u": (baixo, alto, alto)}[direcao]
    esp = "UV" if direcao == "u" else espaco
    n = nt.no("ShaderNodeTexNoise", {"Vector": _coord(nt, e, esp), "Scale": 1.0, "Detail": 3.0, "Roughness": .65})
    v = nt.faixa(n.outputs[0], .25, .75, -1, 1)
    b = nt.no("ShaderNodeBump", {"Strength": forca * .12, "Distance": .004, "Height": n.outputs[0]})
    return v, b.outputs[0]


def _marcas(nt, escala=1.0):
    """Uso de verdade no metal (0..~1): passadas de pano, digitais, microrriscos e poeira.
    Só mexe na rugosidade: aparece dentro dos reflexos, como numa peça real, e não suja a cor."""
    v = nt.vet("SCALE", nt.no("ShaderNodeTexCoord").outputs["Object"], esc=.62 * escala)
    ao_acaso = nt.vet("SCALE", (13.7, 7.3, 3.1), esc=nt.no("ShaderNodeObjectInfo").outputs["Random"])      # cada letra, um pedaço
    im = nt.no("ShaderNodeTexImage", {"Vector": nt.vet("ADD", v, ao_acaso)}, image=recursos.textura("marcas_metal.jpg"),
               projection="BOX", projection_blend=.2)
    s = nt.no("ShaderNodeSeparateColor", {0: im.outputs[0]})
    return nt.conta("ADD", nt.conta("MULTIPLY", s.outputs[0], .50),
                    nt.conta("ADD", nt.conta("MULTIPLY", s.outputs[1], .60), nt.conta("MULTIPLY", s.outputs[2], .6)))


def metal(nome, tipo="aluminio", rug=.22, aniso=.0, escova=None, riscos=.35, marcas=.05, escala=1.0,
          filme=None, filme_ior=2.45, tinta=None, normal=None):
    """Condutor físico. filme = espessura (nm) da película de óxido (número ou socket)."""
    m, nt, out = novo(nome)
    n, k = CONDUTORES[tipo]
    b = nt.no("ShaderNodeBsdfMetallic", {"IOR": n, "Extinction": k}, fresnel_type="PHYSICAL_CONDUCTOR",
              distribution="MULTI_GGX")
    r = rug
    if escova:
        v, nor = _escovado(nt, escova, escala, riscos)
        r = nt.conta("ADD", r, nt.conta("MULTIPLY", v, .07 * riscos / .35))
        nt.poe(b, "Normal", nor)
    if marcas:
        r = nt.conta("ADD", r, nt.conta("MULTIPLY", _marcas(nt, escala), marcas + (.14 * rug if isinstance(rug, (int, float)) else 0)))
    if escova or marcas:
        r = nt.conta("MAXIMUM", r, .015)
    nt.poe(b, "Roughness", r)
    if aniso:
        nt.poe(b, "Anisotropy", aniso)
        tg = nt.no("ShaderNodeTangent", direction_type="UV_MAP", uv_map="UV")
        nt.poe(b, "Tangent", tg.outputs[0])
        if escova == "z":
            nt.poe(b, "Rotation", .25)
    if filme is not None:
        nt.poe(b, "Thin Film Thickness", filme(nt) if callable(filme) else filme)
        nt.poe(b, "Thin Film IOR", filme_ior)
    if normal is not None:
        nt.poe(b, "Normal", normal(nt))
    nt.t.links.new(b.outputs[0], out.inputs[0])
    m["bsdf"] = b.name
    return m


def aluminio(nome="aluminio_escovado", rug=.25, aniso=.55, escova="x", **kw):
    return metal(nome, "aluminio", rug, aniso, escova, **kw)


def cromo(nome="cromo", rug=.035, marcas=.05, **kw):
    return metal(nome, "cromo", rug, marcas=marcas, **kw)


def titanio(nome="titanio_anodizado", filme=60, rug=.2, **kw):
    return metal(nome, "titanio", rug, filme=filme, **kw)


def ouro(nome="ouro", rug=.16, **kw):
    return metal(nome, "ouro", rug, **kw)


def anodizado(nome, cor, rug=.26, aniso=.5, escova="x", filme_metal=.95):
    """Alumínio anodizado colorido: corante na camada porosa + verniz do óxido."""
    m, nt, out = novo(nome)
    v, nor = _escovado(nt, escova, 1.0, .3)
    r = nt.conta("ADD", rug, nt.conta("MULTIPLY", v, .06))
    p = nt.no("ShaderNodeBsdfPrincipled", {
        "Base Color": cor, "Metallic": filme_metal, "Roughness": r, "Anisotropic": aniso, "Normal": nor,
        "Coat Weight": .35, "Coat Roughness": .08, "Coat IOR": 1.6})
    tg = nt.no("ShaderNodeTangent", direction_type="UV_MAP", uv_map="UV")
    nt.poe(p, "Tangent", tg.outputs[0])
    nt.t.links.new(p.outputs[0], out.inputs[0])
    m["bsdf"] = p.name
    return m


def peca_anodizada(nome, cor, rug=.25, lado=.45):
    """A peça inteira: [face escovada, quina polida mais clara, lateral mais escura]. A quina é o que diz 'metal' ao olho."""
    return [anodizado(nome, cor, rug=rug, escova="x"),
            anodizado(nome + "_quina", tuple(min(1, .25 + 1.1 * q) for q in cor), rug=.09, escova="x"),
            anodizado(nome + "_lado", tuple(lado * q for q in cor), rug=.22, escova="z")]


def vidro(nome="cristal", cor=(1, 1, 1), ior=1.52, abbe=28, dispersao=1.0, rug=.0, absorve=None,
          densidade=1.0, sombra=.85, filme=0.0, normal=None):
    """Vidro com dispersão espectral. absorve=(r,g,b) tinge pela espessura (Beer-Lambert)."""
    m, nt, out = novo(nome)
    p = nt.no("ShaderNodeBsdfPrincipled", {
        "Base Color": cor, "Roughness": rug, "IOR": ior, "Transmission Weight": 1.0,
        "Transmission Dispersion Scale": dispersao, "Transmission Dispersion Abbe Number": abbe})
    if filme:
        nt.poe(p, "Thin Film Thickness", filme)
        nt.poe(p, "Thin Film IOR", 1.8)
    if normal is not None:
        nt.poe(p, "Normal", normal(nt))
    sup = p.outputs[0]
    if sombra:
        lp = nt.no("ShaderNodeLightPath")
        tr = nt.no("ShaderNodeBsdfTransparent", {"Color": tuple(.5 + .5 * c for c in (absorve or cor)[:3])})
        mx = nt.no("ShaderNodeMixShader", {0: nt.conta("MULTIPLY", lp.outputs["Is Shadow Ray"], sombra)})
        nt.t.links.new(sup, mx.inputs[1])
        nt.t.links.new(tr.outputs[0], mx.inputs[2])
        sup = mx.outputs[0]
    nt.t.links.new(sup, out.inputs[0])
    if absorve:
        va = nt.no("ShaderNodeVolumeAbsorption", {"Color": absorve, "Density": densidade})
        nt.t.links.new(va.outputs[0], out.inputs["Volume"])
    m["bsdf"] = p.name
    return m


def emissor(nome, cor=(1, 1, 1), forca=5.0, so_reflexo=False):
    m, nt, out = novo(nome)
    e = nt.no("ShaderNodeEmission", {"Color": cor, "Strength": forca})
    nt.t.links.new(e.outputs[0], out.inputs[0])
    m["bsdf"] = e.name
    return m


def laca(nome="laca_preta", cor=(.004, .004, .005), rug=.12, coat=1.0, coat_rug=.03):
    m, nt, out = novo(nome)
    p = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": cor, "Roughness": rug, "Coat Weight": coat,
                                           "Coat Roughness": coat_rug})
    nt.t.links.new(p.outputs[0], out.inputs[0])
    m["bsdf"] = p.name
    return m


def fosco(nome, cor=(.5, .5, .5), rug=.6, spec=.5, sss=0.0):
    m, nt, out = novo(nome)
    p = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": cor, "Roughness": rug, "Specular IOR Level": spec})
    if sss:
        nt.poe(p, "Subsurface Weight", sss)
        nt.poe(p, "Subsurface Scale", .06)
        nt.poe(p, "Subsurface Radius", (1, .6, .4))
    nt.t.links.new(p.outputs[0], out.inputs[0])
    m["bsdf"] = p.name
    return m


def apaga(m, atributo, tipo="INSTANCER", cor=(.0035, .0035, .004), rug=.30, spec=.35):
    """Mistura o material com laca preta: atributo 0 = peça apagada (some no fundo preto), 1 = material pleno."""
    nt = NT(m.node_tree)
    out = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    orig = out.inputs[0].links[0].from_socket
    # reflexo constante (sem Fresnel): vista rasante não acende um cinza no fundo
    pr = nt.no("ShaderNodeAddShader")
    nt.t.links.new(nt.no("ShaderNodeBsdfDiffuse", {"Color": cor}).outputs[0], pr.inputs[0])
    nt.t.links.new(nt.no("ShaderNodeBsdfAnisotropic", {"Color": (.08 * spec,) * 3, "Roughness": rug}).outputs[0], pr.inputs[1])
    mx = nt.no("ShaderNodeMixShader", {0: nt.atrib(atributo, tipo).outputs["Fac"]})
    nt.t.links.new(pr.outputs[0], mx.inputs[1])
    nt.t.links.new(orig, mx.inputs[2])
    nt.t.links.new(mx.outputs[0], out.inputs[0])
    return m


def escurece(m, func, dur):
    """Apaga o material inteiro ao longo do tempo: func(t) = 0 pleno, 1 preto. Serve para tirar do quadro
    um reflexo que, de perto, viraria fundo colorido."""
    from . import anim
    nt = NT(m.node_tree)
    out = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    orig = out.inputs[0].links[0].from_socket
    v = nt.no("ShaderNodeValue").outputs[0]
    mx = nt.no("ShaderNodeMixShader", {0: v})
    nt.t.links.new(orig, mx.inputs[1])
    nt.t.links.new(nt.no("ShaderNodeBsdfDiffuse", {"Color": (.0008, .0008, .0008, 1)}).outputs[0], mx.inputs[2])
    nt.t.links.new(mx.outputs[0], out.inputs[0])
    anim.anima(nt.t, v.path_from_id("default_value"), func, dur)
    return m


def empena(m, graus=2.5):
    """Inclina de leve a normal de cada objeto: cada letra espelha um pedaço diferente do estúdio, sem sair do lugar."""
    nt = NT(m.node_tree)
    r = nt.no("ShaderNodeObjectInfo").outputs["Random"]
    k = math.radians(graus)
    s = nt.conta("MULTIPLY", nt.conta("SINE", nt.conta("MULTIPLY", r, 77.7)), k)
    q = nt.conta("MULTIPLY", nt.conta("COSINE", nt.conta("MULTIPLY", r, 131.3)), k)
    n = nt.vet("NORMALIZE", nt.vet("ADD", nt.no("ShaderNodeNewGeometry").outputs["Normal"], nt.no("ShaderNodeCombineXYZ", {0: s, 1: q, 2: q})))
    bumps = [b for b in m.node_tree.nodes if b.type == "BUMP" and not b.inputs["Normal"].is_linked]
    for b in bumps:
        nt.poe(b, "Normal", n)
    if not bumps:
        nt.poe(bsdf(m), "Normal", n)
    return m


def bsdf(m):
    return m.node_tree.nodes[m["bsdf"]]


# espectro da marca (de cima para baixo no V de 2004), em linear
ESPECTRO = [(0.00, (.30, .02, .62)), (.10, (.12, .06, .80)), (.24, (.01, .22, .85)), (.38, (.00, .55, .55)),
            (.50, (.03, .55, .05)), (.62, (.75, .60, .00)), (.74, (.95, .24, .00)), (.87, (.90, .02, .03)),
            (1.0, (.85, .01, .25))]


def cor_espectro(x):
    """Cor linear da marca, x=0 violeta (topo) ... 1 magenta (base)."""
    x = min(1, max(0, x))
    for (a, ca), (b, cb) in zip(ESPECTRO, ESPECTRO[1:]):
        if x <= b:
            t = (x - a) / (b - a)
            return tuple(p + (q - p) * t for p, q in zip(ca, cb))
    return ESPECTRO[-1][1]
