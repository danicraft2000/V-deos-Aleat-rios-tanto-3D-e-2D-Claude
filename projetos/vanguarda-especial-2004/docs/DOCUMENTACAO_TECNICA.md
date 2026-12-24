# Vanguarda Especial 2004, Widescreen Remastered: documentação técnica

A vinheta foi refeita em 3D no Blender a partir do vídeo original de 2004. Câmera, letras, luzes, vidro, raios e tempos foram medidos nos 361 quadros do original e estão em arquivos de texto (`dados/`). O branco de VANGUARDA e o ouro de ESPECIAL são a exceção: a pedido do cliente, seguem duas esferas de referência que ele enviou. Os scripts em Python leem esses arquivos e montam a cena. Nada foi copiado do vídeo para dentro da imagem final: cada pixel sai do 3D ou do compositor.

## 1. Ficha

| Item | Valor |
|---|---|
| Quadros, cadência e duração | 361 quadros, 30 fps, 12,033 s |
| Formato | 16:9 nativo: 3840×2160, 1920×1080 e 1280×720 |
| Programa | Blender 5.3.1 (módulo `bpy`), Python 3.13, FFmpeg |
| Render final | Cycles, 8 amostras, sem ruído (ver seção 10) |
| Áudio | trilha do vídeo original, copiada sem recodificar |
| Referência | vídeo de 960×720, 361 quadros, 30 fps |

## 2. Como ler as unidades

- **Quadro.** Os textos e os arquivos de `dados/` usam o número do quadro no vídeo, de 0 a 360. No Blender a linha do tempo começa em 1, então **quadro do Blender = quadro do vídeo + 1**.
- **Espaço do letreiro.** x para a direita, y para cima, z na direção de quem olha a marca de frente. Uma unidade vale 1000 unidades da fonte; a maiúscula mede 0,74. A frente das letras fica em z = 0 e as costas em z = −0,1825.
- **Espaço do Blender.** (x, y, z) do letreiro vira (x, −z, y) no Blender.
- **Cor.** Tudo está na escala de vídeo (0 a 1, como nos programas de 2004), não em luz linear. A cena usa a transformação de cor "Raw", que grava os valores sem converter.
- **Níveis da captura.** O preto do vídeo original mede (5, 10, 4) e o branco (190, 194, 189). As medidas foram feitas depois de levar esses dois pontos a 0 e 1. Por isso a versão nova tem preto e branco cheios e parece mais contrastada que a captura.

## 3. Enquadramento

O original é 4:3. A imagem útil dele ocupa a faixa central do quadro novo, de x = 166 a x = 1113 em 1280 (74% da largura), sem esticar. A captura estava comprimida 1,4% na horizontal, e isso foi corrigido. As duas faixas laterais, 13% de cada lado, são a parte reconstruída. As hipóteses estão em [HIPOTESES_LATERAIS.md](HIPOTESES_LATERAIS.md).

## 4. Câmera

`dados/camera.json` guarda a trajetória em seis canais: posição x, y, z, giro, inclinação e distância focal. São curvas suaves (B-spline cúbica) com um ponto a cada cinco quadros, ajustadas contra os 361 quadros. O erro mediano de posição na tela é de 0,83 pixel em 1280×720.

No Blender a curva vira pontos de animação comuns, com alças, que podem ser editados no Graph Editor. A câmera começa atrás do letreiro, passa ao lado do último A entre os quadros 118 e 142 e termina de frente.

## 5. Letras

| | VANGUARDA | ESPECIAL |
|---|---|---|
| Fonte | ITC Avant Garde Gothic Bold | ITC Avant Garde Gothic Demi |
| Letras | V A N / G U A / R D A | E S P E C I **A** L (o A é o último de VANGUARDA) |
| Tamanho | 1,0 | 0,5631 |
| Profundidade | 0,1825 | 0,135 |
| Quina da frente | corte reto a 45°, 0,0082 | corte reto a 45°, 0,0095 (o A: 0,02) |
| Quina de trás | arredondada, 0,0082 | corte reto a 45° |

