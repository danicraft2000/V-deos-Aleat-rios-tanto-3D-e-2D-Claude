# Produção do render 3D "Antiga sede da Rede Vanguarda em Taubaté"

Tudo é gerado por código, sem Adobe: **Blender 5.3** como módulo Python (`bpy`, motor **Cycles**), **Pillow** (texturas 2D), **numpy** (som ambiente sintetizado) e **FFmpeg** (montagem).

## Passo a passo

```bash
# 0) a fonte ITC Avant Garde Gothic Std Bold fica em ../material/fontes/ITCAvantGardeStd-Bold.ttf
#    (arquivo comercial, fora do Git). V = U+E04F e A = U+E000 são os caracteres especiais da placa.
# 1) texturas 2D: logo do Link Vanguarda, placa de inauguração, telas, letreiro de LED, V arco-íris, mural da redação
python3 texturas.py
# 2) conferir quadros soltos de um plano (sem tocar nos quadros finais)
cd blender
/opt/bvenv/bin/python render.py --plano 6 --res 960 --spp 8 --quadros 1,96,192 --saida /tmp/previa
# 3) render final; pode ser interrompido e retomado (quadros prontos são pulados)
./fila.sh 1:1920:6 2:1920:6 3:1920:6 4:1920:6 9:1920:6 5:1600:8 6:1600:8 7:1600:8 8:1600:8
python3 progresso.py   # quadros prontos por plano, porcentagem e previsão de término
# 4) montagem: fusões, granulação, vinheta e som ambiente -> ../build/sede_vanguarda_taubate_3d.mp4
cd .. && python3 montar.py
```

## Planos

| Plano | Duração | O que mostra | Câmera |
|-------|---------|--------------|--------|
| 1 | 6,5 s | Céu de meio-dia e o topo da torre | `planos.py` (`p1`) |
| 2 | 8 s | Drone em arco ao redor da torre até a fachada | `planos.py` (`p2`) |
| 3 | 7 s | Travelling pela placa VANGUARDA | `planos.py` (`p3`) |
| 4 | 9 s | Calçada ao longo do muro e das 3 aletas arco-íris | `planos.py` (`p4`) |
| 5 + 6 | 14,5 s | Um movimento só: portão aberto, escada, porta de vidro que se abre e curva pela recepção até o balcão | `planos_int.py` (`camera_56`) |
| 7 | 7,5 s | Do balcão para a divisória da **redação, de frente para a recepção**; a porta com o PUXE abre e a câmera entra | `planos_int.py` (`p7`) |
| 8 | 10,5 s | Estúdio do Link Vanguarda (2012): arco por trás das câmeras até o plano frontal da bancada | `planos_int.py` (`p8`) |
| 9 | 5 s | Encerramento: fachada inteira com a torre | `planos.py` (`p9`) |

Os planos 5 e 6 seguem a mesma linha do tempo (câmera, portas e exposição), então o corte entre eles não aparece. As outras passagens são cortes secos ou fusões de 0,5 s (1→2, 7→8 e 8→9), como no roteiro.

## Onde mexer

| O quê | Arquivo |
|-------|---------|
| Muro, portões, aletas arco-íris, placa VANGUARDA, torre, escada, pátio, prédio, postes, céu e sol | `blender/exterior.py` |
| Árvores, palmeiras e arbustos | `blender/vegetacao.py` |
| Bairro ao redor (casas, árvores e chão urbano) | `blender/cidade.py` |
| Recepção (balcão, letras, placa de inauguração, porta "NO AR") e redação (divisória com faixa vermelha, REDAÇÃO, PUXE, mesas, TVs, mural de cortiça, armário com pastas, arquivo de aço, bebedouro) | `blender/interior.py` |
| Estúdio do Link Vanguarda 2012 (cenário, telas, letreiro de LED, bancada com o V, câmeras, luzes) | `blender/estudio.py` |
| Câmeras dos planos externos | `blender/planos.py` |
| Câmeras dos planos internos, portas que abrem e exposição | `blender/planos_int.py` |
| Montagem da cena e configurações de render (amostras, denoiser, AgX) | `blender/cena.py` |
| Fila de render | `blender/fila.sh` |
| Edição, transições, granulação, vinheta e som | `montar.py` |

## Configurações de render

| Partes | Resolução | Amostras por pixel | Luz indireta |
|--------|-----------|--------------------|--------------|
| Exterior (planos 1 a 4 e 9) | 1920×1080 | 6 + OpenImageDenoise | GI rápido (1 rebote de AO) |
| Interior e estúdio (planos 5 a 8) | 1600×900, ampliado para 1080p na montagem | 8 + OpenImageDenoise | GI rápido (2 rebotes de AO) |

Cor em **AgX** (look "Medium High Contrast"), desfoque de movimento com obturador de 180°. Num processador de 4 núcleos sem GPU, cada quadro levou de 10 a 22 s: cerca de 7,5 h para os 1.632 quadros do render final.

A montagem sai em H.264 de 8 bits (CRF 18, cerca de 11,5 Mbps, perto de 95 MB para os 66,5 s), com som AAC de 192 kbps. A granulação é fina e só de luminância (`GRAO` em `montar.py`). Ela também funciona como dither: sem ela o degradê do céu vira faixas. Uma granulação mais forte ou com cor deixa o arquivo enorme (a primeira versão, com 0,011 + cor, dava 42 Mbps), e o YouTube borra esse ruído quando recodifica.
