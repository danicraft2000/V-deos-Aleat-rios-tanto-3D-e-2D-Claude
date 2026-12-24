# Vanguarda Motor 2004 | Cinematic Remaster 4K: documentação técnica

Reconstrução em 3D, em 16:9 nativo, da vinheta Vanguarda Motor de 2004.

| Item | Valor |
|---|---|
| Duração | 313 quadros a 30 fps (10,433 s), igual ao original |
| Mestre | 3840×2160, pixel quadrado, sem barras, corte ou esticamento |
| Programa | Blender 5.3.1 (módulo `bpy`), Cycles no processador, compositor do Blender |
| Áudio | trilha original copiada sem recompressão, só como referência de sincronia |

## 1. Material recebido

| Arquivo | Uso |
|---|---|
| `motor.mp4` (960×720, 30 fps, 313 quadros, áudio AAC estéreo) | referência de tudo |
| ITC Avant Garde Gothic Std Bold | desenho das 14 letras |
| Texto com os códigos especiais | V = U+E04F, A = U+E000 |
| Foto de uma parede de chamas (626×330) | textura fina das labaredas |

**Não chegaram:** o painel de quadros citado no briefing e a fonte no peso **Demi**. No lugar do painel usei os 313 quadros do próprio vídeo. O peso foi comparado com o original (seção 3) e o Bold é o certo, então a Demi não fez falta.

## 2. Cronologia medida

O vídeo original corre a 30 quadros por segundo. A tabela traz o intervalo do briefing e o que foi medido quadro a quadro.

| Briefing | Medido (quadros) | O que acontece |
|---|---|---|
| n/d | 1 e 2 | preto |
| 0 a 0,53 s | 3 a 33 (0,07 a 1,07 s) | ponta e contrapeso do virabrequim em close, vistos pelo eixo e girando |
| 0,53 a 1,63 s | 34 a 59 (1,10 a 1,93 s) | a câmera sobe pela biela: munhão, parafusos, saia do pistão |
| 1,63 a 2,73 s | 60 a 82 (1,97 a 2,70 s) | pistão inteiro, com pino cromado, travas e três canaletas; no 82 a coroa revela a letra G |
| 2,73 a 3,30 s | 93 a 108 (3,07 a 3,57 s) | primeira explosão, no topo do curso do G |
| 3,30 a 4,37 s | 109 a 132 | a câmera gira para a frente das coroas e as outras letras aparecem |
| 4,37 a 5,47 s | 133 a 162 | nova explosão no G (133 a 148); pistões viram letras limpas (135 a 148); VANGUARDA se forma |
| 5,47 a 6,57 s | 163 a 197 | explosão no R (163 a 178); o R de aço fica azul (175 a 184); a câmera se afasta |
| 6,57 a 7,10 s | 197 a 212 | M, O, T e O deslizam da direita, inclinados 29%, com rastro de fogo |
| 7,10 a 9,87 s | 213 a 302 (7,07 a 10,03 s) | marca pronta; as letras azuis ainda balançam até o 232; até o 229 o fogo corre na horizontal, depois sobe sobre VAN; a câmera para no 245 |
| 9,87 a 10,43 s | 303 a 313 | preto (o corte é seco, sem esmaecer) |

## 3. Tipografia

As letras foram projetadas pela câmera reconstruída e sobrepostas ao quadro final do vídeo.

- Todas coincidem com o **Bold**, tanto no contorno externo como nos vazios. Só duas foram ajustadas ao desenho de 2004, em `extrair_contornos.py`:
  - **A**: a haste direita é 22 unidades mais estreita que a da fonte (cerca de 3% da altura);
  - **V**: a diagonal também é 22 unidades mais estreita, e o vão entre as hastes termina mais alto (316 unidades em vez de 257).
- V e A usam os desenhos alternativos indicados pelo cliente. Os desenhos comuns da fonte não batem com o vídeo.
- A organização é VAN / GUAR / DA, com MOTOR no centro, no tamanho e na posição medidos (MOTO tem 55,3% da altura das letras de aço).

**14 letras independentes:** nove de aço (V A N G U A R D A) e cinco azuis (M O T O R). O R é compartilhado no original: o R de aço de GUAR é o mesmo que fica azul e completa MOTOR. No arquivo são dois objetos na mesma posição, com a troca de cor feita pelo material. A coleção `90_CONSTRUCAO` guarda também as 14 curvas editáveis.