- Os dois pesos foram comparados com o original antes da escolha: Bold para VANGUARDA, Demi para ESPECIAL.
- V e A usam os caracteres alternativos indicados pelo cliente (U+E04F e U+E000).
- **Correções nas letras A, V e N.** O letreiro de 2004 não é igual à fonte digital de hoje: a inclinação do A e do V, a altura da travessa do A, o furo do A e a diagonal do N são diferentes. As arestas foram corrigidas pela medida nos quadros. O desenho original da fonte continua guardado em `dados/contornos.json`, no campo `contornos_fonte`.
- Cada letra é um objeto separado, com três materiais (face, lateral, chanfro) e dois modificadores Bevel, um para a frente e outro para trás. A largura dos chanfros pode ser mudada a qualquer momento.
- As curvas Bézier de origem ficam na coleção "CURVAS_FONTE (origem editável)".

## 6. Materiais

Todos partem do nó Principled BSDF (PBR), com metal, rugosidade e cor definidos. O brilho, porém, não vem de lâmpadas do Blender: ele é a emissão calculada pelas luzes medidas no original. Só assim os reflexos caem no mesmo lugar que em 2004.

**Luzes.** O original segue o brilho clássico dos programas da época (Blinn): um ponto acende quando a normal da superfície aponta para o meio do caminho entre a luz e a câmera.

> brilho = base + Σ força · e^(foco·(N·H − 1)) · suave(N·L)

As luzes foram recuperadas do vídeo (`dados/luzes.json`): 33 atrás do letreiro, 40 na frente e 2 para a quina de trás vista pela frente. Cada uma é um objeto Empty da coleção LUZES. Arrastar o objeto muda o reflexo.

**Metal escuro (abertura).** É o que se vê por trás do letreiro, até o quadro 117: metal quase preto com reflexos prateados, igual ao original.

**Branco acetinado (frente de VANGUARDA, do quadro 108 em diante).** Pedido do cliente, medido na esfera branca de referência. Na abertura, o fio da quina da frente que aparece por trás continua no metal de 2004; no quadro 108 a frente não aparece, e por isso a troca não se vê. As luzes continuam sendo as de 2004 e correm pelas letras nos mesmos momentos, mas batem num material branco:

1. uma curva leva a luz medida para a faixa de tons da esfera, do cinza médio ao branco;
2. o mapa da esfera (`texturas/esfera_branco.exr`) põe o degradê claro-escuro e os dois pontos de brilho dela, na direção que cada ponto da letra reflete;
3. o branco satura aos poucos, sem estourar.

No original, o véu laranja do clarão tingia as letras de rosa. Sobre o branco ele passa com 32% da força no começo do clarão, 20% no fim dele e 12% na composição final. O D e o último A, que se apagam no clarão, voltam ao metal de 2004 entre os quadros 242 e 256; assim a silhueta do D no fim fica como no original.

**Ouro cromado (ESPECIAL e o último A).** Também pedido do cliente, medido na esfera de ouro de referência:

- `texturas/esfera_ouro.exr` guarda a luz que a esfera reflete em cada direção, sem o detalhe miúdo da foto e com as bordas das luzes nítidas;
- a paleta em `dados/acabamentos.json` guarda a cor da esfera em cada nível de luz, do marrom quase preto ao branco-amarelado. Toda a cor do ouro passa por ela;
- uma face plana refletiria só um pedaço pequeno do ambiente. Por isso cada letra reflete como se fosse levemente curva de cima a baixo, com os riscos de luz inclinados;
- os chanfros guardam as oito luzes medidas no ouro do original: topo claro e fio brilhante nas quinas. As laterais das letras pequenas são do mesmo ouro, com pouca luz. No último A, só a face e o chanfro viram ouro; as laterais continuam de vidro.

`scripts/testar_acabamentos.py` faz a prova: põe os dois materiais em esferas iguais às das fotos. A diferença média é de 0,5 em 255 no branco e 6,1 no ouro, quase toda no detalhe miúdo que foi alisado.

**Chanfros.** A normal gira da face até a lateral, seguindo uma curva de cinco pontos medida em close. Os da frente são planos; os de trás são arredondados.

**Quina de trás vista pela frente.** Depois que a câmera passa para a frente (quadros 127 a 134), essa quina muda de aparência: ganha luzes próprias e um pouco da cor da lateral (22% no último A, 48% nas outras).

**Laterais.** São vidro colorido. A cor muda com a altura, do vermelho em baixo ao azul em cima, e foi medida por fora e por dentro da letra. O vidro soma a sua luz e deixa passar o que está atrás conforme o ângulo: de frente quase tudo, de raspão quase nada. Por dentro aparece o metal das tampas, com luzes próprias.

