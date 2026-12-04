"""Progresso do render final: quadros prontos por plano, porcentagem e previsão de término.
Uso: python3 progresso.py"""
import glob
import os
import re
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(AQUI, "..", "..", "build")
# ordem da fila, total de quadros e tempo por quadro estimado (s) até haver medição no log
FILA = [(1, 156, 16), (3, 168, 21), (4, 216, 22), (2, 192, 23), (9, 120, 22),
        (5, 156, 26), (6, 192, 26), (7, 180, 26), (8, 252, 30)]


def medido(p):
    log = os.path.join(BUILD, "logs", f"p{p}.log")
    if not os.path.exists(log):
        return None
    ts = [float(x) for x in re.findall(r"quadro \d+/\d+ em ([\d.]+) s", open(log, encoding="utf-8").read())]
    return sum(ts[-20:]) / len(ts[-20:]) if ts else None


def main():
    feitos_tot = total = 0
    resta_s = 0.0
    # planos ainda sem medição herdam a proporção medido/estimado do último plano medido
    fator = 1.0
    for p, _, est in FILA:
        m = medido(p)
        if m:
            fator = m / est
    print(f"{'plano':>5} {'prontos':>9} {'%':>5}")
    for p, n, est in FILA:
        k = len(glob.glob(os.path.join(BUILD, "quadros", f"p{p}", "*.png")))
        feitos_tot += k
        total += n
        resta_s += (n - k) * (medido(p) or est * fator)
        print(f"{p:>5} {k:>4}/{n:<4} {100 * k / n:>4.0f}%")
    print(f"total {feitos_tot}/{total} quadros = {100 * feitos_tot / total:.1f}%")
    fim = time.strftime("%H:%M UTC", time.gmtime(time.time() + resta_s))
    print(f"faltam ~{resta_s / 3600:.1f} h (término previsto ~{fim})")


if __name__ == "__main__":
    main()
