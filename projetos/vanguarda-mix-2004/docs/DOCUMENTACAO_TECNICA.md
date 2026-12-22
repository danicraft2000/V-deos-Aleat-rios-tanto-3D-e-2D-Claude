# Documentação técnica: Vanguarda Mix 2004 | Widescreen Remastered

Recriação em 3D da vinheta Vanguarda Mix (Rede Vanguarda, 2004), feita em Blender Cycles e montada direto em 16:9. A referência é o arquivo `mix.mp4` (960 × 720, 30 quadros por segundo, 221 quadros, 7,37 s).

## 1. Decisões que mandam no resto

| Decisão | Motivo |
|---|---|
| A cena foi rastreada do vídeo, não animada a olho | Posição e giro das 12 letras e da câmera foram medidos nos 221 quadros |
| Mesma altura de campo do original, laterais novas | O 16:9 mostra tudo que o 4:3 mostrava, sem esticar nem cortar |
| Reflexos recuperados do próprio vídeo, um mapa por quadro | É o que dá às letras as cores e os brilhos certos em cada momento |
| Duas camadas de metal: histórica e cromada | O cliente pediu VANGUARDA em cromado mais claro; a versão de 2004 continua a um controle de distância |
| Sem desfoque de movimento | O original não tem |

## 2. Controles no Blender

Selecione o objeto `LOGO` e abra Propriedades > Objeto > Propriedades personalizadas.

| Controle | Valor de entrega | O que faz |
|---|---|---|
| `cromado` | 1,0 | 0 = prata de 2004, 1 = cromado claro com sala e janelas refletidas |
| `metal_mix` | 0,5 | 0 = cor de 2004, 0,5 = pedido do cliente, 1 = metal colorido puro |

O objeto `FLASH` tem a propriedade `intensidade`, que comanda a luz e o halo dos 19 disparos.

Outros ajustes ficam no topo dos scripts: `CONTRASTE`, `CLARO`, `OMBRO`, `BASE`, `JANELAS` e `CURVA` em `vm_luz.py`; `CHANFRO` em `vm_cena.py`.

## 3. Tipografia

- Foi enviado um único arquivo de fonte, `ITCAvantGardeStd-Bold`. O briefing fala em comparar dois pesos, mas o segundo não veio. A comparação possível foi medir o Bold contra o vídeo.
- Medida: distância entre a borda da letra 3D e a borda no vídeo, em 3.124 pontos da pose final. Desvio médio de −0,26 milésimo do corpo da fonte, ou seja, haste 0,2% diferente do Bold. O peso é Bold.
- V = `V.alt02` (U+E04F). A = `A.alt01` (U+E000). As outras letras usam o desenho normal.
- A fonte é comercial e não está no repositório. `dados/contornos.json` guarda só o desenho das letras usadas.

## 4. Geometria

- 12 malhas separadas: V, A1, N, G, U, A2, R, D, A3 (prata) e M, I, X (coloridas). A1 é o A de VAN, A2 o de GUAR, A3 o de DA.
- Profundidade de 0,1115 do corpo da fonte, medida no vídeo.
- Chanfro por modificador Bevel, editável a qualquer momento.
- Três materiais por letra: frente e verso, lateral, chanfro.
- As curvas de origem ficam na coleção `CURVAS_FONTE`.

## 5. Animação

Hierarquia: `LOGO` > letras de prata e `CAMERA`; `CAMERA` > `CTRL_M`, `CTRL_I`, `CTRL_X` > letras do MIX.

| Quadros | O que acontece |
|---|---|
| 1 a 57 | A câmera começa atrás do logotipo, com as letras espalhadas, e voa por entre elas |
| 57 a 141 | Já na frente, a câmera recua enquanto as letras de prata giram até encaixar |
| 141 | Letras de prata e câmera param |
| 182 | M, I e X param de girar (cerca de 10° por quadro) |
| 182 a 219 | Logotipo parado |
| 220 e 221 | Preto |

São 885 keyframes em curvas Bézier, ajustados sobre a medida quadro a quadro de `dados/cena_densa.json`. A diferença entre as curvas e a medida fica abaixo de 0,8° de giro em quase todos os quadros (pior caso: X, 1,2° no quadro 21).