## 7. Efeitos

**Fundo de raios coloridos (quadros 108 a 360).** As mesmas letras geram os raios, mas ocas, como caixas abertas na frente: aparecem as paredes por fora, as paredes por dentro e a tampa de trás, cada parte com a sua tabela de cor por altura. Essa imagem passa por um desfoque de zoom de 1,12 e, sobre ele, por quatro zooms maiores (1,4, 2,2, 3,2 e 5 vezes), mais dois brilhos difusos (3% e 8,75% da largura). Cada camada tem uma força que muda com o tempo. O ponto de onde os raios saem começa na borda direita, no meio da altura, e a partir do quadro 200 anda até o centro da tela.

Foram comparadas sete fontes para esses raios. Letras ocas deram o menor erro. Letras maciças, só as paredes de vidro e a letra de vidro inteira erram mais.

**Raios dourados (a partir do quadro 240).** Saem da silhueta da frente das letras, em duas camadas independentes: uma da palavra ESPECIAL e outra do último A. Cada uma tem o seu ponto de luz, preso ao letreiro, que anda devagar (o "source point" animado dos efeitos de 2004), e a sua escala de cor pela intensidade: vermelho, laranja, branco. O clarão dos quadros 246 a 270 é essa camada muito forte passando por cima do último A.

**Entrada de ESPECIAL (quadros 262 a 304).** As letras saem de perto do centro e abrem até o quadro 312. O ouro aparece como imagem sólida: não se vê uma letra através da outra.

**Colagem do vidro.** No original a letra de vidro foi colada sobre a imagem que gera os raios com o alfa aplicado duas vezes, um engano comum de montagem em 2004. Sem isso as laterais não batem. Aqui o efeito vale só dentro do contorno da letra, para o recorte continuar limpo em 4K.

## 8. Compositor

De baixo para cima: fundo, VANGUARDA, raios da palavra, raios do último A, ESPECIAL, último A em ouro. As camadas de render são `LETRAS`, `OURO`, `OURO_A`, `FONTE_RAIOS` e `FONTE_OURO`. Os raios são calculados em 960×540 e ampliados, então têm o mesmo desenho em 720p e em 4K.

## 9. Linha do tempo

| Tempo | Quadros | O que acontece |
|---|---|---|
| 0 a 3,6 s | 0–108 | câmera atrás do letreiro, metal escuro com reflexos |
| 3,6 a 4,1 s | 109–122 | as laterais acendem, das letras mais distantes para o último A |
| 3,9 a 4,7 s | 118–142 | a câmera passa ao lado do último A |
| 4,5 s em diante | 134+ | aparecem as faces claras |
| 4,8 a 8,1 s | 143–243 | afastamento, com o fundo em arco-íris |
| 8,0 a 8,3 s | 240–250 | entram os raios dourados |
| 8,2 a 9,0 s | 246–270 | clarão no último A |
| 8,7 a 10,1 s | 262–304 | entram ESPECIAL e o A dourado; as letras abrem até 312 |
| 10,1 a 12,0 s | 304–359 | composição final |
| 12,0 s | 360 | quadro preto, como no original |

## 10. Render

- **Sem ruído.** Os materiais não dependem de rebatimentos nem de sorteio de luz. Oito amostras servem só para suavizar as bordas, e o resultado é igual em qualquer máquina e em qualquer ordem de quadros.
- **Camadas desligadas.** `renderizar.py` só calcula as camadas que aparecem em cada trecho. A imagem é idêntica à do render com todas (conferido com `--todas`, diferença zero).
- **Ouro com mais amostras.** As camadas do ouro usam o triplo de amostras, porque as quinas têm muito contraste e ocupam pouco da tela.
- **Eevee.** `--motor eevee` usa o Eevee, mais rápido com placa de vídeo. A transparência é sorteada por amostra, a única forma que acerta a ordem dos vidros sobrepostos; por isso ele precisa de 64 amostras ou mais e deixa um pouco de grão no vidro. O render final foi feito no Cycles. A máquina usada não tem placa de vídeo, então o Eevee só foi testado em quadros pequenos, uma camada por vez e com poucas luzes: a diferença média para o Cycles foi de 0,06 em 255 no ouro (quadro 331) e de 0,7 nas letras com vidro (quadro 205).
- **Retomada.** Cada quadro é gravado com nome provisório e só recebe o nome final quando está inteiro. Rodar o mesmo comando de novo continua de onde parou.
- **Memória.** Em 4K, cada processo chega a 3 GB até o quadro 261 e a 5 GB do 262 em diante, por poucos segundos, na hora de juntar as camadas. Em 16 GB cabem 2 processos.

