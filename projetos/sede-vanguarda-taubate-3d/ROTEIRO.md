# Antiga sede da Rede Vanguarda em Taubaté: roteiro do render 3D

**Status:** roteiro v1 (escrito antes de produzir o vídeo)
**Formato:** vídeo horizontal 16:9, 1920×1080, 24 quadros por segundo, cerca de **64 s**
**Estilo:** render 3D **ultrarrealista**, com cara de filmagem profissional de drone e gimbal (movimentos lentos e suaves, lentes de 24 a 50 mm, desfoque de movimento e profundidade de campo leves)
**Ferramentas:** Blender 5.3 com o motor **Cycles** (path tracing), cena toda modelada por código, sem Adobe

> **A ideia:** um passeio silencioso pela antiga sede da Vanguarda em Taubaté, **só mostrando o lugar**, sem pessoas e sem carros. O vídeo começa no céu de meio-dia, desce pela torre, passa pela placa e pelo muro com as faixas arco-íris, entra pelo portão, desce a escada, atravessa a recepção, entra na redação e termina no estúdio do Link Vanguarda de 2012.

---

## 1. O que foi analisado nas referências

| Referência | O que ela mostra | Como entra no 3D |
|------------|------------------|------------------|
| Street View (fachada) | Muro branco com rufo escuro, portão cinza-grafite, **aleta inclinada com o degradê arco-íris** ao lado do portão, bloco preto com **VANGUARDA** em letras de aço, plataforma com guarda-corpo, parábola, refletor, escada-gaiola, condensadoras de ar, concertina e cerca elétrica, postes com muita fiação, árvores à esquerda e palmeiras à direita | Fachada principal (cenas 2 a 4 e 9) |
| Foto da torre | Torre autoportante de treliça **laranja e branca**, antenas tipo tambor, plataformas laranja, escada central | Torre (cenas 1 e 2) |
| Imagem antiga da TV (peruas no pátio) | Aleta com o **arco-íris completo**: azul no alto, depois verde, amarelo, laranja, vermelho e magenta embaixo | Cor das 3 faixas |
| Vídeo `lv_0` (2003, inauguração) | Torre contra o céu, placa VANGUARDA, aleta arco-íris na entrada, recepção branca, parede cinza com as letras VANGUARDA, divisória de vidro com **faixa vermelha**, estúdio com câmeras e teleprompter | Recepção, redação e clima geral |
| Vídeo `lv_0` (atual, a pé pela rua) | Os portões com as **aletas inclinadas** (hoje pintadas de branco), o número **55** na curva do muro, o piso de pavers em xadrez, poste em frente ao portão | Muro, portões, calçada |
| Vídeo `Referência2` (Link Vanguarda, Taubaté) | **Placa de inauguração** em moldura de madeira ("Inaugurada em 21 de agosto de 2003"), parede de vidro com esquadria preta dando para a escada, balcão com tampo de vidro, letras VANGUARDA na parede | Recepção (cena 6) |
| Foto com "REDAÇÃO" marcado | A **redação fica de frente para a recepção**, atrás de uma porta de vidro com faixa vermelha e adesivo "PUXE" | Redação (cena 7) |
| Foto da escada à noite | Escada descendo até a porta de vidro, corrimãos, faixas antiderrapantes, paredes com textura grafiato | Entrada (cena 5) |
| Logo do Link Vanguarda + 3 fotos do estúdio | Fundo de arcos azuis, "LINK" branco espaçado, faixa branca com **VANGUARDA** azul em itálico. Estúdio branco com bancada curva, **V arco-íris na frente da bancada**, telas com o logo, letreiro de LED vermelho "CENTRAL VANGUARDA", câmeras com teleprompter, grid de luz | Estúdio de 2012 (cena 8) |
| Foto da sala de controle | Mesa de corte e monitores | Não entra nesta versão (o pedido foi recepção, redação e estúdio) |

## 2. Decisões

| Item | Decisão |
|------|---------|
| Céu | **Meio-dia:** sol quase a pino (cerca de 78° de altura), céu azul limpo com poucas nuvens claras, sombras curtas e bem marcadas |
| As 3 faixas arco-íris | As **três aletas inclinadas dos portões do muro**, cada uma pintada com o **degradê arco-íris** igual ao das referências (azul no alto → ciano → verde → amarelo → laranja → vermelho → magenta embaixo). São as faixas que hoje estão brancas e que aparecem apontadas no vídeo |
| Placa "VANGUARDA" | Letras em aço escovado, em relevo e afastadas do fundo, na fonte **ITC Avant Garde Gothic Std Bold** (o arquivo enviado), com os **caracteres especiais**: **V = U+E04F** (haste esquerda reta) e **A = U+E000** (haste direita reta). Texto usado: `V A N G U A R D A` com os três "A" e o "V" trocados pelos especiais |
| Letras da recepção | Mesma fonte e mesmos caracteres especiais, em aço escovado sobre a parede cinza |
| Logo do Link Vanguarda | Redesenhado em alta resolução (arcos azuis, "LINK" branco, faixa branca e "VANGUARDA" azul em itálico, também com o V e o A especiais) e colocado **nas telas do estúdio de 2012** |
| Redação | **De frente para a recepção:** a câmera se vira do balcão para a divisória de vidro com a faixa vermelha e o "PUXE" e entra na redação |
| Pessoas e carros | **Nenhum.** Só o lugar, por fora e por dentro |
| Som | Sem narração. Som ambiente discreto (vento e pássaros na rua, zumbido do ar-condicionado dentro, ambiente do estúdio), tudo gerado por código |
| Transições | Cortes secos nos movimentos fortes e fusões curtas (0,5 s) entre ambientes |