### Profundidade: o que decide quem passa na frente

Uma letra duas vezes maior e duas vezes mais longe aparece igual na tela. O contorno não resolve essa dúvida, mas a hora em que uma letra cobre a outra resolve. As medidas saíram do próprio vídeo, comparando a profundidade das duas letras no mesmo pixel:

| Letras | Quadros | O que o vídeo mostra | Conclusão |
|---|---|---|---|
| I e M | 120, 121, 122 | I escondido, cortado ao meio, livre | I 1,222 vez mais fundo em relação ao M |
| D e I | 52, 53 | I aparece só na ponta do D | I = 1,00 |
| D e X | 85 a 91 | X entra no D, com linha de corte visível | X = 1,02 |
| D e A de "DA" | 62 a 71 | D cobre o A | A 1,12 vez mais fundo só nesse trecho |

Com isso, o M do MIX tem 0,818 do tamanho das outras letras e fica mais perto da câmera. Quem aplica esses valores é `ferramentas/ajustar_profundidade.py`.

## 6. Reflexos

O vídeo mostra que as letras de 2004 usavam reflexo de verdade entre si, somado a um ambiente. O método tem três passos, todos em `ferramentas/recuperar_reflexos.py`:

1. **Amostrar.** Para cada ponto visível, em cada quadro, calcular a direção que ele reflete (9,9 milhões de pontos).
2. **Mapas.** Anotar a cor do vídeo naquela direção. Sai um panorama por quadro para a prata e dois para o MIX (frente e lateral).
3. **Refinar.** Renderizar, comparar com o vídeo e somar ao mapa só a diferença.

O refino foi feito duas vezes. A segunda volta usou a profundidade corrigida da seção 5. Erro mediano entre render e vídeo nos pontos medidos, em níveis de 0 a 255 (o "depois" é a previsão do próprio refino):

| Superfície | 1ª volta, antes | 1ª volta, depois | 2ª volta, antes | 2ª volta, depois |
|---|---|---|---|---|
| Prata | 7,5 | 1,2 | 3,0 | 0,7 |
| MIX, frente | 5,3 | 1,4 | 7,0 | 0,9 |
| MIX, lateral | 8,5 | 2,5 | 6,0 | 1,3 |

A captura tem o verde 5 níveis acima em todos os tons. Esse desvio foi subtraído, e os cinzas quase sem cor viraram cinza puro.

O reflexo de uma letra na outra é feito com ray tracing pelo grupo de nós `REFLEXO_ENTRE_LETRAS`, que soma o reflexo ao ambiente em vez de substituí-lo.

### Azul que não existe na cena

Entre os quadros 22 e 124 o MIX só tem vermelho, laranja, amarelo e verde, então não há nada azul para refletir. Mesmo assim o refino deixava manchas azuis no mapa da prata. Elas compensavam um reflexo amarelo visto por uma letra, e outra letra que olhava para a mesma direção mostrava só a mancha. O caso mais visível era o quadro 68, na lateral esquerda.

A função `sem_azul`, no passo `exr`, troca esse azul por cinza de mesma luz. O custo é pequeno: nos três quadros mais afetados (68, 80 e 104), de 4 a 5% dos pontos da prata mudam mais de 15 níveis em relação ao vídeo.

### Cromado (pedido do cliente)

`texturas/estudio_cromado.exr` é uma sala com janelas gerada por `scripts/gerar_estudio.py`. Até 1,3 ela multiplica o reflexo histórico; acima disso, nas janelas, soma luz. Acima de 0,70 (`CURVA`) o branco sobe devagar, para as janelas não virarem um chapado. Dá para trocar por qualquer HDRI no nó `Estudio` do World.

### Metal do MIX (pedido do cliente)

Mistura a cor medida no vídeo com um metal da mesma cor, que reflete a sala e as outras letras. A troca de cores é a do original. O metal escurece a cor onde reflete algo escuro, então a cor de base sobe junto com `metal_mix` (30% a mais em 0,5) e o brilho médio continua o de 2004.

## 7. Flash

19 disparos em 74 quadros, com posição e intensidade medidas (`dados/flash.json`). É uma luz pontual real mais um halo em um plano atrás das letras.

