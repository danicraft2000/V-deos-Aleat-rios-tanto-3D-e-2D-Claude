# Progresso: Vanguarda Motor 2004 | Cinematic Remaster 4K

Atualizado em 24/12/2026.

| Etapa | Situação |
|---|---|
| Análise dos 313 quadros e cronologia | pronta |
| Comparação dos pesos da fonte com o vídeo | pronta: Bold, com V e A especiais |
| Câmera original reconstruída nos 313 quadros | pronta |
| Letras, pistões, bielas, virabrequim, pino e travas | prontos |
| Movimento mecânico e entrada de MOTOR | pronto |
| Materiais e estúdio refletido | EM ANDAMENTO: falta acertar quinas e laterais das letras de aço na marca final |
| Combustão em volume 3D (quatro explosões e fogo da marca) | EM ANDAMENTO: explosões prontas; o fogo da marca será simulado de novo |
| Render mestre em 4K, 313 quadros | pendente |
| Vídeos 4K, Full HD e 720p com áudio | pendente |
| Comparações com o original | pendente |
| Trilha e efeitos definitivos | com o profissional humano; o áudio atual é só referência |

## Como continuar

1. Leia `AGENTS.md` (regras, mapa e comandos) e `docs/DOCUMENTACAO_TECNICA.md` (decisões e hipóteses).
2. Os pontos que mais merecem revisão estão em `AGENTS.md`, na seção "Onde vale a pena revisar".
3. Mudou a cena? Renderize em uma pasta nova com `renderizar.py` e gere os vídeos com `vmt_entrega.py`. Se o render parar no meio, rode o mesmo comando: os quadros prontos são pulados.
4. Quando a trilha definitiva chegar, não precisa renderizar nem recomprimir a imagem. Este comando troca só o áudio (repita para o Full HD e o 720p):

```bash
ffmpeg -i entregas/vanguarda_motor_2004_4K.mp4 -i trilha.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -movflags +faststart saida_4K.mp4
```
