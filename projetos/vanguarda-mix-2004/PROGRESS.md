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
| Render mestre em 4K, 182 quadros | pronto e conferido |
| Vídeos 4K, Full HD e 720p com áudio | prontos, em `entregas/` |
| Comparações com o original | vídeos prontos; medição quadro a quadro em andamento |
| Trilha e efeitos definitivos | com o profissional humano; o áudio atual é só referência |

## Como continuar

1. Leia `AGENTS.md` (regras, mapa e comandos) e `docs/DOCUMENTACAO_TECNICA.md` (decisões e hipóteses).
2. Os pontos que mais merecem revisão estão em `AGENTS.md`, na seção "Onde vale a pena revisar".
3. Mudou a cena? Remonte com `vm_cena.py`, renderize em uma pasta nova com `vm_render.py` e gere os vídeos com `vm_entrega.py`. Se o render parar no meio, rode o mesmo comando: os quadros prontos são pulados.
4. Quando a trilha definitiva chegar, não precisa renderizar nem recomprimir a imagem. Este comando troca só o áudio (repita para o Full HD e o 720p):

```bash
ffmpeg -i entregas/vanguarda_mix_2004_4K.mp4 -i trilha.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -movflags +faststart saida_4K.mp4
```