## 8. Widescreen

- Distância focal equivalente: 1175,2 px para 720 linhas, o que dá cerca de 34° de campo vertical.
- Um ponto (x, y) do render em 1280 × 720 corresponde, no original, a `x_ref = (x − 640) × 0,98620 + 491,956` e `y_ref = y + 0,364`.
- As laterais são a continuação natural da cena: letras que o 4:3 cortava aparecem inteiras.

## 9. Render e entrega

- Cycles, 8 amostras por pixel, tela sRGB padrão, OpenImageDenoise.
- Mestre em 3840 × 2160, em PNG. O Full HD e o 720p saem dele por redução.
- 182 quadros são únicos. Os quadros 183 a 219 repetem o 182, como no original, e 220 e 221 são pretos.
- Tempo: cerca de 2 horas em um processador de 4 núcleos, sem placa de vídeo. O trecho com letras grandes na tela (quadros 49 a 72) leva cerca de 45% a mais por quadro.
- Os PNG somam 1,1 GB e não ficam no repositório. Para gerar de novo, use os comandos do `AGENTS.md`.
- Testado no Blender 4.5.18 LTS e no 5.3.1, com a mesma imagem.

| Vídeo em `entregas/` | Tamanho | Peso |
|---|---|---|
| `vanguarda_mix_2004_4K.mp4` | 3840 × 2160 | 31,7 MB |
| `vanguarda_mix_2004_FullHD.mp4` | 1920 × 1080 | 10,8 MB |
| `vanguarda_mix_2004_previa_720p.mp4` | 1280 × 720 | 6,0 MB |

Todos têm 221 quadros a 30 por segundo, 7,367 s, em H.264 (CRF 16, BT.709). O áudio é copiado sem recompressão e, decodificado, é idêntico ao do `mix.mp4`.

## 10. Fidelidade medida

Medida no visual de 2004 (`cromado = 0`, `metal_mix = 0`), nos quadros 1 a 219, contra o `mix.mp4`. Os números de cada quadro estão em `comparacoes/metricas.csv`.

| Medida | Média | O que mede |
|---|---|---|
| `dif_letras_mediana` | 2,8 de 255 | Cor e reflexo no miolo das letras |
| `dif_corrigida` | 5,9 de 255 | Imagem toda, já descontado o preto lavado da captura (`dif_media` é a mesma conta sem o desconto: 10,0) |
| `ssim` | 0,861 | Semelhança de estrutura; 1 seria igual |
| `correlacao` | 0,974 | Distribuição de claros e escuros; 1 seria igual |
| `borda_mediana_px` | 2,0 pixels em 960 × 720 | Distância entre contornos, contando também os dos reflexos (`borda_ate_4px`: 76% ficam a até 4 pixels) |

A maior parte da diferença que sobra está nas linhas de contorno: o original é uma captura borrada e comprimida, e a recriação tem chanfros nítidos. O trecho mais difícil vai do quadro 49 ao 72, com as letras mais perto da câmera. O pior quadro é o 57 (`ssim` 0,78), onde o flash ilumina uma área maior do N do que no original.

## 11. Áudio

`audio/trilha_original_sincronia.m4a` é a trilha original sem recompressão, só para sincronia. A trilha definitiva será feita por um profissional humano, sem geração musical por IA.

## 12. Hipóteses e limites conhecidos

- **Quadros 1 a 22:** 4 a 10% dos pontos da prata mostram reflexos coloridos que nenhuma letra explica. Deve haver um objeto fora do quadro na cena original. Esses reflexos foram mantidos dentro dos mapas.
- **Laterais do 16:9:** o vídeo não mostra o que as letras refletem ali. O valor vem das direções vizinhas e é uma estimativa.
- **Letra I, quadros 7 a 18:** é a pose menos precisa, com até 8 pixels de diferença. No quadro 18, a ponta de cima aparece um pouco onde o original a esconde atrás do U.
- **Referência:** é uma captura em baixa resolução ampliada, então a nitidez dos reflexos tem esse teto.
- **Cromado e metal do MIX** afastam a cor do original de propósito. Para medir fidelidade, renderize com os dois controles em 0.
