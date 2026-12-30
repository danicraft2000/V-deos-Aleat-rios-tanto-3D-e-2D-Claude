# Épicas Aventuras de DANICRAFT2000

Os personagens e os cenários da série, desenhados em alta qualidade com um programa em **C++ e Python** feito para este projeto.

| Etapa | Situação |
|---|---|
| Personagens e cenários redesenhados | Pronto |
| Model sheets com expressões dos 20 personagens | Pronto |
| Efeito de escurecer (2 cenários e 7 vilões) | Pronto |
| Plano da abertura e o Relógio de Poder | **Esperando aprovação** |
| Abertura e encerramento animados | Só depois do plano aprovado |

![Heróis normais](imagens/fichas/herois-normais.png)

A análise de cada personagem está em **[ANALISE.md](ANALISE.md)**.

## Onde está cada coisa

| Pasta | O que tem |
|---|---|
| [`imagens/personagens`](imagens/personagens) | 20 desenhos em PNG com **fundo transparente**, prontos para colocar no vídeo |
| [`imagens/cenarios`](imagens/cenarios) | Laboratório e Cidade, limpos (sem título) |
| [`imagens/fichas`](imagens/fichas) | Os cartazes com título e nomes, no lugar dos originais |
| [`imagens/model-sheets`](imagens/model-sheets) | Cada personagem de frente, de lado e de costas, com 9 expressões e as cores. Tem também a folha com o tamanho de todo mundo |
| [`imagens/plano-da-abertura`](imagens/plano-da-abertura) | O storyboard em 15 quadros, o Relógio de Poder e os desenhos novos |
| [`imagens/logo`](imagens/logo) | O logo da série com fundo transparente |
| [`videos/efeito-escurecer`](videos/efeito-escurecer) | O efeito de escurecer em vídeos de 1,13 segundo |
| [`imagens/cenas-de-teste`](imagens/cenas-de-teste) | Personagens dentro dos cenários, para ver se combinam |
| [`imagens/antes-e-depois`](imagens/antes-e-depois) | Original e novo, lado a lado |
| [`referencias`](referencias) | Os desenhos originais |

![Relógio de Poder](imagens/plano-da-abertura/relogio-de-poder.png)

## Como gerar de novo

Precisa de Python 3, um compilador C++ (g++ ou clang++) e duas bibliotecas:

```
pip install numpy pillow
python3 gerar.py               # tudo em Full HD, mostrando a porcentagem
python3 gerar.py --4k          # tudo em 4K
python3 gerar.py samu_gamer    # só o que tiver esse nome
python3 analisar.py            # mede os desenhos originais
```

Os vídeos precisam também do [ffmpeg](https://ffmpeg.org):

```
python3 efeito_escurecer.py                      # os 9 vídeos do efeito, e um com todos em sequência
python3 previa_abertura.py --musica trilha.mp4   # o plano em movimento, no ritmo da trilha
```

A prévia com música não fica guardada aqui, porque as músicas da trilha têm dono.

O programa em C++ é compilado sozinho na primeira vez. Testei no Linux. No Windows deve funcionar com o g++ do [MSYS2](https://www.msys2.org), mas isso eu ainda não testei.

## Como mudar um desenho

Cada personagem é uma função em `estudio/`. As cores ficam no começo dela, em vermelho, verde e azul (de 0 a 255). Para mudar, troque os números e rode `python3 gerar.py nome_do_personagem`.

| Arquivo | O que desenha |
|---|---|
| `estudio/herois.py` | Samu, Dani, Rafa, LC e Léo |
| `estudio/mutantes.py` | As versões mutantes, seguindo a folha do autor |
| `estudio/adultos.py` | Pai, mãe e o Chalão |
| `estudio/viloes.py` | Prefeito, Xerife, Saulo, Saule, Amongo, Dona Iguilda e a versão Robô |
| `estudio/cenarios.py` | Laboratório e Cidade |
| `estudio/relogio.py` | O Relógio de Poder, o bicho em pixels e o braço de perto |
| `estudio/capangas.py` | Os minis e o robô do mal |
| `estudio/casa.py` | A sala da família em 1995 |
| `estudio/logo.py` | O logo da série |
| `estudio/caras.py` | As expressões, que servem para todos os personagens |
| `estudio/efeitos.py`, `estudio/escurecer.py` | Raios, tempestade, fita antiga e o efeito de escurecer |
| `estudio/modelos.py`, `estudio/fichas.py` | Model sheets, cartazes e cenas de teste |
| `estudio/abertura.py`, `estudio/plano.py`, `estudio/previa.py` | Os 15 quadros da abertura, as folhas do plano e a prévia em vídeo |
| `estudio/comum.py` | Mãos, sapatos e olhos usados por todos |
| `estudio/curvas.py`, `estudio/motor.py` | Transformam os pontos em curvas e mandam pintar |
| `motor/desenho.cpp` | O motor em C++ que pinta cada pixel |

Os títulos usam a fonte Lilita One, que é livre ([licença](estudio/fontes/LilitaOne-LICENCA-OFL.txt)).
