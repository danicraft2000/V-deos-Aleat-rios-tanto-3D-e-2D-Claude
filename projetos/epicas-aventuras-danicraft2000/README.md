# Épicas Aventuras de DANICRAFT2000

Os personagens e os cenários da série, redesenhados em alta qualidade com um programa em **C++ e Python** feito para este projeto. São desenhos parados: **ainda não tem animação**.

![Heróis normais](imagens/fichas/herois-normais.png)

A análise de cada personagem está em **[ANALISE.md](ANALISE.md)**.

## Onde está cada coisa

| Pasta | O que tem |
|---|---|
| [`imagens/personagens`](imagens/personagens) | 20 desenhos em PNG com **fundo transparente**, prontos para colocar no vídeo |
| [`imagens/cenarios`](imagens/cenarios) | Laboratório e Cidade, limpos (sem título) |
| [`imagens/fichas`](imagens/fichas) | Os cartazes com título e nomes, no lugar dos originais |
| [`imagens/cenas-de-teste`](imagens/cenas-de-teste) | Personagens dentro dos cenários, para ver se combinam |
| [`imagens/antes-e-depois`](imagens/antes-e-depois) | Original e novo, lado a lado |
| [`referencias`](referencias) | Os desenhos originais |

## Como gerar de novo

Precisa de Python 3, um compilador C++ (g++ ou clang++) e duas bibliotecas:

```
pip install numpy pillow
python3 gerar.py               # tudo em Full HD, mostrando a porcentagem
python3 gerar.py --4k          # tudo em 4K
python3 gerar.py samu_gamer    # só o que tiver esse nome
python3 analisar.py            # mede os desenhos originais
```

O programa em C++ é compilado sozinho na primeira vez. Testei no Linux. No Windows deve funcionar com o g++ do [MSYS2](https://www.msys2.org), mas isso eu ainda não testei.

## Como mudar um desenho

Cada personagem é uma função em `estudio/`. As cores ficam no começo dela, em vermelho, verde e azul (de 0 a 255). Para mudar, troque os números e rode `python3 gerar.py nome_do_personagem`.

| Arquivo | O que desenha |
|---|---|
| `estudio/herois.py` | Samu, Dani, Rafa, LC e Léo |
| `estudio/mutantes.py` | As versões mutantes |
| `estudio/adultos.py` | Pai, mãe e o senhor do uniforme verde |
| `estudio/viloes.py` | Prefeito, Xerife, Saulo, Saule, Amongo, Dona Iguilda e a versão Robô |
| `estudio/cenarios.py` | Laboratório e Cidade |
| `estudio/fichas.py` | Cartazes e cenas de teste |
| `estudio/comum.py` | Mãos, sapatos e olhos usados por todos |
| `estudio/curvas.py`, `estudio/motor.py` | Transformam os pontos em curvas e mandam pintar |
| `motor/desenho.cpp` | O motor em C++ que pinta cada pixel |

Os títulos usam a fonte Lilita One, que é livre ([licença](estudio/fontes/LilitaOne-LICENCA-OFL.txt)).
