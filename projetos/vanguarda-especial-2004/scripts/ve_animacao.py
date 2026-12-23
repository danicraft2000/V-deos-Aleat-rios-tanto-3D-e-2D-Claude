"""Animacao das letras e das luzes, a partir de dados/animacao.json (tudo medido no original)."""
import bpy, json, os
from ve_curvas import anima

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def criar(letras, A=None):
    A = A or json.load(open(os.path.join(RAIZ, 'dados', 'animacao.json'), encoding='utf-8')); E, F, L = A['especial'], A['ultimo_a'], A['laterais']; ult = 'A3'
    for nome, ob in letras.items():
        if not nome.startswith('ESPECIAL'): continue
        if nome == 'ESPECIAL_A': continue
        x = ob.location.x; anima(ob, 'location', [(q, E['centro'] + e * (x - E['centro'])) for q, e in E['abertura']], 0); anima(ob, '["opacidade"]', E['opacidade'])
    # o ultimo A troca de camada (VANGUARDA -> ESPECIAL) antes de comecar a brilhar: e a mesma letra, no mesmo lugar
    t = F['troca']; anima(letras[ult], '["opacidade"]', [(0, 1.), (t, 0.)], degrau=True); a = letras['ESPECIAL_A']; anima(a, '["opacidade"]', [(0, 0.), (t, 1.)], degrau=True); anima(a, '["quente"]', F['quente']); anima(a, '["ouro"]', F['ouro'])
    for mat, nos in (('LATERAL', dict(acende=L['acende'], forca_brilho=L['brilho'], opacidade_laterais=L['opacidade'])), ('RAIOS_FONTE', dict(acende=L['acende_raios']))):
        for no, c in nos.items(): anima(bpy.data.materials[mat].node_tree.nodes[no].outputs[0], 'default_value', c)
