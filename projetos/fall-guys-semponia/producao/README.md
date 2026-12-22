# Produção do trailer "Fall Guys: A Semponia da Temporada"

Tudo é gerado por código, sem Adobe. O desenho é vetor em **Canvas (Skia) no Node**, quadro a quadro. O som é feito em **Python** e a montagem no **FFmpeg**. Nenhuma imagem, música ou efeito é baixado da internet.

## Passo a passo

```bash
# 0) programas do sistema (Ubuntu/Debian)
sudo apt install ffmpeg fluidsynth fluid-soundfont-gm rubberband-cli
npm install
pip install numpy scipy soundfile numba mido kokoro-onnx

# 1) tempos das cenas, falas e efeitos -> build/tempo.json (rode de novo se mudar o tempo de alguma cena)
node exporta.mjs

# 2) vozes (modelo Kokoro: github.com/thewh1teagle/kokoro-onnx/releases)
python3 audio/vozes.py <pasta_do_modelo>

# 3) efeitos, música e mixagem -> build/mix.wav
python3 audio/efeitos.py
python3 audio/musica.py
python3 audio/mixar.py

# 4) vídeo (1920x1080, 60 quadros por segundo) -> build/video.mp4
node render.mjs
#    para conferir antes:
#    node render.mjs --fotos 12.5,77.5          quadros parados
#    node render.mjs --folha 83,98,24           folha com vários quadros
#    node render.mjs --trecho 77,84 --rapido    um trecho leve, para ver o movimento

# 5) junta tudo
./finalizar.sh
```

A renderização completa leva uns 7 minutos com 4 núcleos. O andamento fica em `build/progresso.txt`.

## Onde mexer

| O quê | Arquivo |
|-------|---------|
| Ordem das cenas, legendas e barras de cinema | `src/filme.js` |
| São Paulo, casa, plantão, AMONGO e portal | `src/ato1.js` (cidade em `sp.js`, sala em `sala.js`) |
| Lobby, as 4 provas e a sala dos eliminados | `src/ato2.js` (pistas em `arenas.js`) |
| Transformação e Coroa Montanha | `src/ato3.js` |
| Salto, título e "Em Breve!" | `src/final.js` (logo em `logo.js`) |
| Desenho dos personagens | `src/danicraft.js`, `amongo.js`, `jujuba.js`, `cachorro.js`, `rino.js` |
| Efeitos de anime (fumaça, impacto, linhas) | `src/fx.js` |
| Texto e jeito das falas | `audio/vozes.py` |
| Música, cena por cena | `audio/musica.py` |
| Cada efeito sonoro | `audio/efeitos.py` |
| Volume de voz, música e efeitos | começo de `audio/mixar.py` |

## Trocar uma voz sintética por uma gravação

Grave a fala, salve em `build/vozes/` com o mesmo nome (por exemplo `dani_casa.wav`) e rode os passos 3 e 5. Os nomes e textos estão na lista `FALAS` de `audio/vozes.py`.

## Mudar o título

O texto da faixa está em `src/final.js` ("A SEMPONIA DA TEMPORADA"). A narração é a fala `narrador_titulo` em `audio/vozes.py`.
