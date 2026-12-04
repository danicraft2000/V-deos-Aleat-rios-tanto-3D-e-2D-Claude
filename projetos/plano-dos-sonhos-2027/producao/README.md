# Produção do vídeo "Plano dos Sonhos 2027"

Tudo é gerado por código, sem Adobe: **Three.js** (cenas 3D realistas), **Canvas** (textos e gráficos 2D),
**Chromium headless** (render quadro a quadro) e **FFmpeg** (montagem). Música, efeitos e narração também são
sintetizados aqui, então o vídeo não tem nada com direitos autorais de terceiros.

- Formato: vertical 9:16, 1080×1920, 30 fps, 2 min 9 s (129,4 s)
- Narração: voz sintética Kokoro (`pm_alex`), offline
- Música: lo-fi original em Fá maior (~96 BPM), feita pelo `audio_mix.py`
- Volume final: −14 LUFS (padrão do YouTube/Instagram)

## Passo a passo

```bash
# 1) narração (modelo em github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0)
pip install kokoro-onnx soundfile
python3 tts.py <pasta_do_modelo> build/voz
# 2) trilha: música + efeitos + narração, com a música abaixando quando a voz fala
pip install numpy scipy soundfile
python3 audio_mix.py                       # -> build/audio/mix.wav
# 3) vídeo (render em 4 processos paralelos; ~30 min numa máquina sem GPU)
cd render && npm install && node render.mjs --workers 4 && cd ..
#    conferir quadros soltos: node render.mjs --stills 3.0,26.5,58.5   -> build/stills/
# 4) junta tudo
./finalizar.sh                             # -> build/Plano_dos_Sonhos_2027.mp4
```

O render abre o Chromium pelo Playwright. Se ainda não tiver: `npm install playwright` e
`npx playwright install chromium` dentro de `render/`.

## Onde mexer

| O quê | Arquivo |
|-------|---------|
| Tempo das cenas, falas, seções da música e efeitos sonoros | `timeline.json` |
| Texto da narração, voz e velocidade | `narracao.json` |
| Visual de cada cena (textos, valores, animações, câmera) | `render/src/scenes.js` |
| Objetos 3D (consoles, potes, TV, celular, calendário…) | `render/src/modelos.js` |
| Luz, materiais, sombras e brilho | `render/src/three3d.js` |
| Cores, caixinhas (nomes e valores), ícones e textos 2D | `render/src/fx.js` |
| Música e efeitos sonoros | `audio_mix.py` |

Os valores das caixinhas ficam em `CAIXINHAS` (`render/src/fx.js`). Se mudar algum, confira também os textos
de `scenes.js` e a narração (`narracao.json`), que citam os mesmos números.

## As 12 cenas

| Tempo | Cena | O que mostra |
|-------|------|--------------|
| 0–8,4 s | gancho | Moedas caindo, R$ 8.750 do 1º lugar e o medo de gastar por impulso |
| 8,4–14,6 s | impulso | Anúncios ("só hoje!", "12x sem juros") drenando o saldo, depois rebobina |
| 14,6–21,8 s | janeiro | Calendário virando para janeiro de 2027: nada de parcelar antes |
| 21,8–36,0 s | caixinhas | Os 4 potes enchendo: reserva, coleção, reparos e projetos |
| 36,0–42,2 s | rendendo | O dinheiro parado rende no CDB/Tesouro Selic (estimativa) |
| 42,2–63,0 s | coleção | Os 5 consoles "fat" (PS1 ao PS5) num carrossel, com teto de preço |
| 63,0–71,6 s | feira | Feira do Rolo: testar, limpar e consertar antes de pagar |
| 71,6–79,2 s | online | Mercado Livre / Shopee: checklist antes de comprar |
| 79,2–97,4 s | projetos | 99Freelas: restaurar as trilhas e recriar as 20 vinhetas |
| 97,4–111,8 s | linha | 2027 mês a mês, com o fechamento em dezembro |
| 111,8–121,4 s | regras | As 5 regras contra o impulso |
| 121,4–129,4 s | final | "2019: um sonho. 2027: um plano." |
