"""Lista de todo mundo da série: nome, desenho, tamanho da caixa e cor da etiqueta."""
from dataclasses import dataclass
from typing import Callable

from . import adultos, herois, mutantes, viloes
from .motor import Tela


@dataclass(frozen=True)
class Pessoa:
    arquivo: str
    nome: str
    desenho: Callable
    caixa: tuple  # x0, y0, x1, y1: onde o desenho cabe certinho
    cor: tuple  # cor da etiqueta com o nome
    contorno: float = 1.0  # reforço da silhueta

    @property
    def larg(self):
        return self.caixa[2] - self.caixa[0]

    @property
    def alt(self):
        return self.caixa[3] - self.caixa[1]

    def folha(self, escala, margem=6.0):
        """Desenha a pessoa numa Tela transparente só dela."""
        x0, y0, x1, y1 = self.caixa
        t = Tela(x0 - margem, y0 - margem, x1 + margem, y1 + margem, escala=escala)
        self.desenho(t)
        t.contorno_geral(self.contorno)
        return t


_LISTA = [
    # heróis normais
    Pessoa("samu_gamer", "SAMU_GAMER", herois.samu, (11, 277, 259, 709), (226, 40, 44)),
    Pessoa("danicraft2000", "DANICRAFT2000", herois.danicraft, (241, 193, 468, 708), (122, 44, 224)),
    Pessoa("rafa_pro_rei", "RAFA_PRO_REI", herois.rafa, (462, 189, 675, 692), (224, 36, 196)),
    Pessoa("lcjunior2", "LCJUNIOR2", herois.lcjunior, (631, 214, 985, 693), (36, 168, 58)),
    Pessoa("leo", "LÉO", herois.leo, (993, 286, 1229, 691), (14, 128, 140)),
    # heróis mutantes
    Pessoa("danicraft2000_mutante", "DANICRAFT2000", mutantes.dani_cachorro, (-16, -46, 249, 398), (122, 44, 224)),
    Pessoa("samu_gamer_mutante", "SAMU_GAMER", mutantes.samu_cachorro, (-16, -46, 249, 398), (226, 40, 44)),
    Pessoa("rafa_pro_rei_mutante", "RAFA_PRO_REI", mutantes.rafa_raposa, (-16, -46, 249, 398), (224, 36, 196)),
    Pessoa("lcjunior2_mutante", "LCJUNIOR2", mutantes.lc_ursinho, (-16, -46, 249, 398), (36, 168, 58)),
    Pessoa("leo_mutante", "LÉO", mutantes.leo_galo, (-16, -46, 249, 398), (14, 128, 140)),
    # família e adultos
    Pessoa("pai_de_danicraft2000", "PAI", adultos.pai, (223, 43, 538, 711), (34, 120, 74), 1.2),
    Pessoa("mae_de_danicraft2000", "MÃE", adultos.mae, (717, 35, 1173, 721), (226, 20, 140), 1.4),
    Pessoa("senhor_do_uniforme_verde", "SENHOR DO UNIFORME VERDE", adultos.senhor, (33, -8, 313, 444), (24, 110, 70), 1.2),
    # vilões e companhia
    Pessoa("prefeito_fake", "PREFEITO FAKE", viloes.prefeito, (89, 9, 584, 715), (0, 150, 170), 1.4),
    Pessoa("xerife_mal", "XERIFE MAL", viloes.xerife, (632, 90, 900, 719), (150, 72, 24), 1.2),
    Pessoa("saulo", "SAULO", viloes.saulo, (243, 11, 518, 608), (220, 30, 40), 1.2),
    Pessoa("saule", "SAULE", viloes.saule, (186, 11, 461, 608), (36, 70, 226), 1.2),
    Pessoa("amongo", "AMONGO", viloes.amongo, (232, 261, 491, 626), (236, 112, 0), 1.2),
    Pessoa("dona_iguilda", "DONA IGUILDA", viloes.iguilda, (605, 58, 812, 625), (150, 60, 210), 1.2),
    Pessoa("dona_iguilda_robo", "DONA IGUILDA ROBÔ", viloes.iguilda_robo, (341, 58, 1079, 633), (200, 30, 44), 1.2),
]
ELENCO = {p.arquivo: p for p in _LISTA}
