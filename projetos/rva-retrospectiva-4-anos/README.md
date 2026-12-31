# Rede Vanguarda Arquivos — Evolução 2023–2027

Vídeo retrospectivo dos 4 anos da RVA, feito **inteiramente por programação**: 32 cenas, 5 min 16,8 s, 4K UHD (3840×2160), 30 fps, trilha original em 48 kHz.
Nada de After Effects, Premiere, Cinema 4D ou plugins pagos.

## O que tem aqui

| Pasta | Conteúdo |
|---|---|
| `timeline.json` | A linha do tempo: ordem das cenas, compassos e os 290 efeitos sonoros com tempo, volume, lado e duração |
| `ROTEIRO.md` | Roteiro, storyboard e a origem de cada fato mostrado na tela |
| `cenas/` | As 32 cenas, divididas por capítulo (prólogo, 2023, 2024, 2025, 2026, 2027) |
| `motor/` | Motor próprio de composição 3D (Python + OpenGL): câmeras, curvas, telas, texto cinético, lotes de render |
| `shaders/` | Shaders GLSL: TV de tubo, vidro, metal, luz volumétrica, desfoque de movimento e de foco, bloom, granulação |
| `blender/` | Modelos 3D dos logos, TV, videocassete e fitas; abertura fotorrealista em Cycles; arquivos `.blend` |
| `som/` | Partitura, sintetizadores, efeitos, mixagem e conferência da trilha |
| `fontes/` | Logos, fontes tipográficas (licença OFL), catálogo público do canal e lista de trechos |

Os vídeos antigos, as miniaturas do YouTube e os renders **não** ficam no repositório (ele é público). Eles são recriados pelos passos abaixo.

## Como refazer tudo

```bash
pip install -r requirements.txt               # e: ffmpeg, fluidsynth, fluid-soundfont-gm (apt)
RVA_DRIVE=<id da pasta> python motor/baixar_drive.py   # 1. baixa os vídeos do Google Drive
python motor/baixar_thumbs.py                 # 2. miniaturas do canal
python motor/extrair.py                       # 3. corta os trechos usados
python blender/exportar.py todos              # 4. malhas 3D (com --blend grava os projetos editáveis)
python blender/abertura.py tela && python blender/abertura.py render && python blender/abertura.py placa   # 5. abertura no Cycles
python som/mixar.py                           # 6. trilha, efeitos e master
python motor/render.py storyboard             # 7. um quadro por cena
python motor/render.py video --perfil previa  # 8. prévia 640×360
python motor/render.py video --perfil final   # 9. 4K
python motor/entregar.py final                # 10. junta imagem e som
                                              #     entregar.py compacto = 4K em H.265 com menos de 400 MB; partes = 4K dividido em pedaços
python motor/capa.py a                        # 11. miniatura do YouTube (PNG); b = versão com a TV, depois de capa.py tela e blender/capa_tv.py
```

### O render aguenta interrupção

- Cada lote tem 72 quadros (um compasso) e vira um arquivo próprio. Se o computador desligar, rode o mesmo comando: ele continua de onde parou.
- `python motor/render.py verificar --perfil final` procura lotes e quadros faltando.
- `python motor/render.py info` mostra o computador detectado e quantos processos serão usados. Com placa NVIDIA o OpenGL usa a GPU; sem ela, usa o processador.
- Para mexer em uma cena só: `python motor/render.py video --perfil previa --cena mil` (apague antes os lotes dela em `saida/previa/lotes`).

## Direitos

A trilha foi composta para este vídeo. As vinhetas históricas pertencem à Rede Vanguarda/TV Globo e aparecem como registro de memória.
O áudio original da vinheta do Agenda Vanguarda toca por cerca de 6 segundos no capítulo de 2023 e pode ser identificado pelo Content ID do YouTube.
As fontes Jost, VT323 e Caveat usam a licença aberta OFL. O banco de sons FluidR3 GM usa a licença MIT.
