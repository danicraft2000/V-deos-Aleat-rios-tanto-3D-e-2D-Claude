# Progresso: Vanguarda Mix 2004 | Widescreen Remastered

Atualizado em 22/12/2026.

| Etapa | Situação |
|---|---|
| Análise dos 221 quadros, câmera e tipografia | pronta |
| Rastreamento 3D das 12 letras (posição e giro em todos os quadros) | pronto |
| Geometria das 12 letras (ITC Avant Garde Bold, V e A especiais) | pronta |
| Animação com keyframes individuais | pronta |
| Quem passa na frente de quem (profundidade medida no vídeo) | pronto |
| Reflexos recuperados do vídeo e refinados | prontos |
| Cromado claro nas letras VANGUARDA | pronto |
| Metal em 0,5 nas letras MIX | pronto |
| Render mestre em 4K, 182 quadros | em render |
| Vídeos 4K, Full HD e 720p com áudio | falta |
| Comparações com o original | falta |

## Como continuar

1. Leia `AGENTS.md` (regras, mapa e comandos) e `docs/DOCUMENTACAO_TECNICA.md` (decisões e hipóteses).
2. Se o render parar no meio, rode o mesmo comando de novo. `vm_render.py` pula os quadros prontos.
3. Com os 182 quadros prontos, `scripts/vm_entrega.py` gera e confere os três vídeos.
