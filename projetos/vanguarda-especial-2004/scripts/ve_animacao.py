"""Animacao das letras e das luzes, a partir de dados/animacao.json (tudo medido no original)."""
import bpy, json, os
from ve_curvas import anima

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def criar(letras, A=None):
    """ESPECIAL (com o ultimo A em ouro) aparece por cima de VANGUARDA, que continua inteira e de metal por baixo.
    O branco do clarao nao esta nas letras: sao os raios dourados, muito fortes, passando por cima do ultimo A"""
    A = A or json.load(open(os.path.join(RAIZ, 'dados', 'animacao.json'), encoding='utf-8')); E, L = A['especial'], A['laterais']
    for nome, ob in letras.items():
        if not nome.startswith('ESPECIAL'): continue
        anima(ob, '["opacidade"]', E['opacidade_do_A' if nome == 'ESPECIAL_A' else 'opacidade'])
        if nome == 'ESPECIAL_A': continue                                                    # fica parado sobre o ultimo A de VANGUARDA
        x, y = ob.location.x, ob.location.y; anima(ob, 'location', [(q, E['centro'] + e * (x - E['centro'])) for q, e in E['abertura']], 0)   # as letras se abrem a partir de um ponto dentro do A
        anima(ob, 'location', [(q, y + d) for q, d in E['altura']], 1)
    for arvore, nos in ((bpy.data.materials['LATERAL'].node_tree, ('acende_longe', 'acende_meio', 'acende_perto', 'acende_ultimo', 'laterais_opacas')), (bpy.data.node_groups['Interior do metal'], ('interior_tras', 'interior_frente'))):
        for no in nos: anima(arvore.nodes[no].outputs[0], 'default_value', L[no])
