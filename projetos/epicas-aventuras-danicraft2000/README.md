# Épicas Aventuras de DANICRAFT2000

Os personagens e os cenários da série, desenhados em alta qualidade com um programa em **C++ e Python** feito para este projeto.

| Etapa | Situação |
|---|---|
| Personagens e cenários redesenhados | Pronto |
| Model sheets com expressões dos 20 personagens | Pronto |
| Efeito de escurecer (2 cenários e 7 vilões) | Pronto |
| Plano da abertura e o Relógio de Poder | Aprovado |
| Abertura e encerramento animados (2:19, Full HD) | Pronto |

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
python3 abertura_animada.py --musica trilha.mp4  # a abertura animada, em Full HD
python3 abertura_animada.py --rascunho           # a mesma coisa, pequena e rápida, para conferir
```

A gravação mostra a porcentagem e quanto tempo falta. Se parar no meio, é só rodar de novo: ela continua de onde estava. Quando mudar um desenho, use `--recomecar`.

Se a trilha for uma gravação de tela com silêncio no começo, use `--pular` com os segundos até a música tocar (por exemplo, `--pular 7.4`).

Os vídeos com música não ficam guardados aqui, porque as músicas da trilha têm dono.

O programa em C++ é compilado sozinho na primeira vez. Testei no Linux. No Windows deve funcionar com o g++ do [MSYS2](https://www.msys2.org), mas isso eu ainda não testei.

## Como mudar a abertura

- **Trocar o tempo de uma cena:** em `estudio/animacao.py`, cada linha da lista diz em qual batida a tomada começa. Uma batida dura 0,71 segundo.
- **Mudar os créditos:** no fim de `estudio/cenas_fim.py`, na função `creditos`.
- **Ver só um pedaço:** `python3 abertura_animada.py --rascunho --de 85 --ate 100` grava do segundo 85 ao 100.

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
| `estudio/animacao.py` | A lista das 61 tomadas do filme, com a batida em que cada uma começa, e a gravação |
| `estudio/cenas_inicio.py` | Cenas 1 a 6: família em 1995, tempestade azul, relógio e transformação |
| `estudio/cenas_meio.py` | Cenas 7 a 11: logo, equipe, minis, robôs do mal, os 5 relógios e o efeito de escurecer |
| `estudio/cenas_fim.py` | Cenas 12 a 15: batalha, golpe final, pôr do sol e créditos |
| `estudio/filme.py` | A câmera, as luzes, os raios, as explosões e a fumaça do filme |
| `estudio/atores.py`, `estudio/esqueleto.py` | Os bonecos com juntas, as poses e os jeitos de andar e correr |
| `estudio/comum.py` | Mãos, sapatos e olhos usados por todos |
| `estudio/curvas.py`, `estudio/motor.py` | Transformam os pontos em curvas e mandam pintar |
| `motor/desenho.cpp` | O motor em C++ que pinta cada pixel |

Os títulos usam a fonte Lilita One, que é livre ([licença](estudio/fontes/LilitaOne-LICENCA-OFL.txt)).
