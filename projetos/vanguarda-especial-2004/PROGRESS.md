# Progresso: Vanguarda Especial 2004, Widescreen Remastered

Atualizado em 22/12/2026 (horário de Brasília).

| Etapa | Situação |
|---|---|
| Análise do vídeo original (361 quadros, 30 fps, 960×720) | pronta |
| Peso das fontes comparado com o original: VANGUARDA em Bold, ESPECIAL em Demi | pronta |
| Câmera 3D recuperada do original, quadro a quadro (erro médio de 1,5 pixel) | pronta |
| Letras 3D editáveis, com espessura e chanfro medidos | pronta |
| Luz do estúdio, metal e laterais coloridas (medidos no original) | prontos |
| Fundo em raios coloridos, clarão do último A e título ESPECIAL | em andamento |
| Comparação com o original | a fazer |
| Render dos 361 quadros em 720p, Full HD e 4K | a fazer |
| Documentação completa | a fazer |

## Como retomar

1. `dados/` guarda tudo o que foi medido no original: `camera.json` (movimento da câmera), `logo.json` (posição, espessura e chanfro das letras) e `contornos.json` (desenho das letras).
2. `scripts/ve_geometria.py`, `scripts/ve_camera.py` e `scripts/ve_materiais.py` montam as letras, a câmera e os materiais no Blender a partir desses dados e das imagens de `texturas/`.
3. As fontes ITC Avant Garde e o vídeo original não ficam no repositório, que é público. `scripts/extrair_contornos.py` refaz `contornos.json` a partir das fontes do cliente.