```bash
pip install bpy==5.3.1 numpy
python scripts/renderizar.py --largura 3840 --amostras 8 --processos 2     # quadros/3840/0000.png a 0360.png
python scripts/codificar.py quadros/3840 --audio VIDEO_ORIGINAL.mp4        # entregas/: 4K, Full HD e 720p
python scripts/montar_cena.py                                              # blend/vanguarda_especial_2004.blend
```

Com o Blender instalado, sem o módulo `bpy`: `blender -b -P scripts/renderizar.py -- --largura 1920`.

## 11. Comparação com o original

Os quadros finais em 4K, reduzidos a 1280×720, foram comparados com os de mesmo número do vídeo de 2004: um a cada três, na faixa 4:3, depois de levar o preto e o branco da captura a 0 e 1. O erro é a diferença média de cor, numa escala de 0 a 255. A segunda coluna olha só o que segue o original (metal da abertura, laterais, fundo e raios); a terceira inclui as letras brancas e o ouro, que mudaram a pedido do cliente.

| Trecho | Partes que seguem o original | Quadro todo |
|---|---|---|
| 0–107, abertura | 6,3 | 6,3 |
| 109–133, as laterais acendem | 5,7 | 6,8 |
| 134–171, passagem para a frente | 8,8 | 23,8 |
| 172–240, afastamento | 10,5 | 30,1 |
| 241–292, clarão | 9,4 | 22,6 |
| 293–359, composição final | 7,7 | 22,3 |

Parte desse erro vem da própria captura, que é borrada e tem ruído: borrar os quadros novos do mesmo jeito já o reduz em cerca de 13%.

**O que não é igual ao original:**

- o branco de VANGUARDA e o ouro de ESPECIAL, por pedido do cliente;
- o contraste: a captura tem preto e branco desbotados, e a versão nova usa a faixa inteira;
- perto do quadro 160, o fundo atrás do R e do D é mais vermelho no original;
- entre 120 e 128, a metade de cima do quadrado amarelo sai um pouco mais laranja;
- alguns fios de luz nas quinas têm intensidade um pouco diferente.

## 12. Arquivos

| Arquivo | Conteúdo |
|---|---|
| `dados/logo.json` | posição, tamanho, espessura e chanfro das 17 letras |
| `dados/contornos.json` | desenho das letras: corrigido e o da fonte |
| `dados/camera.json` | trajetória da câmera |
| `dados/luzes.json` | luzes do metal: atrás, na frente e na quina de trás |
| `dados/laterais.json` | cor e transparência do vidro |
| `dados/reflexos.json` | luzes das quinas do ouro e metal visto por dentro |
| `dados/acabamentos.json` | branco acetinado e ouro cromado, medidos nas esferas de referência |
| `texturas/esfera_branco.exr`, `esfera_ouro.exr` | mapas das duas esferas |
| `dados/raios.json` | raios coloridos e dourados |
| `dados/animacao.json` | entrada das cores e abertura de ESPECIAL |
| `scripts/montar_cena.py` | monta a cena e salva o `.blend` |
| `scripts/ve_geometria.py` | letras, chanfros e curvas de origem |
| `scripts/ve_camera.py`, `ve_curvas.py`, `ve_animacao.py` | câmera e animação |
| `scripts/ve_materiais.py`, `ve_nos.py` | materiais |
| `scripts/ve_compositor.py` | montagem das camadas e raios |
| `scripts/renderizar.py`, `codificar.py` | quadros e vídeos |
| `scripts/comparar.py` | vídeos lado a lado e sobrepostos com o original |
| `scripts/extrair_contornos.py` | refaz `contornos.json` a partir das fontes |
| `scripts/extrair_acabamentos.py` | refaz os mapas e a paleta a partir das fotos das esferas |
| `scripts/testar_acabamentos.py` | prova dos dois acabamentos em esferas |
