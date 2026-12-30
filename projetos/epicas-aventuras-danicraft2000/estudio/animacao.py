"""O filme da abertura: a lista das tomadas, na batida da música, e a gravação em vídeo.

Os tempos estão em batidas (84,02 por minuto). Cada tomada vai até o começo da próxima.
"""
import bisect
import subprocess

from . import cenas_fim as fim
from . import cenas_inicio as inicio
from . import cenas_meio as meio
from .abertura import FIM
from .filme import FPS, Filmagem, Tela
from .motor import RAIZ, usar_nucleos
from .previa import EFEITO, quadro_da_batida

GUARDA = RAIZ / "build" / "animacao"

TOMADAS = (
    # cenas 1 a 3: a família em 1995 e a tempestade azul do Laboratório
    (0, inicio.calendario), (3, inicio.videogame), (5, inicio.familia), (10, inicio.janela), (13, inicio.tv_fora_do_ar), (15, inicio.familia_assustada),
    (20, inicio.maquina_liga), (24, inicio.laboratorio_inteiro), (27, inicio.gargalhada),
    # cenas 4 a 6: os raios viram o Relógio de Poder, e os 5 se transformam
    (30, inicio.raios_nos_relogios), (33, inicio.olha_o_pulso), (35, inicio.nasce_o_relogio),
    *((39 + 3 * i + b, cenas[i]) for i in range(5) for b, cenas in ((0, inicio.ROSTOS), (1, inicio.APERTOS), (1.75, inicio.MUTANTES_))),
    (54, inicio.cinco_transformados),
    # cenas 7 a 9: o logo, a equipe, os minis e os robôs do mal
    (58, meio.logo_bate), (62, meio.equipe), (67, meio.portao_abre), (72, meio.amongo_manda), (76, meio.minis_correm), (81, meio.horda),
    (85, meio.robos_acordam), (89, meio.chalao_com_medo), (92, meio.robos_atacam), (95, meio.chalao_foge),
    # cenas 10 e 11: os 5 relógios, os olhos dos vilões e o efeito de escurecer
    *((100 + 1.5 * i, meio.UM_PUNHO[i]) for i in range(5)), (107.5, meio.cinco_punhos), (112, meio.olhos_dos_viloes), (118.41, meio.escurecer_tudo),
    # cenas 12 e 13: a batalha e o golpe final
    (120, fim.investida), (122, fim.contra_ataque), (124, fim.samu_luta), (126, fim.martelada), (128, fim.rafa_corta), (130, fim.leo_chuta), (132, fim.choque),
    (136, fim.mira), (139, fim.raio_dos_cinco), (142, fim.viloes_voam), (147, fim.logo_volta),
    # cenas 14 e 15: o pôr do sol e os créditos finais
    (153, fim.por_do_sol), (161, fim.rostos_ao_sol), (165, fim.punhos_no_sol), (169, fim.creditos),
)
INICIOS = [quadro_da_batida(b) for b, _ in TOMADAS] + [round(FIM * FPS)]
TOTAL = INICIOS[-1]
APAGA = 60  # quadros da imagem sumindo no final
assert EFEITO in INICIOS


def fazer_quadro(n, escala=1.5):
    """Um quadro do filme pronto (Tela). escala 1.5 = 1920 x 1080."""
    i = bisect.bisect_right(INICIOS, n) - 1
    t = Tela(0, 0, 1280, 720, escala=escala)
    f = Filmagem(t, n, n - INICIOS[i], INICIOS[i + 1] - INICIOS[i], INICIOS[i] / FPS)
    TOMADAS[i][1](f)
    f.acende()
    t.bloom(0.85, 24, 0.35)
    t.vinheta(0.35)
    f.lisa((0, 0, 0), 1 - (TOTAL - 1 - n) / APAGA if TOTAL - 1 - n < APAGA else 0)
    return t


def pedacos(a=0, b=None, maior=48):
    """Divide o filme em pedaços pequenos sem misturar tomadas (cada uma usa os seus desenhos)."""
    b = TOTAL if b is None else min(b, TOTAL)
    lista = []
    for x, y in zip(INICIOS, INICIOS[1:]):
        x, y = max(x, a), min(y, b)
        if x < y:
            n = max(1, round((y - x) / maior))
            c = [x + (y - x) * i // n for i in range(n + 1)]
            lista += zip(c, c[1:])
    return lista


def gravar_pedaco(trabalho):
    """Grava os quadros de a até b (sem contar o b) num arquivo só dele."""
    a, b, escala, qualidade, destino = trabalho
    usar_nucleos(1)
    if destino.exists():
        return b - a
    larg, alt, novo = round(1280 * escala), round(720 * escala), destino.with_suffix(".parte.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{larg}x{alt}", "-r", str(FPS), "-i", "-",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-threads", "1", "-preset", "fast", "-tune", "animation", "-crf", str(qualidade), "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(novo)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        for n in range(a, b):
            p.stdin.write(fazer_quadro(n, escala).imagem().convert("RGB").tobytes())
        p.stdin.close()
    if p.returncode:
        raise RuntimeError(f"o ffmpeg não conseguiu gravar {destino}")
    novo.rename(destino)
    return b - a


def juntar(arquivos, saida, musica=None, pular=0.0, a=0, b=None):
    """Cola os pedaços num vídeo só e põe a música, sumindo no final."""
    lista, dura = GUARDA / "lista.txt", ((TOTAL if b is None else min(b, TOTAL)) - a) / FPS
    lista.write_text("".join(f"file '{p.resolve()}'\n" for p in arquivos))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista)]
    if musica:
        cmd += ["-ss", f"{pular + a / FPS:.3f}", "-t", f"{dura:.3f}", "-i", str(musica), "-map", "0:v", "-map", "1:a", "-af", f"afade=t=out:st={dura - 1.5:.3f}:d=1.5", "-c:a", "aac", "-b:a", "192k"]
    subprocess.run([*cmd, "-c:v", "copy", "-movflags", "+faststart", str(saida)], check=True)
