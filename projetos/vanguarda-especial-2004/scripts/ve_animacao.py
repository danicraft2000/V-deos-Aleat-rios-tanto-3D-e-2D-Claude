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
        anima(ob, '["opacidade"]', E['opacidade'])
        if nome != 'ESPECIAL_A': x = ob.location.x; anima(ob, 'location', [(q, E['centro'] + e * (x - E['centro'])) for q, e in E['abertura']], 0)   # as letras se abrem a partir do A
    for mat, nos in (('LATERAL', {k: L[k] for k in ('acende_longe', 'acende_meio', 'acende_perto', 'laterais_opacas')}), ('RAIOS_FONTE', dict(acende=L['acende_raios']))):
        for no, c in nos.items(): anima(bpy.data.materials[mat].node_tree.nodes[no].outputs[0], 'default_value', c)
