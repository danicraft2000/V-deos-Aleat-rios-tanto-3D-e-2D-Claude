"""O bloco VAN / GUAR / DA e as assinaturas de cada programa.

Posições medidas sobre os lockups de 2004 (desinclinados), em alturas de maiúscula,
com origem no canto inferior esquerdo do G. Cada programa "nasce" de uma letra-semente
que já existe dentro de VANGUARDA.
"""
import math

import bpy
from mathutils import Matrix, Vector

from . import tipos

DX = {"VAN": (0.0, .505, 1.585), "GUAR": (0.0, 1.118, 1.812, 2.905), "DA": (0.0, .712)}
ID = {"VAN": ("V", "A", "N"), "GUAR": ("G", "U", "A2", "R"), "DA": ("D", "A3")}

# van/da = recuo das linhas; giro = inclinação em graus; semente = letra-mãe;
# nome = lista de (id, letra, x, base, altura) das letras menores
PROG = {
    "neutro": dict(van=.62, da=1.35, giro=0, semente=None, nome=[]),
    "curto": dict(van=.67, da=1.47, giro=15, semente=None, nome=[]),
    "news": dict(van=.25, da=2.0, giro=17.5, semente="N",
                 nome=[("e", "E", 2.72, .70, .70), ("w", "W", 3.14, .70, .70), ("s", "S", 3.83, .70, .70)]),
    "esporte": dict(van=1.17, da=2.55, giro=26, semente="R",
                    nome=[("e", "E", .80, -.20, .67), ("s", "S", 1.21, -.20, .67), ("p", "P", 1.70, -.20, .67),
                          ("o", "O", 2.16, -.20, .67), ("t", "T", 3.70, -.20, .67), ("e2", "E", 4.13, -.20, .67)]),
    "servico": dict(van=1.65, da=2.05, giro=18, semente="V",
                    nome=[("s", "S", .17, .84, .70), ("e", "E", .69, .84, .70), ("r", "R", 1.12, .84, .70),
                          ("i", "I", 2.27, .84, .70), ("c", "Ç", 2.45, .84, .70), ("o", "O", 3.13, .84, .70)]),
    "comunidade": dict(van=.42, da=1.62, giro=20, semente="D",
                       nome=[("c", "C", .72, -.03, .56), ("o", "O", 1.27, -.03, .56), ("m", "M", 1.86, -.03, .56),
                             ("u", "U", 2.45, -.03, .56), ("n", "N", 2.90, -.03, .56), ("i", "I", 3.40, -.03, .56),
                             ("a", "A", 2.44, -.63, .56), ("d", "D", 2.96, -.63, .56), ("e", "E", 3.45, -.63, .56)]),
    "especial": dict(van=.51, da=1.54, giro=0, semente="A3",
                     nome=[("e", "E", .02, -.80, .56), ("s", "S", .36, -.80, .56), ("p", "P", .77, -.80, .56),
                           ("e2", "E", 1.17, -.80, .56), ("c", "C", 1.49, -.80, .56), ("i", "I", 2.05, -.80, .56),
                           ("l", "L", 3.28, -.80, .56)]),
    "verao": dict(van=.52, da=1.51, giro=0, semente="A2",
                  nome=[("v", "V*", .17, -.22, .66), ("e", "E", .77, -.22, .66), ("r", "R", 1.17, -.22, .66),
                        ("o", "O", 2.86, -.22, .66)]),
    "inverno": dict(van=1.30, da=2.45, giro=0, semente="V",
                    nome=[("i", "I", .55, .82, .54), ("n", "N", .74, .82, .54), ("e", "E", 1.90, .82, .54),
                          ("r", "R", 2.24, .82, .54), ("n2", "N", 2.63, .82, .54), ("o", "O", 3.11, .82, .54)]),
    "espaco": dict(van=.75, da=2.03, giro=24, semente="A",
                   nome=[("e", "E", .08, .90, .62), ("s", "S", .45, .90, .62), ("p", "P", .90, .90, .62),
                         ("c", "Ç", 2.28, .90, .62), ("o", "O", 2.88, .90, .62)]),
    "agenda": dict(van=.27, da=2.0, giro=0, semente="A",
                   nome=[("g", "G", .77, .32, .67), ("e", "E", 1.52, .32, .67), ("n", "N", 1.95, .32, .67),
                         ("d", "D", 2.10, -.38, .67), ("a", "A", 2.57, -.38, .67)]),
    "video": dict(van=.36, da=1.50, giro=20, semente="V",
                  nome=[("i", "I", .98, .82, .55), ("d", "D", 1.18, .82, .55), ("e", "E", 1.68, .82, .55),
                        ("o", "O", 2.02, .82, .55)]),
    "papo": dict(van=.52, da=.69, giro=0, semente="A",
                 nome=[("p", "P", .72, 1.08, .52), ("p2", "P", 1.99, 1.08, .52), ("o", "O", 2.38, 1.08, .52)]),
    "gente": dict(van=.707, da=1.09, giro=0, semente="G",
                  nome=[("e", "E", 1.13, .20, .54), ("n", "N", 1.47, .20, .54), ("t", "T", 1.96, .20, .54),
                        ("e2", "E", 2.24, .20, .54)]),
    "motor": dict(van=.52, da=1.25, giro=0, semente="R",
                  nome=[("m", "M", .72, .21, .60), ("o", "O", 1.36, .21, .60), ("t", "T", 1.98, .21, .60),
                        ("o2", "O", 2.34, .21, .60)]),
    "mix": dict(van=.52, da=1.51, giro=0, semente=None, nome=[]),
    "aventura": dict(van=.55, da=1.60, giro=0, semente="A3",
                     nome=[]),
    "bomdia": dict(van=.92, da=1.95, giro=22, semente="V", nome=[]),
}
PASSO = 1.10


