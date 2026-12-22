# Histórico de mudanças

## 22/12/2026

### Entrega
- Vídeos finais em 4K, Full HD e 720p, com a trilha original como referência de sincronia.
- Fidelidade medida quadro a quadro no visual de 2004 (`comparacoes/metricas.csv`).

### Pedidos do cliente depois do briefing
- VANGUARDA passou de prata cinza para cromado claro, com sala e janelas refletidas.
- MIX ganhou metal em 0,5, mantendo a troca de cores do original.

### Cena
- 12 letras modeladas a partir da ITC Avant Garde Bold, com V e A especiais.
- Letras e câmera rastreadas nos 221 quadros e reduzidas a 885 keyframes editáveis.
- 19 disparos de flash com luz real e halo.
- Mapas de reflexo recuperados do vídeo, um por quadro, e refinados pela diferença entre render e original.

### Correções
- `vm_entrega.py` funciona também onde links simbólicos são bloqueados, como no Windows sem modo desenvolvedor.
- Manchas azuis no reflexo da prata entre os quadros 22 e 124 (a pior no 68) viraram cinza. O MIX não tem azul nesse trecho.
- Montagem do zero no Blender 5.x: nome novo da faixa de áudio e compositor fixado no processador.
- O I atravessava o M nos quadros 100 a 137. A profundidade de M, X e do A de "DA" foi medida pelas sobreposições do vídeo e corrigida.
- Brancos do cromado ganharam uma curva suave: as janelas refletidas mantêm detalhe em vez de virar um chapado.
- A cor de base do MIX sobe junto com o metal. Antes, o amarelo escurecia onde o metal refletia algo escuro.
- Letra I refeita entre os quadros 1 e 44: estava girada errado.
- Bolinhas brancas do flash no cromado removidas.
- Desvio de verde da captura agora é subtraído. A correção antiga deixava o metal rosado.
- Reflexos entre letras passaram a somar ao ambiente, como no original.
- Micro-riscos apareciam demais nas faces escuras. Agora só variam a rugosidade.
