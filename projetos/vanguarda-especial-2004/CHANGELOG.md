# Histórico de mudanças

Horários de Brasília.

## 24/12/2026, 12:10: render final e vídeos

- Render final em 4K terminado: 361 quadros em PNG de 16 bits, conferidos um a um.
- Vídeos em 4K, Full HD e 720p com a trilha original, mais um 4K em HEVC de 10 bits, com degradês mais lisos. Todos passaram na conferência de tamanho, duração, número de quadros e áudio.
- `blend/vanguarda_especial_2004.blend` entrou no repositório. Os quadros 60, 126, 250 e 331 saem dele idênticos aos dos scripts.
- Documentação: seção com a comparação medida com o original e com a lista do que não é igual a ele.
- Render em 4K com 2 processos por vez em 16 GB de memória: com 4, o sistema derrubava processos.

## 24/12/2026, 00:15: materiais pelas referências do cliente

- VANGUARDA em **branco acetinado** e ESPECIAL, com o último A, em **ouro cromado**, medidos nas duas esferas de referência que o cliente enviou. Antes eram o metal claro e o ouro fosco do vídeo original.
- As luzes medidas em 2004 continuam: o brilho corre pelas letras nos mesmos momentos. A abertura (quadros 0 a 107) não mudou nada.
- O véu laranja do clarão quase não tinge mais o branco (20 a 32% da força no clarão, 12% no fim).
- Novos arquivos: `dados/acabamentos.json`, `texturas/esfera_branco.exr`, `texturas/esfera_ouro.exr`, `scripts/extrair_acabamentos.py` e `scripts/testar_acabamentos.py`. Saiu `texturas/reflexo_ouro.exr`, que não é mais usado.
- `renderizar.py`: o ouro usa o triplo de amostras. O padrão de amostragem passou a ser o Sobol fixo: no automático, o contorno das letras brancas saía serrilhado no primeiro quadro com ouro de cada processo.

## 23/12/2026, 16:10: borda da imagem, vídeos e Eevee

- Corrigida uma linha escura fina em volta da imagem, do quadro 108 em diante: as ampliações do compositor agora repetem o último pixel da borda.
- `codificar.py`: conversão de cor com difusão do erro, para evitar faixas nos degradês escuros, e um arquivo extra em HEVC de 10 bits no tamanho maior.
- `renderizar.py --motor eevee`, para placas de vídeo. Vidros em modo DITHERED: com poucas luzes, a diferença média para o Cycles foi de 1,1 em 255.
- O `.blend` usa no compositor o mesmo dispositivo do render final: os quadros 60, 126 e 300 saem idênticos aos do script.

## 23/12/2026, noite: quina de trás, fundo e documentação

- Fundo de raios coloridos refeito: as letras que geram os raios agora são ocas, como caixas abertas na frente, com três tabelas de cor (paredes por fora, paredes por dentro e tampa de trás). O erro do fundo caiu cerca de 13%.
- Raios dourados reajustados sobre o fundo novo.
- Quina de trás das letras, vista pela frente do letreiro, com luzes próprias e um pouco da cor da lateral, como no original.
- Documentação técnica, hipóteses das laterais, AGENTS.md, CLAUDE.md e este histórico.

## 23/12/2026, 13:12: quinas das letras

- Quina da frente com corte reto e quina de trás arredondada, medidas em close.
- Chanfros dos três A corrigidos: saíam com 55 e 40 graus em vez de 45.
- Luzes da frente e das costas ajustadas de novo sobre a forma certa.
- Sumiram as linhas soltas dos chanfros da frente quando a câmera está atrás do letreiro.

## 23/12/2026, 10:58: entrada de ESPECIAL

- ESPECIAL e o último A dourado entram como imagem sólida, do quadro 262 ao 304.
- C, I e L com o pequeno desvio próprio que têm no original durante a abertura.
- O render só calcula as camadas que aparecem em cada trecho, com imagem idêntica.

## 23/12/2026, 09:52: câmera e ouro

- Câmera refinada contra os 361 quadros: erro mediano de 1,25 para 0,83 pixel.
- Ouro de ESPECIAL refeito: chanfro, profundidade e laterais marrom-escuras medidos no original.
- Raios dourados com ponto de luz que anda.

## 23/12/2026, 07:56 e 07:58: vidro das laterais

- Vidro colorido com cor e transparência medidas por ângulo, por fora e por dentro.
- Metal visto por dentro com luzes próprias.
- Câmera corrigida entre os quadros 100 e 155 (chegava a 7% de erro de tamanho em volta do 126).
- Colagem do vidro como em 2004, com recorte limpo.
- Script que junta os quadros em vídeo com o áudio original e confere cada arquivo.

## 23/12/2026, 00:48 a 06:57: metal e raios

- Mapas de reflexo trocados por luzes editáveis, recuperadas do original.
- Contornos de A, V e N corrigidos pela medida nos quadros.
- Raios coloridos e dourados em cascata.
- Script de render que retoma de onde parou.

## 22/12/2026, 22:46 a 23:28: primeira versão

- Letras 3D a partir das fontes do cliente, câmera recuperada do original, metal, laterais coloridas, título ESPECIAL e compositor.
