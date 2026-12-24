# Vanguarda Especial 2004: instruções para agentes

Reconstrução 3D, em 16:9 nativo, da vinheta "Vanguarda Especial" de 2004. A prioridade absoluta é a fidelidade ao original: qualquer mudança precisa deixar os quadros mais parecidos com ele, medido, e não "mais bonitos".

**Exceção pedida pelo cliente (23/12/2026, à noite):** a frente de VANGUARDA é branco acetinado e ESPECIAL, com o último A, é ouro cromado. Esses dois acabamentos seguem as esferas de referência que ele mandou, não o original. Não volte ao metal claro nem ao ouro fosco de 2004. O resto continua fiel ao vídeo: câmera, letras, laterais, fundo, abertura escura e as luzes que correm pelas letras.

Leia antes de mexer: [PROGRESS.md](PROGRESS.md) (situação e próximos passos), [docs/DOCUMENTACAO_TECNICA.md](docs/DOCUMENTACAO_TECNICA.md) (como tudo funciona) e [docs/HIPOTESES_LATERAIS.md](docs/HIPOTESES_LATERAIS.md).

## Nunca publique

O repositório é público. Não versione nem envie:

- as fontes ITC Avant Garde (`.ttf`, `.otf`);
- o vídeo original e quadros extraídos dele;
- comparações que mostrem o original;
- as fotos das esferas de referência (só os mapas medidos nelas, em `texturas/`, estão aqui).

O `.gitignore` já bloqueia fontes, `referencia/`, `comparacoes/`, `quadros/` e `entregas/`. Comparações vão direto para o cliente. Os vídeos de `entregas/` levam a trilha original: só publique se ele pedir.

## Regras de fidelidade

- 361 quadros, 30 fps, 16:9 nativo. Sem esticar, sem tarjas laterais, sem deformar a tipografia.
- VANGUARDA em ITC Avant Garde Gothic Bold, ESPECIAL em Demi. Não trocar as fontes.
- Os números de `dados/` foram medidos. Não arredonde nem "arrume" à mão; se mudar um, compare antes e depois com o original em quadros espalhados pelo vídeo.
- Não acrescente efeitos modernos (profundidade de campo, granulado, bloom extra).

## Convenções

- Quadro do Blender = quadro do vídeo + 1. Arquivos e textos usam o número do vídeo (0 a 360).
- Espaço do letreiro: x direita, y cima, z para quem olha. No Blender: (x, −z, y).
- Cores na escala de vídeo, com transformação "Raw". Não troque para AgX, Filmic ou Standard.
- `dados/animacao.json` e `dados/raios.json` usam curvas [[quadro, valor], …] com interpolação cúbica monótona (`ve_curvas.valor`).
- Código e nomes em português, sem acentos nos scripts.

## Comandos

```bash
pip install bpy==5.3.1 numpy                                               # Python 3.13; precisa também de ffmpeg
python scripts/renderizar.py --largura 1280 --amostras 6 --processos 4     # prévia
python scripts/renderizar.py --largura 3840 --amostras 8 --processos 2     # final (16 GB de memória)
python scripts/codificar.py quadros/3840 --audio VIDEO_ORIGINAL.mp4        # MP4 em 4K, Full HD e 720p, já conferidos
python scripts/montar_cena.py                                              # salva o .blend
python scripts/comparar.py quadros/3840 --original VIDEO_ORIGINAL.mp4      # lado a lado, para o cliente
python scripts/testar_acabamentos.py                                       # prova do branco e do ouro em esferas
```

- `renderizar.py` pula os quadros prontos. Para refazer um trecho, apague só os PNG dele. Depois de mudar `dados/` ou `scripts/`, os quadros antigos não valem mais para os trechos afetados.
- Memória em 4K: cada processo chega a 3 GB até o quadro 261 e a 5 GB do 262 em diante, quando entra o ouro. O pico dura poucos segundos, na hora de juntar as camadas. Em 16 GB, use 2 processos: com 4, os picos coincidem e o sistema derruba algum (código −9). O render se recupera sozinho, mas perde minutos a cada queda.
- Durante um render longo, trabalhe numa cópia de `scripts/`, `dados/` e `texturas/`: os processos leem esses arquivos quando reiniciam.

## Antes de dar por pronto

1. Renderize alguns quadros com e sem `--todas`: a diferença tem de ser zero.
2. Confira os 361 PNG (tamanho, 16 bits, nenhum preto fora do 360).
3. Leia `entregas/verificacao.json`: todos os vídeos com `"ok": true`.
4. Atualize PROGRESS.md e CHANGELOG.md.
