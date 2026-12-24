# AGENTS.md: guia para o Codex (e qualquer outro agente)

Projeto: reconstrução em 3D, em 16:9 nativo, da vinheta Vanguarda Motor de 2004. O Claude Code construiu câmera, geometria, materiais, luz, fogo e animação. O papel do Codex é revisão técnica, comparação quadro a quadro, correção de divergências e otimização.

Leia nesta ordem: este arquivo, `PROGRESS.md`, `docs/DOCUMENTACAO_TECNICA.md`.

## Regras do cliente

1. Prioridade absoluta: fidelidade histórica, realismo metálico, animação mecânica detalhada e acabamento de cinema em 4K.
2. Nada de barras pretas, imagem esticada ou corte arbitrário.
3. Só a fonte fornecida (ITC Avant Garde Gothic Bold), com V = U+E04F e A = U+E000. Nada de fonte substituta nem low poly.
4. Não acrescente peça automotiva que não aparece no original sem justificar na documentação.
5. Efeitos sem exagero. A estética de 2004 vem primeiro.
6. Áudio: manter a trilha original como referência. Não gerar música nem efeitos por IA.
7. Não declarar render pronto sem conferir o arquivo.
8. Falar com o cliente em português do Brasil, sem jargão.

## Repositório público

Não envie `motor.mp4`, arquivos `.ttf` ou `.otf`, a foto das chamas do cliente, a textura feita dela (`texturas/filamentos_foto.png`), quadros extraídos do vídeo nem os vídeos de comparação. Peça esses arquivos ao cliente quando precisar deles.

## Mapa

| Caminho | Conteúdo |
|---|---|
| `blend/vanguarda_motor_2004.blend` | Cena pronta, com caminhos relativos |
| `scripts/renderizar.py` | Monta a cena do zero, salva o `.blend` e renderiza; pula os quadros que já existem |
| `scripts/vmt_base.py` | Câmera, relógio do motor, trocas de peça e contas de 4:3 para 16:9 |
| `scripts/vmt_geometria.py`, `vmt_cena.py`, `vmt_materiais.py`, `vmt_luz.py`, `vmt_fogo.py` | Partes da cena |
| `scripts/simular_fogo.py` | Simulador de combustão; grava os volumes em `cache_fogo/` |
| `scripts/gerar_estudio.py`, `extrair_contornos.py` | Geram o estúdio refletido e os contornos das letras |
| `scripts/vmt_entrega.py` | Codifica os MP4 e confere cada arquivo |
| `ferramentas/comparar.py` | Lado a lado, sobreposição e métricas |
| `ferramentas/medir_fogo.py`, `preparar_filamentos.py` | Medem o fogo do vídeo e preparam a textura das chamas |
| `ferramentas/medir_luz_letras.py` | Mede a luz das quinas e das laterais de cada letra de aço (`texturas/luz_*.exr`) |
| `dados/` | Câmera e movimento medidos, contornos, ambiente recuperado, mapa do fogo |
| `entregas/` | Vídeos finais e `verificacao.json`, com a conferência de cada um |
| `comparacoes/` | Métricas quadro a quadro |

## Comandos

```bash
pip install bpy==5.3.1 numba scipy opencv-python pillow     # Python 3.13; ou use o Blender 5.3

# com a foto das chamas do cliente em mãos: refaz a textura dos filamentos (sem ela, o simulador usa filamentos próprios)
python ferramentas/preparar_filamentos.py FOTO_DAS_CHAMAS.jpg

# fogo: grava cache_fogo/ (necessário antes do render)
for t in rajada1 rajada2 rajada3; do python scripts/simular_fogo.py $t 1.2; done
python scripts/simular_fogo.py logo 1.0

# só para refazer a medida do fogo (precisa do vídeo original separado em f_0001.png a f_0313.png)
python scripts/renderizar.py --saida quadros/metal --tamanho 1280x720 --quadros 178-246 --amostras 3 --sem-fogo --sem-lente
python ferramentas/medir_fogo.py PASTA_DOS_QUADROS quadros/metal
python ferramentas/medir_luz_letras.py PASTA_DOS_QUADROS          # luz das quinas e laterais; usa a medida do fogo

# montar a cena e salvar o .blend
python scripts/renderizar.py --salvar

# teste rápido
python scripts/renderizar.py --saida quadros/teste --tamanho 640x360 --quadros 46,97,142,206,266 --amostras 6

# mestre em 4K (acrescente --gpu para usar a placa de vídeo; para dividir em duas máquinas, --parte 0/2 em uma e --parte 1/2 na outra)
python scripts/renderizar.py --saida quadros/4k --tamanho 3840x2160 --quadros 1-313 --amostras 8

# codificar, conferir e comparar
python scripts/vmt_entrega.py quadros/4k
python ferramentas/comparar.py motor.mp4 quadros/4k --saida comparacoes
```

Com o programa Blender: `blender -b -P scripts/renderizar.py -- --saida ...`.

## Editou um script? Remonte o `.blend`

O `.blend` é gerado por `renderizar.py --salvar`. Uma mudança feita só no `.blend` se perde na próxima montagem. Leve a mudança para o script.

## Onde vale a pena revisar

1. **Quadros 3 a 40.** São os closes com menos pontos de apoio para a câmera. É onde a posição é menos certa.
2. **Traseira do virabrequim (quadros 126 a 135).** Aparece pequena e em parte escondida; a forma ali foi deduzida.
3. **Fogo quadro a quadro.** O lugar, o tamanho e a cor seguem o original. O desenho de cada labareda é próprio.
4. **Render por placa de vídeo.** Tudo aqui foi feito no processador. A opção `--gpu` existe em `renderizar.py`, mas não pôde ser testada em uma placa real. Compare um quadro com a versão entregue antes de refazer tudo.

## Cuidados

- As 14 letras são 13 posições: o R de aço e o R azul ocupam o mesmo lugar. Mexeu em um, mexa no outro.
- O reflexo do metal é o estúdio de `texturas/estudio_motor.exr`. Depois de mudar `gerar_estudio.py`, rode o script e compare os quadros 46, 62, 78 e 112.
- `compositor_device` fica em `CPU` de propósito: em `GPU`, que é o padrão do Blender, o compositor não roda em máquina sem placa de vídeo.
- O fogo da marca tem de sair de uma única simulação. Simular em dois trechos e juntar faz o desenho das chamas saltar na emenda.
- O denoise usa só a imagem (`RGB`), com a mesma semente a partir do quadro 246 para o metal parado não cintilar.