O repositório guarda apenas as coordenadas dos dez desenhos usados (`dados/contornos.json`). A fonte é comercial e não foi enviada.

## 4. As letras são os pistões

É a ideia central da vinheta. A coroa de cada pistão tem o contorno de uma letra e o eixo dos pistões é a direção para onde a marca olha no fim. A câmera começa de lado, vendo um motor, e termina de frente, lendo VANGUARDA.

- **G, U, A e R** formam a fileira do meio, ligada ao virabrequim por quatro bielas. G e A sobem juntos; U e R, no tempo oposto (180°).
- **V, A, N, D e A** sobem e descem com o mesmo curso, em outras fases. As bielas delas não aparecem no vídeo.
- O virabrequim dá uma volta a cada 20,1 quadros. O curso diminui a partir do 120 e as letras param no plano da marca no 212.
- **As explosões seguem o motor.** Cada uma começa exatamente quando um pistão chega ao topo: G no 93, R no 123, G no 133 e R no 163. A do 123 acontece acima do quadro 4:3, onde só uma franja laranja aparece (quadros 128 a 138). O briefing cita uma explosão; no vídeo são quatro.
- A passagem de pistão (com canaletas) para letra limpa acontece em cada peça quando ela está escondida por outra peça ou pelo fogo, como em 2004. Os quadros estão em `vmt_base.TROCA`.

### Peças modeladas e onde aparecem

| Peça | Onde é vista no original | O que foi deduzido |
|---|---|---|
| Virabrequim: ponta, colar, contrapesos, munhões | 3 a 58 e, ao fundo, 126 a 135 | a parte de trás, depois do R, nunca aparece |
| Bielas com capa, rebaixo e parafusos (4) | a do G inteira de 34 a 58; as outras, em parte | as de U, A e R repetem a do G |
| Pistão G: três canaletas, chanfro, furo do pino | 44 a 148 | o fundo da saia |
| Pino oco cromado e dois anéis de trava com olhais | 44 a 95 | o anel do lado de trás |
| Demais pistões com canaletas | 48 a 148 | sem furo de pino à vista, por isso só o G tem |

**Nada foi acrescentado.** Bloco, cabeçote, válvulas, velas e correias não existem no vídeo e ficaram de fora. O comprimento da biela varia até 5% ao longo do giro para acompanhar as posições medidas do pistão; no original o movimento também não é o de um motor exato.

## 5. Câmera

A câmera de 2004 foi reconstruída nos 313 quadros comparando contornos das letras e das peças com o modelo 3D. O campo vertical é de 34,06°. O erro médio fica em torno de 0,5 pixel (medido em 960×720) na marca final. Nos closes do início há menos pontos de apoio e o erro é maior.

A imagem original tem pixel 1,4% mais estreito que o quadrado e centro óptico deslocado. Isso foi medido e descontado: na recriação os pixels são quadrados e o centro é o centro.

## 6. Widescreen: o que é medido e o que é hipótese

A altura do quadro é a do original. A largura extra (um terço a mais, metade de cada lado) mostra o que a mesma câmera veria na mesma cena 3D. Hipóteses para essas faixas:

1. **Letras e pistões laterais** seguem o movimento medido quando aparecem no 4:3. Fora dele, a curva é contínua com o que foi visto antes e depois.
2. **M, O, T e O** ficam visíveis uns 4 quadros antes (perto do 193), porque a borda direita está mais longe. A posição e a inclinação são as medidas a partir do 197; antes disso, o deslize segue na mesma velocidade.
3. **Fogo à direita do R** (quadros 190 a 235): no original ele encosta na borda e continua para fora. Aqui segue com a força medida na borda, afina e se recolhe junto com o do vídeo. Antes do 202, a massa de fogo que acompanha MOTO ainda está fora do 4:3 e é dedução.
4. **Explosão do 163 no R:** no 4:3 aparece só metade da bola. A outra metade é a continuação simétrica.
5. **Traseira do virabrequim:** termina em um flange simples.
6. **Ambiente refletido:** nas direções que nenhum metal do original refletiu, o estúdio é interpolado.

## 7. Materiais

Tudo é procedural, sem imagem de textura no metal: aço prateado (letras), grafite usinado (pistões), aço forjado e retificado (virabrequim), aço da biela, cromo (pino), aço de mola (travas) e azul metálico com verniz (MOTOR). As faces têm riscos finos de ferramenta e as laterais, linhas de torno.