class Bloco:
    def __init__(self, cena, prog="neutro", mats=None, prof=.34, borda="classico", chanfro=.020, peso_nome="Demi",
                 mats_semente=None, mats_nome=None, prof_nome=.20, avanco=.16, borda_nome=None, passo=5.0,
                 com_nome=True, pai=None, max_seg=None, grade=None):
        self.cena, self.prog = cena, prog
        P = self.P = PROG[prog]
        self.o, self.base, self.nome = {}, {}, {}
        caixa = [1e9, -1e9, 1e9, -1e9]

        def inclui(x0, x1, z0, z1):
            caixa[0] = min(caixa[0], x0); caixa[1] = max(caixa[1], x1)
            caixa[2] = min(caixa[2], z0); caixa[3] = max(caixa[3], z1)
        self.raiz = cena.vazio(f"BLOCO_{prog}", pai=pai)
        col = cena.colecao("Tipografia")
        for linha, txt, x0, z0 in (("VAN", "VAN", P["van"], PASSO), ("GUAR", "GUAR", 0.0, 0.0),
                                   ("DA", "DA", P["da"], -PASSO)):
            for i, (ch, ident) in enumerate(zip(txt, ID[linha])):
                sem = P["semente"] == ident
                m = (mats_semente if sem and mats_semente else mats)
                glifo = "Ã" if (prog == "verao" and sem) else ch
                o = tipos.letra(glifo, f"{ident}_{linha}", m, col, prof=prof, borda=borda, b=chanfro, passo=passo,
                                max_seg=max_seg, grade=grade)
                x = x0 + DX[linha][i]
                self.o[ident] = o
                self.base[ident] = Vector((x, 0, z0))
                inclui(x, x + o["larg"], z0, z0 + 1)
        if com_nome:
            for ident, ch, x, z, h in P["nome"]:
                esp = not ch.endswith("*")
                o = tipos.letra(ch[0], f"nome_{ident}_{ch[0]}", mats_nome or mats_semente or mats, col, peso=peso_nome,
                                prof=prof_nome / h, borda=borda_nome or borda, b=chanfro * .8 / h, especial=esp,
                                passo=passo, max_seg=max_seg, grade=grade)
                o.data.transform(Matrix.Scale(h, 4))
                o["larg"] = o["larg"] * h
                self.nome[ident] = o
                self.base["n_" + ident] = Vector((x, -avanco, z))
                inclui(x, x + o["larg"], z, z + h)
        self.caixa = caixa
        c = self.centro = Vector(((caixa[0] + caixa[1]) / 2, 0, (caixa[2] + caixa[3]) / 2))
        # origem de cada letra no próprio centro (gira em torno de si) e bloco centrado na raiz
        for k, o in self.todas().items():
            tipos.centraliza(o, "xyz")          # o.location recebe o deslocamento
            d = Vector(o.location)
            self.base[k] = self.base[k] + d - c
            o.location = self.base[k]
            o.parent = self.raiz
        self.raiz.rotation_euler = (0, -math.radians(P["giro"]), 0)
        self.larg, self.alt = caixa[1] - caixa[0], caixa[3] - caixa[2]

    def todas(self):
        d = dict(self.o)
        d.update({"n_" + k: v for k, v in self.nome.items()})
        return d

    def mundo(self, k):
        """Posição final (repouso) do centro da letra no mundo."""
        g = self.P["giro"]
        return Matrix.Rotation(-math.radians(g), 3, "Y") @ self.base[k]


def texto(cena, palavra, mats=None, h=1.0, peso="Bold", esp=.03, prof=.3, borda="classico", chanfro=.02, pai=None,
          col="Tipografia", ajustes=None, especial=True, prefixo="t", passo=5.0, max_seg=None, grade=None):
    """Palavra solta, letras separadas, centrada na origem. Devolve lista de objetos (com .location de repouso)."""
    objs, x = [], 0.0
    aj = ajustes or {}
    for i, ch in enumerate(palavra):
        if ch == " ":
            x += .32
            continue
        o = tipos.letra(ch, f"{prefixo}{i}_{ch}", mats, cena.colecao(col), peso=peso, prof=prof / h, borda=borda,
                        b=chanfro / h, especial=especial, passo=passo, max_seg=max_seg, grade=grade)
        par = palavra[i - 1:i + 1] if i else ""
        x += aj.get(i, KERN.get(par, 0.0) if i else 0.0)
        o["x"] = x
        x += o["larg"] + esp
        objs.append(o)
    tot = x - esp
    for o in objs:
        o.data.transform(Matrix.Scale(h, 4))
        o["larg"] = o["larg"] * h
        o.location = ((o["x"] - tot / 2) * h, 0, -h / 2)
        base = Vector(o.location)
        o.location = (0, 0, 0)
        tipos.centraliza(o, "xyz")
        o.location = base + Vector(o.location)
        o.parent = pai
    return objs


# aproximação de pares (as diagonais do V e do A especiais se encaixam)
KERN = {"VA": -.50, "AV": -.09, "TU": .02, "TA": -.30, "DA": -.16, "UA": -.09, "RA": -.12, "PA": -.32, "LA": -.10,
        "NA": .02, "AN": .11, "NG": .02, "GU": .02, "AR": .13, "RD": .02, "IA": -.02, "OL": .03, "IO": .02,
        "VI": .0, "TO": .0, "OT": .0, "OR": .04, "MO": .02, "AD": .09, "BI": .02, "IN": .04, "UR": .04, "RB": .03}
