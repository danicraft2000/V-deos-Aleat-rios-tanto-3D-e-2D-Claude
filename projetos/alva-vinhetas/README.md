# ALVA · a primeira luz

Pacote de **20 vinhetas originais** em 3D cinematográfico para uma emissora fictícia, com trilha própria. Tudo é
código: cenário, letras, luz, câmera, acabamento de filme e música. De fora vêm só as fontes, os mapas de luz ambiente
que já acompanham o Blender e um banco de sons livre para os instrumentos.

A ideia veio dos pacotes de vinheta de TV dos anos 2000: muitas peças curtas, uma para cada programa, todas da
mesma família. O nome, a marca, as cores, as cenas e a música foram criados do zero e **não reproduzem o pacote de
nenhuma emissora**.

![Um quadro de cada uma das 20 vinhetas](docs/vinhetas.jpg)

## O conceito

Uma **centelha** de luz âmbar viaja por vinte mundos em miniatura e pousa no vale do **V** da palavra ALVA, com um
pequeno quique. Cada mundo é feito de um material de verdade: cobre, porcelana, farinha, areia, folhas, papel, néon.

A assinatura sonora tem quatro notas: **Lá, Ré, Dó sustenido, Lá**. Ela começa e termina em Lá (a letra A das cifras),
como a palavra ALVA. A terceira nota soa no instante em que a centelha toca o V e a quarta, no quique. Na Abertura a
última nota sobe, como o sol nascendo; no Encerramento ela desce.

| Nº | Vinheta | Duração | Cena | Trilha |
|---:|---------|--------:|------|--------|
| 1 | Abertura | 7,5 s | letras de cobre nas dunas, o sol nascendo | orquestra que cresce até um acorde maior |
| 2 | Manhã | 5 s | letras de porcelana e café fumegando na janela | violão, contrabaixo e vibrafone |
| 3 | Notícia | 5 s | tipos de chumbo que se mexem em onda | cordas em pulso rápido e metais |
| 4 | Arena | 4,5 s | pista de atletismo à noite, refletores ligando | batida de arquibancada e guitarras |
| 5 | Tempo | 4,8 s | nome escrito com o dedo no vidro molhado | chuva, piano elétrico e harpa |
| 6 | Mesa | 4,8 s | nome desenhado com farinha peneirada | clarinete, sanfona e pizzicato |
| 7 | Sessão | 4,8 s | letreiro de cinema acendendo lâmpada por lâmpada | cordas e cadência de cinema |
| 8 | Palco | 4,8 s | grãos que dançam em uma chapa vibrando | tons puros, batida eletrônica |
| 9 | Terra | 5 s | trigal no fim da tarde, letras de madeira | viola caipira, sanfona e triângulo |
| 10 | Maré | 5 s | a centelha salta do fundo do mar | bossa que começa abafada debaixo d'água |
| 11 | Engenho | 5 s | mecanismo de relógio em aço e cobre | marimba e caixinha de música no tique-taque |
| 12 | Vida | 4,8 s | folhas e flores brotando nas letras | kalimba, flauta e passarinhos |
| 13 | Quintal | 4,8 s | vagão de madeira e letras de brinquedo | as letras caem tocando a assinatura |
| 14 | Ateliê | 4,8 s | livro que se abre em camadas de papel | jazz de câmara |
| 15 | Memória | 4,8 s | TV de tubo esquentando | orquestra de rádio antigo que abre em estéreo |
| 16 | Conversa | 4,8 s | estúdio de rádio com letreiro NO AR | piano elétrico, contrabaixo e vassourinha |
| 17 | Madrugada | 5 s | cidade em miniatura, letras feitas de janelas | batida lenta e trompete com surdina |
| 18 | Hora Certa | 5 s | relógio de sol, a sombra percorre as horas | uma nota de harpa por hora e um sino |
| 19 | Boas Festas | 5,6 s | guirlanda, pisca-pisca e letras penduradas | guizos, celesta e coro |
| 20 | Encerramento | 7 s | a centelha mergulha no lago e apaga | piano e cordas |