O **estúdio** que ilumina e se reflete no metal (`texturas/estudio_motor.exr`) foi recuperado dos reflexos do próprio vídeo: cada ponto de metal com posição conhecida diz quanto brilho vem de uma direção. Sobre esse mapa, `gerar_estudio.py` coloca caixas de luz com borda definida para o reflexo ficar nítido em 4K.

Três escolhas fogem do comportamento físico puro, porque o original também fugia:

- **Um rebote.** O programa de 2004 refletia só um mapa de ambiente; uma peça quase não aparecia refletida na outra. Aqui o primeiro reflexo é real e, a partir do segundo, o raio lê direto o estúdio (`segundo_rebote`). As faces de frente só refletem o estúdio.
- **Degradê do R e do segundo O.** No original essas letras são mais claras embaixo por uma luz só delas (`brilho_de_face`).
- **Luz própria em cada letra de aço.** Em 2004 cada letra tinha o seu reflexo: na mesma direção, a quina do A brilha 201 e a do D, 56; a parede de baixo do N é quase branca e a do D, escura. `ferramentas/medir_luz_letras.py` mede esse brilho no vídeo pela direção do reflexo e grava duas texturas pequenas, com uma placa por letra: `luz_quinas_letras.exr` (chanfros, a partir do quadro 150) e `luz_laterais.exr` (paredes, na marca final). O material lê as placas em `laterais_de_aco`; cerca de um sétimo do metal continua com reflexo comum e recebe a luz do fogo. O chanfro tem 0,0155 unidade em todas as letras.
- **Laterais de MOTO e do R azul.** São cromadas e refletem só o estúdio, sem as letras vizinhas, como no vídeo (`laterais_do_azul`).

## 8. Fogo

O fogo é volume 3D renderizado no Cycles, não vídeo aplicado.

1. **Simulação.** `simular_fogo.py` é um simulador de fluido próprio, com expansão, empuxo, turbulência e resfriamento. Grava volumes OpenVDB por quadro. São três explosões simuladas (a do 123 usa a mesma do 163, girada) e o fogo da marca, de 178 a 303.
2. **Guia medido.** `ferramentas/medir_fogo.py` explica cada ponto do vídeo como fogo mais o metal visto através dele (o metal vem de um render sem fogo desta mesma cena). O resultado é um mapa grosseiro, com um ponto a cada 4 centésimos de unidade. Chama e fumaça nascem nesses lugares e a distribuição larga do brilho é acertada por ele. O desenho fino e o volume são da simulação.
3. **Foto do cliente.** Os filamentos da foto de chamas, sem cor e sem o claro-escuro geral, viram uma textura animada que o próprio fluido arrasta (`preparar_filamentos.py`). A foto e a textura feita dela não estão no repositório; sem elas, o simulador usa filamentos próprios.
4. **Ritmo.** As labaredas de 2004 sobem devagar: cerca de 0,2 unidade por segundo, ou uns 4 segundos para subir a altura de uma letra. A simulação corre em câmera lenta depois da entrada de MOTO para ter o mesmo ritmo.
5. **Cor e transparência.** No fogo da marca, as duas foram medidas no vídeo. O fogo é uma mistura de laranja e amarelo-oliva, com brilho máximo de 66%. Ele foi composto direto nos valores de vídeo, com a mesma opacidade nas três cores. É por isso que VAN fica laranja e clara atrás das chamas, em vez de escura. A composição repete essa conta. Nas explosões vale a conta física: cada cor é absorvida na medida em que é emitida.
6. **Luz no metal.** O fogo aparece refletido e também tinge as peças próximas, com intensidade por quadro medida no original (`LUZ` em `vmt_fogo.py`).
7. **Composição.** O metal e o fogo saem em duas camadas. A ordem é a do original, medida quadro a quadro (`_ordem_2004` em `vmt_fogo.py`): as letras de aço ficam atrás do fogo e o R azul, na frente. De M, O, T e O só a face e as quinas ficam na frente; o fogo cobre as laterais, menos onde a letra passa por cima do R. Do quadro 224 ao 236 o fogo passa a cobrir também o que se vê por dentro do furo do segundo O. Por cima há um brilho de lente discreto.

## 9. Desfoque de movimento e foco

Obturador de um quarto de quadro e foco que acompanha a peça principal, aberto nos closes e quase fechado na marca pronta. O original não tem nenhum dos dois; foram pedidos no briefing e mantidos discretos.
