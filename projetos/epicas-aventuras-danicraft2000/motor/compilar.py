"""Compila o motor C++ (desenho.cpp) para a pasta build/.

Testado no Linux. Também está preparado para macOS e Windows (com o g++ do MSYS2/MinGW
ou clang++), mas nesses dois ainda falta testar.
O estudio/motor.py chama isto sozinho quando o motor ainda não foi compilado.
"""
import platform
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
FONTE = AQUI / "desenho.cpp"
SAIDA = AQUI.parent / "build" / {
    "Windows": "desenho.dll",
    "Darwin": "libdesenho.dylib",
}.get(platform.system(), "libdesenho.so")


def compilar(forcar=False):
    if not forcar and SAIDA.exists() and SAIDA.stat().st_mtime >= FONTE.stat().st_mtime:
        return SAIDA
    compilador = next((c for c in ("g++", "clang++") if shutil.which(c)), None)
    if compilador is None:
        sys.exit("Não achei um compilador C++. Instale o g++ (no Windows: MSYS2/MinGW) e tente de novo.")
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    cmd = [compilador, "-std=c++17", "-O3", "-ffast-math", "-fno-finite-math-only", "-shared", "-Wall", "-Wextra"]
    cmd += ["-static"] if platform.system() == "Windows" else ["-fPIC", "-pthread", "-fvisibility=hidden"]
    cmd += [str(FONTE), "-o", str(SAIDA)]
    subprocess.run(cmd, check=True)
    return SAIDA


if __name__ == "__main__":
    print("Motor compilado em", compilar(forcar=True))
