"""Dados e contas compartilhadas da Vanguarda Motor 2004 (sem depender do Blender).

Eixos do mundo:  X = sentido de leitura = eixo do virabrequim;  Y = para cima no plano das letras;
                 Z = normal das letras = eixo dos pistoes (aponta para a camera no fim).
1 unidade = 1000 unidades da fonte (altura da maiuscula = 0,740).  Origem = origem do desenho do G.
z = 0 e o plano da marca pronta e tambem o meio do curso dos pistoes.
"""
import json, os
import numpy as np

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
D = json.load(open(os.path.join(RAIZ, 'dados', 'animacao.json')))
QUADROS, FPS = 313, 30
LETRAS9 = ['V', 'A1', 'N', 'G', 'U', 'A2', 'R', 'D', 'A3']
GLIFO = {'V': 'V', 'A1': 'A', 'N': 'N', 'G': 'G', 'U': 'U', 'A2': 'A', 'R': 'R', 'D': 'D', 'A3': 'A', 'M': 'M', 'O1': 'O', 'T': 'T', 'O2': 'O', 'R2': 'R'}
NOME = {'V': '01_V', 'A1': '02_A', 'N': '03_N', 'G': '04_G', 'U': '05_U', 'A2': '06_A', 'R': '07_R', 'D': '08_D', 'A3': '09_A',
        'M': '10_M', 'O1': '11_O', 'T': '12_T', 'O2': '13_O', 'R2': '14_R'}
CILINDROS = ['G', 'U', 'A2', 'R']           # so a fileira GUAR tem pino de pistao; a biela que aparece no original e a do G
PROF = 0.491                                 # espessura das letras prontas (medida no video)
CHANFRO = 0.0081                             # chanfro frontal medido
CHANFRO_LETRA = 0.0155                       # letras finais (aco e azul): chanfro de 45 graus, largura medida nos quadros 152 a 300

# troca pistao -> letra: cada peca troca no quadro em que esta encoberta por outra peca ou pelo fogo (como em 2004)
TROCA = {'V': 135, 'A1': 135, 'N': 141, 'U': 135, 'G': 140, 'A2': 140, 'D': 140, 'A3': 147, 'R': 148}
FIM_MECANICA = 137                           # virabrequim e biela saem de cena, encobertos pela explosao
PMS = {'G': 93, 'R': 123, 'G2': 133, 'R2': 163}   # quadro em que o pistao chega ao topo: e ali que cada explosao comeca
R_AZUL = (175.0, 184.0)                      # R de aco -> R azul (fusao medida)
MOTO_ENTRA = 188
PRETO_INICIO, PRETO_FIM = 3, 303             # 1-2 e 303-313 sao pretos no original


def suave(x, a, b):
    u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)


_cam = np.array(D['camera']['quadros'])


def camera(f):
    """posicao, inclinacao, guinada, rolagem no quadro f (aceita fracao)"""
    f = float(np.clip(f, 1, QUADROS)); i = np.arange(1, QUADROS + 1); return np.array([np.interp(f, i, _cam[:, j]) for j in range(6)])


def eixos(p, s, r):
    """linhas: direita, cima, tras (= -olhar) da camera.  inclinacao 0 = olha em +X; 90 = de frente para as letras"""
    p, s, r = np.radians([p, s, r]); l0 = np.array([np.cos(p), 0, -np.sin(p)]); u0 = np.array([np.sin(p), 0, np.cos(p)]); y = np.array([0, 1., 0])
    olhar = np.cos(s) * l0 + np.sin(s) * y; r1 = -np.cos(s) * y + np.sin(s) * l0
    return np.stack([np.cos(r) * r1 + np.sin(r) * u0, -np.sin(r) * r1 + np.cos(r) * u0, -olhar])


def matriz_camera(f):
    c = camera(f); M = np.eye(4); M[:3, :3] = eixos(*c[3:]).T; M[:3, 3] = c[:3]; return M


def projetar(f, X, largura=1280, altura=720):
    """projecao no quadro 16:9 nativo (pixels quadrados, mesmo campo vertical do original)"""
    c = camera(f); Y = (np.atleast_2d(X) - c[:3]) @ eixos(*c[3:]).T; w = -Y[:, 2]; k = D['optica']['FY'] * altura / 720.
    return np.stack([largura / 2 + k * Y[:, 0] / w, altura / 2 - k * Y[:, 1] / w], 1), w


CAMPO_V = 2 * np.degrees(np.arctan(360. / D['optica']['FY']))

# ---- 16:9 (1280x720) -> referencia 960x720
def para_referencia(x, y, altura=720):
    k = altura / 720.; return (x / k - 640.) * D['optica']['FX'] / D['optica']['FY'] + D['optica']['CX'], y / k + (D['optica']['CY'] - 360.)

# ---- mecanica
VB = D['virabrequim']; PT = D['pistoes']; BI = D['biela']; CURSO = D['curso']
F0, PERIODO, EIXO_Y, EIXO_Z = VB['f0'], VB['periodo'], VB['eixo_y'], VB['eixo_z']
PINO = PT['pino_abaixo_coroa']


def z_pistao(k, f):
    return float(np.interp(f, np.arange(1, QUADROS + 1), PT['z_coroa'][k]))


def curso(f):
    """fracao do curso: inteiro ate o quadro 110 e dai cai em linha reta ate parar no 212 (medido nas nove letras)"""
    return float(np.clip((CURSO['termina'] - f) / (CURSO['termina'] - CURSO['para_de_cheio']), 0, 1))


def teta(f):
    """giro do virabrequim em radianos (horario visto pela camera): 18 graus por quadro"""
    return 2 * np.pi * (f - F0) / PERIODO


def subida(f):
    """a frente do virabrequim sobe devagar depois do quadro 43 no original (0,0104 por quadro, medido ate o 54); volta ao lugar enquanto esta fora do quadro"""
    return float(np.interp(f, [43.5, 56., 60., 72.], [0., .130, .130, 0.]))


def _vaivem(x):
    """balanco da biela: chaves 0, +1, 0, -1 a cada 5 quadros ligadas pela curva Catmull-Rom, a padrao dos programas 3D da epoca (x = quadros desde o ponto mais alto)"""
    x = x / BI['chaves_a_cada']; i = int(np.floor(x)); t = x - i; a, b, c, d = [(0., 1., 0., -1.)[(i + j) % 4] for j in (-1, 0, 1, 2)]
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)


def biela(f):
    """biela rigida presa ao pino do pistao do G (a unica que aparece em 2004): centro do olhal (y, z) e giro em torno de X"""
    a = np.radians(BI['balanco_graus']) * curso(f) * _vaivem(f - F0); L = BI['comprimento']
    return np.array([PT['pino_y'] - L * np.sin(a), z_pistao('G', f) - PINO - L * np.cos(a)]), -a


def dx_moto(f):
    """deslize de MOTO: entra pela direita em velocidade quase constante e para no quadro 212"""
    return float(np.interp(f, np.arange(1, QUADROS + 1), D['moto']['dx']))


def inclina_moto(f):
    """inclinacao de MOTO para a direita (x += k * altura): 29% durante o deslize e um balanco que se apaga no 232"""
    return float(np.interp(f, np.arange(1, QUADROS + 1), D['moto']['inclinacao']))


if __name__ == '__main__':
    print('campo vertical %.3f graus' % CAMPO_V); print('olhal da biela:', [np.round(biela(f)[0], 3).tolist() for f in (28, 33, 38, 43)])
