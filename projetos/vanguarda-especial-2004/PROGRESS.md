# Progresso: Vanguarda Especial 2004, Widescreen Remastered

Atualizado em 24/12/2026, 10h25 (horário de Brasília).

| Etapa | Situação |
|---|---|
| Análise do vídeo original (361 quadros, 30 fps, 960×720) | pronta |
| Peso das fontes: VANGUARDA em Bold, ESPECIAL em Demi | pronta |
| Câmera 3D recuperada do original (erro mediano de 0,83 pixel) | pronta |
| Letras 3D editáveis, com espessura e quinas medidas | pronta |
| Metal escuro da abertura e vidro das laterais | pronta |
| Branco acetinado de VANGUARDA e ouro cromado de ESPECIAL, pelas referências do cliente | pronta |
| Fundo de raios coloridos, raios dourados, clarão e compositor | pronta |
| Comparação com o original nos 361 quadros | pronta |
| Render final em 4K, com os materiais novos | 285 de 361 quadros (78%) |
| Vídeos em 4K, Full HD e 720p com o áudio original | a fazer, depois do render |
| Arquivo do Blender | pronto: `blend/vanguarda_especial_2004.blend` (refeito por `scripts/montar_cena.py`) |
| Documentação | pronta, falta fechar com os números do render final |

## Como retomar

1. Leia [AGENTS.md](AGENTS.md) e [docs/DOCUMENTACAO_TECNICA.md](docs/DOCUMENTACAO_TECNICA.md).
2. `python scripts/renderizar.py --largura 3840 --amostras 8 --processos 4 --quadros 0:262` e depois `--processos 2 --fios 2 --quadros 262:361` (o ouro usa mais memória) continuam o render: os quadros prontos em `quadros/3840` são pulados. A pasta `quadros/` não vai para o repositório; numa máquina nova o render recomeça do zero (cerca de 5 horas em 4 núcleos).
3. `python scripts/codificar.py quadros/3840 --audio VIDEO_ORIGINAL.mp4` gera e confere os vídeos em `entregas/`.
4. As fontes e o vídeo original ficam só com o cliente, porque o repositório é público. `scripts/extrair_contornos.py` refaz o desenho das letras a partir das fontes; as correções de A, V e N estão em `dados/contornos.json`.
