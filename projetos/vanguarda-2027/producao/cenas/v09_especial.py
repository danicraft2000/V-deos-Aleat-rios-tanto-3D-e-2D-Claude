"""09 · VANGUARDA ESPECIAL — "Totalidade"

Um eclipse. O bloco VAN GUAR DA é o astro que cobre o sol: primeiro contato (um fio de luz
correndo nos chanfros), a coroa solar com filamentos magnéticos, o anel de diamante atravessando
o olho do A no golpe grave da trilha e, na saída, o sol passa por cima do bloco e o metal nasce.
O A de DA fica incandescente e puxa ESPECIAL em ouro (n e k medidos do ouro real).
"""
import math

from mathutils import Vector

from vg import anim as A
from vg import luz
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 11.95
AUDIO = (62.90, 11.94)
STORY = [.9, 2.2, 3.3, 4.55, 5.6, 6.7, 7.7, 8.4, 10.6]


def coroa(c, nome, r0, tam, cor_in, cor_out, forca):
    """Coroa solar: filamentos radiais de ruído em coordenadas polares, com queda r^-n."""
    m, nt, out = M.novo("mat_" + nome)
    uv = nt.vet("SUBTRACT", nt.no("ShaderNodeTexCoord").outputs["UV"], (.5, .5, 0))
    r = nt.conta("MULTIPLY", nt.vet("LENGTH", uv), tam)
    dirv = nt.vet("NORMALIZE", uv)
    w = nt.valor = nt.no("ShaderNodeValue").outputs[0]
    fio = nt.no("ShaderNodeTexNoise", {"Vector": nt.vet("ADD", nt.vet("SCALE", dirv, esc=5.5), nt.vet("SCALE", dirv, esc=nt.conta("MULTIPLY", r, .10))),
                                       "W": w, "Scale": 1.0, "Detail": 6, "Roughness": .62, "Distortion": .25}, noise_dimensions="4D").outputs[0]
    petala = nt.no("ShaderNodeTexNoise", {"Vector": nt.vet("SCALE", dirv, esc=1.6), "W": w, "Scale": 1.0, "Detail": 1}, noise_dimensions="4D").outputs[0]
    x = nt.conta("DIVIDE", nt.conta("MAXIMUM", nt.conta("SUBTRACT", r, r0 * .92), .0), r0)
    alc = nt.conta("ADD", .35, nt.conta("MULTIPLY", nt.conta("POWER", petala, 3.0), 7.0))
    q = nt.conta("EXPONENT", nt.conta("MULTIPLY", nt.conta("DIVIDE", x, alc), -1.9))
    q2 = nt.conta("MULTIPLY", q, nt.faixa(fio, .28, .72, .10, 1.35))
    aro = nt.conta("EXPONENT", nt.conta("MULTIPLY", x, -14.0))
    f = nt.conta("ADD", q2, nt.conta("MULTIPLY", aro, 2.6))
    f = nt.conta("MULTIPLY", f, nt.faixa(r, tam * .27, tam * .08, 0, 1, "SMOOTHSTEP"))      # some cedo: longe do sol é preto
    cor = nt.rampa(nt.faixa(x, 0, 2.6), [(0, cor_in), (.30, (1, .60, .22)), (.55, (.75, .16, .10)), (.78, (.25, .05, .22)), (1, cor_out)])
    e = nt.no("ShaderNodeEmission", {"Color": cor, "Strength": nt.conta("MULTIPLY", f, forca)})
    tr = nt.no("ShaderNodeBsdfTransparent")
    ad = nt.no("ShaderNodeAddShader")
    nt.t.links.new(e.outputs[0], ad.inputs[0])
    nt.t.links.new(tr.outputs[0], ad.inputs[1])
    nt.t.links.new(ad.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"
    m["forca_no"] = [n.name for n in nt.t.nodes if n.type == "MATH"][-1]
    o = c.plano(nome, (tam, tam), (0, 0, 0), (math.radians(90), 0, 0), m)
    A.anima(nt.t, w.path_from_id("default_value"), lambda t: t * .16, c.dur)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    return o


def monta():
    c = Cena("09_especial", "Vanguarda Especial", DUR)
    c.pos.update(bloom=.25, limiar=1.5, tam=.55, teto=9.0, vinheta=.26, dispersao=.012, raios=dict(limiar=4.0, forca=.12, tam=.40, teto=14.0))
    P = luz.estudio(c, frente=.30, lateral=5, topo=4, amb=.20, cor_e=(1, .82, .60), cor_d=(.62, .78, 1))
    face = M.aluminio("face", rug=.23, aniso=.6, escova="x", riscos=.24)
    mats = [face, M.cromo("bisel", rug=.045), M.aluminio("lado", rug=.17, aniso=0, escova=None)]
    ouro = [M.ouro("ouro_face", rug=.24, escova="x", aniso=.5, riscos=.2), M.ouro("ouro_bisel", rug=.06), M.ouro("ouro_lado", rug=.18)]
    b = Bloco(c, "especial", mats, prof=.46, mats_nome=ouro, prof_nome=.26, avanco=.30)
    luz.desalinha(b, 1.4, 8)

    # ------------------------------------------------ o sol e sua rota atrás das letras
    a3 = b.base["A3"]
    olho = Vector((a3.x + .10, 0, a3.z + .10))
    sol = [(0, (-3.4, 7, -.9)), (1.9, (-2.3, 7, -.3)), (3.0, (-.2, 7, .25)), (4.0, (.9, 7, -.2)), (4.55, (olho.x * 1.55, 7, olho.z * 1.42)), (5.6, (.4, 7, .7)),
           (6.56, (-.4, 7, 1.9)), (7.5, (-.2, 6.6, 2.6)), (8.25, (0, 6.4, 2.35)), (11.95, (0, 6.4, 2.1))]
    ps = lambda t: Vector(A.spline(t, sol))
    disco = c.painel("Sol", (0, 7, 0), (0, 0, 0), (1.15, 1.15), 34, (1, .80, .58), modo="disco", borda=.25, camera=True, vazado=True)
    disco.rotation_euler = (math.radians(90), 0, 0)
    # depois da ignição a trilha ainda bate duas vezes (9,20 e 9,75 s): o sol lampeja e o ouro responde
    eco = lambda t, tau: 1.0 * A.queda(t - 9.20, tau) + .6 * A.queda(t - 9.75, tau)
    brilho = lambda t: .55 * eco(t, .32) + (.05 + .55 * A.suave(A.faixa(t, .2, 2.8)) + .55 * A.queda(t - 3.01, .5) * (t >= 3.01) + 1.5 * A.queda(t - 4.5, .45) * (t >= 4.5)
                        + .35 * A.suave(A.faixa(t, 6.2, 7.5)) + .8 * A.queda(t - 8.25, .5) * (t >= 8.25)) * (1 - .72 * A.suave(A.faixa(t, 8.5, 10.4)))
    c.forca_painel(disco, brilho)
    cor = coroa(c, "Coroa", .60, 17.0, (1, .84, .64), (.05, .04, .22), 2.3)
    c.forca_painel(cor, lambda t: .10 + .9 * min(.66, brilho(t)))           # no anel de diamante quem cresce é o disco, não a névoa: em volta dele continua preto
    for o, dy in ((disco, 0), (cor, .15)):
        A.anima(o, "location", lambda t, dy=dy: tuple(ps(t) + Vector((0, dy, 0))), DUR)
    # a mesma luz, agora iluminando de verdade as laterais (contraluz real)
    lz = c.area("Luz do sol", (0, 7, 0), (0, 0, 0), (1.3, 1.3), 2600, (1, .86, .66), disco=True)
    A.anima(lz, "location", lambda t: tuple(ps(t)), DUR)
    A.anima(lz, "rotation_euler", lambda t: tuple((-ps(t) + Vector((0, -2, 0))).to_track_quat("-Z", "Y").to_euler()), DUR)
    A.anima(lz.data, "energy", lambda t: 1500 * (.25 + brilho(t)), DUR)
    for i, (x, cor_) in enumerate(((-4.5, (.25, .35, 1.0)), (4.5, (1.0, .16, .10)))):
        q = c.area(f"Franja {i}", (x, 3.6, -.4), (0, 0, 0), (.4, 4.5), 260, cor_)
        A.anima(q.data, "energy", lambda t: 260 * A.suave(A.faixa(t, 1.4, 3.4)), DUR)

    # ------------------------------------------------ frente: só depois da totalidade
    L = luz.degrade(c, 1.15, cores=((1, .93, .82), (.86, .90, 1), (1, .97, .92)))
    sobe = lambda t: A.suave(A.faixa(t, 6.4, 8.1))
    luz.acende(c, L, sobe)
    luz.acende(c, {k: v for k, v in P.items() if k in ("frente", "faixa", "topo")}, lambda t: .02 + .98 * sobe(t))
    luz.acende(c, {k: v for k, v in P.items() if k in ("esq", "dir")}, lambda t: .10 + .9 * sobe(t))
    c.anima_mundo(forca=lambda t: .01 + .19 * sobe(t))

    # ------------------------------------------------ A incandescente -> ouro + ESPECIAL
    A3 = b.o["A3"]
    q_m = M.metal("A_fornalha", "ouro", rug=.24, escova="x", aniso=.5, riscos=.2)
    nt = M.NT(q_m.node_tree)
    sup = M.bsdf(q_m)
    em = nt.no("ShaderNodeEmission", {"Color": (1, .27, .03), "Strength": 0.0})
    ad = nt.no("ShaderNodeAddShader")
    saida = next(n for n in nt.t.nodes if n.type == "OUTPUT_MATERIAL")
    nt.t.links.new(sup.outputs[0], ad.inputs[0])
    nt.t.links.new(em.outputs[0], ad.inputs[1])
    nt.t.links.new(ad.outputs[0], saida.inputs[0])
    A.anima(nt.t, em.inputs[1].path_from_id("default_value"), lambda t: (4.5 * A.queda(t - 8.25, .55) + 1.9 * eco(t, .40) + .10 if t >= 8.25 else .9 * A.entra(A.faixa(t, 7.6, 8.25), 3)), DUR)
    A3.data.materials[0], A3.data.materials[1], A3.data.materials[2] = q_m, ouro[1], ouro[2]
    # antes da ignição ele é igual aos outros: troca só de luz (o escuro esconde)
    ordem = ["e", "s", "p", "e2", "c", "i", "l"]
    for i, k in enumerate(ordem):
        o = b.nome[k]
        base = b.base["n_" + k].copy()
        t0 = 7.13 + i * .15
        A.anima(o, "location", lambda t, base=base, t0=t0: (base.x, base.y - .0, base.z - .75 * (1 - A.sai(A.faixa(t, t0, t0 + .75), 4))), DUR)
        A.anima(o, "rotation_euler", lambda t, t0=t0, i=i: (math.radians(-94) * (1 - A.sai(A.faixa(t, t0, t0 + .95), 4)) + .16 * A.pulso(t - 9.20 - .018 * i, 4.6, .07) + .10 * A.pulso(t - 9.75 - .018 * i, 4.6, .07), 0, 0), DUR)
        A.visivel(o, [(0, False), (t0, True)])

    # ------------------------------------------------ câmera: telescópio (macro -> recuo -> órbita curta)
    c.camera(85, f=.5)
    g = b.base["G"]
    kp = [(0, (g.x - 1.0, -3.0, g.z + .95)), (1.3, (g.x + .5, -3.2, g.z + .75)), (2.4, (-.6, -6.8, .35)), (3.05, (-.3, -9.6, .1)), (4.0, (1.4, -9.0, -.4)), (4.55, (1.9, -8.6, -.75)),
          (5.6, (-1.6, -8.8, -.9)), (6.6, (-2.3, -9.3, -.2)), (8.2, (-.2, -10.3, .05)), (11.95, (0, -9.5, 0))]
    ka = [(0, (g.x - .35, 0, g.z + .30)), (1.3, (g.x + .55, 0, g.z + .5)), (2.4, (-.3, 0, .2)), (3.05, (0, 0, 0)), (4.0, (.3, 0, -.25)), (4.55, (olho.x * .55, 0, olho.z * .55)), (5.6, (0, 0, 0)), (8.2, (0, 0, 0)), (11.95, (0, 0, 0))]
    c.anima_camera(lambda t: A.spline(t, kp), lambda t: A.spline(t, ka), lambda t: A.trilha(t, [(0, 18), (2.6, 3), (4.5, -4), (6.6, 4), (8.4, 0)]),
                   foco=lambda t: (0, -.05, 0), lente=lambda t: A.trilha(t, [(0, 95), (1.6, 88), (3.05, 48), (4.55, 52), (8.2, 47), (11.95, 47)]),
                   fstop=lambda t: A.trilha(t, [(0, .55), (3, .6)]), treme=.008)
    c.raios_de(ps, lambda t: .13 * min(.66, brilho(t)) + .01)
    return c