Formato final: 1920×1080, 24 quadros por segundo, imagem 2,35:1 com faixas pretas, som estéreo.

## As fontes

A marca usa a **ITC Avant Garde Std Bold** e os nomes dos programas, a **Demi**. São fontes comerciais, por isso os
arquivos **não estão no repositório**. Copie os seus para `fontes/`:

```
fontes/ITCAvantGardeStd-Bold.ttf
fontes/ITCAvantGardeStd-Demi.ttf
```

O V e o A inclinados são caracteres especiais dentro da própria fonte: **U+E04F** para o V e **U+E000** para o A. O
programa troca as letras sozinho, inclusive nos A com acento (Ã, Á).

## Como renderizar

Precisa de Python 3.13, FFmpeg e FluidSynth, com um banco de sons General MIDI (usei o FluidR3 GM, de licença MIT).

```bash
pip install -r requirements.txt
python render.py --cena 1-20          # quadros em saida/quadros/ (continua de onde parou)
python trilha.py --cena 1-20 --pacote # sons em saida/trilha/
python montar.py --cena 1-20 --pacote # vídeos em saida/videos/
```

Se o banco de sons estiver em outra pasta, indique com a variável `ALVA_SF2`.

Para ver um quadro pronto sem renderizar a vinheta inteira:

```bash
python render.py --cena 7 --previa 104
```

### Em 4K, com placa NVIDIA

```bash
python render.py --cena 1-20 --gpu --todos --res 3840x1632 --spp 96
```

`--gpu` usa a placa de vídeo (OptiX ou CUDA) e `--todos` renderiza todos os quadros. Para o vídeo final também sair em
4K, mude `TELA` para `(3840, 2160)` e `IMAGEM` para `(3840, 1632)` no começo do `montar.py`.

### O que esta versão tem de atalho

Os vídeos entregues foram renderizados só com processador, em 1440×612 e com poucas amostras de luz por ponto, e depois
ampliados para 1080p. Nos trechos calmos, um quadro sim e um não é criado a partir dos vizinhos. É o que o comando 4K
acima elimina.

Em qualquer versão, as luzes pequenas e muito desfocadas do fundo (a torcida da Arena, as janelas distantes da Madrugada,
o pisca-pisca das Boas Festas e as estrelas do Encerramento) não passam pelo render: o acabamento calcula para cada uma o
disco que a lente da cena formaria.

## Como mudar

- **Nome da emissora e assinatura:** `marca.json`. As cenas foram desenhadas para quatro letras com um V, porque é nele que a centelha pousa.
- **Nome de um programa:** a linha `PROGRAMA` no começo de cada arquivo em `cenas/`.
- **Cor, brilho e grão:** `c.pos.update(...)` no fim de cada cena. Dá para refazer só a montagem, sem renderizar de novo, mudando o bloco `pos` em `saida/quadros/vNN/dados.json`.
- **Música:** uma função por vinheta em `trilha.py`.

## Os arquivos

| Arquivo | O que faz |
|---------|-----------|
| `cenas/vNN_*.py` | uma vinheta por arquivo: cenário, luz, animação e câmera |
| `nucleo/base.py` | cena, câmera, luz, tempo e configuração do Cycles |
| `nucleo/letras.py` | lê a fonte, troca o V e o A especiais e monta as letras em 3D |
| `nucleo/materiais.py` | metais, madeira, vidro, papel, pedra, porcelana |
| `nucleo/pecas.py` | formas, a centelha, o respingo de água, o título e o voo até o V |
| `nucleo/texturas.py` | texturas e relevos gerados por conta |
| `nucleo/pos.py` | acabamento de filme: cor, brilho de lente, halo, raios, neblina, luzes desfocadas e grão |
| `nucleo/som.py` | instrumentos, efeitos sonoros, reverberação e masterização |
| `render.py`, `trilha.py`, `montar.py` | as três etapas: imagem, som e vídeo |
