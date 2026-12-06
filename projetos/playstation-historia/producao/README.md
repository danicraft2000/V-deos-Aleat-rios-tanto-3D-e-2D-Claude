# Produção do vídeo "A História do PlayStation"

Vídeo de fã em motion 3D, 16:9 (1920×1080, 30 fps), cerca de 3 min 54 s.
Tudo é gerado por código, sem Adobe:

- **Three.js** para os consoles, controles e discos, modelados à mão em código.
- **Canvas** para textos, gráficos e transições.
- **Chromium headless** para renderizar quadro a quadro.
- **numpy/scipy** para a música e os efeitos, que são originais e livres de direitos.
- **FFmpeg** para a montagem.

## Passo a passo

```bash
# 1) narração com voz sintética (Kokoro, offline; modelo em github.com/thewh1teagle/kokoro-onnx/releases)
pip install kokoro-onnx soundfile
python3 tts.py <pasta_do_modelo> build/voz
#    regravar só algumas falas: SO=p4c,p5a python3 tts.py <pasta_do_modelo> build/voz
# 2) linha do tempo (cenas, eventos e efeitos se ajustam à duração de cada fala)
python3 montar_timeline.py
# 3) trilha (música + efeitos + narração, com ducking)
pip install scipy
python3 audio_mix.py
# 4) vídeo
cd render && npm install && node render.mjs && cd ..
#    conferir quadros soltos:   node render/render.mjs --stills 42,106,183
#    ver um modelo isolado:     node render/render.mjs --vitrine ps5:0.6:0.15
# 5) junta tudo e normaliza o volume (-14 LUFS, padrão do YouTube)
./finalizar.sh        # -> build/A_Historia_do_PlayStation.mp4
```

## Onde mexer

| O quê | Arquivo |
|-------|---------|
| Texto e pronúncia da narração | `narracao.json` |
| Ordem das cenas, pausas, eventos e efeitos sonoros | `montar_timeline.py` (gera `timeline.json`) |
| Visual de cada cena (câmera, textos, animações) | `render/src/scenes.js` |
| Modelos 3D (PS1 a PS5, PSP, Vita, controles, discos, capas) | `render/src/models.js` |
| Textos, contadores, transição dos símbolos, pós-processamento | `render/src/fx.js` |
| Luz, materiais e câmera | `render/src/three3d.js` |
| Música (um estilo por geração) e efeitos sonoros | `audio_mix.py` |

## Regras do projeto

- Nenhum som ou logo oficial da Sony. Os jogos aparecem só pelo nome, em capas abstratas.
- O vídeo termina com o aviso: "Vídeo de fã, sem vínculo com a Sony. PlayStation é marca da Sony Interactive Entertainment."
