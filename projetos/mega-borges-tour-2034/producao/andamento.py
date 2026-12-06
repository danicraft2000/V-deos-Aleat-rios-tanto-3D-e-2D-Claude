"""Mostra o andamento do render longo: % pronto, quadros feitos/faltando, previsão de término."""
import json, os, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
def ler_tomadas():
    """Lê a lista TOMADAS de cena/tomadas.py sem importar o Blender."""
    import ast
    arv = ast.parse(open(os.path.join(AQUI, "cena", "tomadas.py"), encoding="utf-8").read())
    for no in arv.body:
        if isinstance(no, ast.Assign) and getattr(no.targets[0], "id", "") == "TOMADAS":
            return ast.literal_eval(no.value)
    raise RuntimeError("TOMADAS não encontrado")


TOMADAS = ler_tomadas()
TOTAL = TOMADAS[-1][2]

# segundos por quadro estimados (medidos nos quadros-chave); servem só para pesar a previsão
PESO = {"01": 15, "02": 20, "03": 25, "04": 20, "05a": 15, "05b": 35, "06": 48, "07a": 25, "07b": 28, "07c": 25,
        "07d": 28, "07e": 45, "08": 40, "09": 35, "10a": 30, "10b": 55, "10c": 31, "11a": 35, "11b": 7}


def peso(nome):
    p = nome.split("_")[0]
    return PESO.get(p, PESO.get(p[:2], 30))


pasta = os.path.join(AQUI, "build", "quadros")
feitos = {int(f[:4]) for f in os.listdir(pasta) if f.endswith(".png") and f[:4].isdigit()} if os.path.isdir(pasta) else set()
reg = []
lp = os.path.join(AQUI, "build", "progresso.log")
if os.path.exists(lp):
    for linha in open(lp):
        try:
            reg.append(json.loads(linha))
        except ValueError:
            pass
peso_total = peso_feito = 0.0
atual = None
cenas_prontas = []
for nome, a, b in TOMADAS:
    n = b - a + 1
    k = sum(1 for f in range(a, b + 1) if f in feitos)
    peso_total += n * peso(nome)
    peso_feito += k * peso(nome)
    if k == n:
        cenas_prontas.append(nome)
    elif atual is None:
        atual = (nome, k, n)
gasto = sum(r["seg"] for r in reg)
fator = gasto / peso_feito if peso_feito > 0 else 1.0
restante = (peso_total - peso_feito) * fator
pct = 100.0 * len(feitos) / TOTAL
print(f"{pct:.1f}% pronto | {len(feitos)} de {TOTAL} quadros | faltam {TOTAL - len(feitos)}")
print(f"cenas prontas: {len(cenas_prontas)} de {len(TOMADAS)}" + (f" | agora: {atual[0]} ({atual[1]}/{atual[2]})" if atual else ""))
if reg:
    h, m = divmod(int(restante // 60), 60)
    fim = time.strftime("%H:%M", time.localtime(time.time() + restante))
    print(f"previsão: faltam ~{h}h{m:02d} (término ~{fim} UTC) | média recente {sum(r['seg'] for r in reg[-20:]) / len(reg[-20:]):.1f}s/quadro")