## 3. Roteiro plano a plano

| Tempo | Cena | O que aparece | Câmera |
|-------|------|---------------|--------|
| 0:00 | **1. Céu de meio-dia e a torre** | Céu azul com o sol quase a pino e poucas nuvens. A câmera inclina para baixo e encontra o topo da torre laranja e branca, com as antenas tambor e as parábolas | Contra-plongée, inclinação lenta de cima para baixo, lente 24 mm |
| 0:06 | **2. A sede vista do alto** | Plano aéreo de drone: a torre, o bloco preto com a placa, o muro branco com a curva do número 55, o pátio de pavers, os postes com fiação, as árvores e palmeiras e a rua em declive | Drone desce em arco ao redor da torre e termina de frente para a fachada |
| 0:14 | **3. A placa VANGUARDA** | O bloco preto com as letras de aço escovado (ITC Avant Garde, V e A especiais) brilhando ao sol, a plataforma com guarda-corpo, a parábola branca, o refletor e a escada-gaiola | Travelling lateral lento, um pouco de baixo para cima, lente 50 mm |
| 0:21 | **4. O muro e as 3 faixas arco-íris** | O muro branco com rufo escuro, concertina e cerca elétrica no alto. Os **três portões cinza-grafite**, cada um com a **aleta inclinada arco-íris**. Pavers, jardineiras e palmeiras | Câmera na calçada, travelling paralelo ao muro passando pelas três faixas |
| 0:29 | **5. Entrada e escada** | O portão de pedestres aberto, o patamar, a escada descendo entre paredes de grafiato com corrimãos e faixas antiderrapantes, e no fim a porta de vidro de esquadria preta | Gimbal atravessa o portão e desce a escada até a porta |
| 0:35 | **6. Recepção** | Piso de porcelanato branco que reflete tudo, balcão curvo com tampo de vidro e monitor, letras **VANGUARDA** de aço na parede cinza, **placa de inauguração** ("Inaugurada em 21 de agosto de 2003") com o V arco-íris, luminárias no forro | Câmera entra pela porta e faz uma curva suave pelo saguão até o balcão |
| 0:42 | **7. A Redação, de frente para a recepção** | A divisória de vidro com a **faixa vermelha** e o adesivo **PUXE**. Atrás dela, a redação: mesas brancas, monitores, cadeiras, TVs na parede, relógio e quadro de pauta | Câmera gira do balcão para a divisória e atravessa a porta de vidro |
| 0:49 | **8. Estúdio do Link Vanguarda (2012)** | Cenário branco curvo, **bancada branca com o V arco-íris**, **telas com o logo do Link Vanguarda**, letreiro de LED vermelho **"CENTRAL VANGUARDA"** passando, câmeras com teleprompter e o grid de iluminação | Entra por trás das câmeras, faz um arco lento e termina no plano frontal da bancada |
| 0:59 | **9. Encerramento** | De volta para fora: a fachada inteira com a torre ao meio-dia | Plano geral com aproximação lenta e escurecimento para o preto |

## 4. Especificações técnicas

| Item | Valor |
|------|-------|
| Programa | Blender 5.3 (módulo Python `bpy`), motor Cycles, denoiser OpenImageDenoise |
| Céu | Sky Texture física (Multiple Scattering) com sol a ~78° + nuvens procedurais |
| Cor | AgX (visual de cinema), com granulação e vinheta bem leves na montagem |
| Saída | MP4 H.264, 1920×1080, 24 fps |
| Fonte | `ITCAvantGardeStd-Bold.ttf`, com os glifos especiais U+E04F (V) e U+E000 (A) |

## 5. Para confirmar depois da v1

- Se as "3 faixas" que você quer forem **outras** (por exemplo, três faixas horizontais no muro), é só me dizer: a cor e a posição delas são parâmetros na cena e mudam rápido.
- Se quiser a **sala de controle** (a foto da mesa de corte), dá para acrescentar uma cena de uns 5 s antes do estúdio.
