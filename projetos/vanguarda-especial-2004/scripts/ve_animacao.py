"""Animacao das letras e das luzes, a partir de dados/animacao.json (tudo medido no original)."""
import bpy, json, os
import ve_camera
from ve_curvas import anima, valor

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def abre(letras, E):
    """ESPECIAL se abre a partir de um ponto dentro do ultimo A (que fica parado): cada letra sai de perto do centro e vai para o seu
    lugar com a mesma curva; C, I e L tem um pequeno desvio proprio, medido. Enquanto as letras estao umas sobre as outras, cada
    uma fica um chanfro a frente da vizinha da esquerda, e todas atras do A (faces no mesmo plano confundem o Cycles). Esse recuo e feito na direcao da camera, com a letra maior na mesma
    proporcao, e por isso nao muda nada na tela: so decide quem cobre quem"""
    cv, _ = ve_camera.carregar(); Q = range(int(E['abertura'][0][0]), int(E['abertura'][-1][0]) + 1, 4); parte = lambda c, k, q: valor([[p[0], p[k]] for p in c], q)
    for n, nome in enumerate(E['empilhamento'], 1):
        ob = letras['ESPECIAL_' + nome]; x0, y0 = ob.location.x, ob.location.y; d = E['desvio'].get(nome, [[0, 0., 0.]]); T = []
        for q in Q:
            C = ve_camera.pose(cv, q)[1]; x = E['centro'] + valor(E['abertura'], q) * (x0 - E['centro']) + parte(d, 1, q); y = y0 + valor(E['altura'], q) + parte(d, 2, q); r = n * E['recuo'] * valor(E['recuo_some'], q); k = 1. + r / C[2]; T.append((q, C[0] + (x - C[0]) * k, C[1] + (y - C[1]) * k, -r, k))
        for i in range(3): anima(ob, 'location', [(t[0], t[1 + i]) for t in T], i); anima(ob, 'scale', [(t[0], t[4]) for t in T], i)


def criar(letras, A=None):
    """ESPECIAL (com o ultimo A em ouro) aparece por cima de VANGUARDA, que continua inteira e de metal por baixo.
    O branco do clarao nao esta nas letras: sao os raios dourados, muito fortes, passando por cima do ultimo A"""
    A = A or json.load(open(os.path.join(RAIZ, 'dados', 'animacao.json'), encoding='utf-8')); E, L = A['especial'], A['laterais']
    for nome, ob in letras.items():
        if nome.startswith('ESPECIAL'): anima(ob, '["opacidade"]', [(0, 0.), (E['opacidade'][0][0], 1.)], degrau=True)   # antes disso nao existe; a entrada suave da camada e no compositor
    abre(letras, E)
    for nome, ob in letras.items():   # branco acetinado so depois da abertura: por tras, o fio do chanfro da frente continua no metal de 2004. No 108 a frente nao aparece, e a troca nao se ve
        if not nome.startswith('ESPECIAL'): anima(ob, '["branco"]', A['branco']['acende'] + (A['branco']['apaga_D_e_ultimo_A'] if nome in ('D', 'A3') else []))   # as duas que somem no clarao voltam ao metal de 2004: a silhueta do D no fim fica como no original
    for arvore, nos in ((bpy.data.node_groups['Entrada das cores'], ('acende_longe', 'acende_meio', 'acende_perto', 'acende_ultimo')), (bpy.data.materials['LATERAL'].node_tree, ('laterais_opacas',)), (bpy.data.materials['METAL_CHANFRO'].node_tree, ('canto_de_tras',)), (bpy.data.node_groups['Interior do metal'], ('interior_tras', 'interior_frente'))):
        for no in nos: anima(arvore.nodes[no].outputs[0], 'default_value', L[no])
