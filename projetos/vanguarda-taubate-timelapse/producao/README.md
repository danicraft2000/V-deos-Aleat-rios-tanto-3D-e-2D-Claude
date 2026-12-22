# Produção do timelapse "Alto de São Pedro"

Tudo é gerado por código, sem Adobe e sem imagem de IA: **Blender/Cycles** (3D), um **motor próprio de composição** em Python e C++ (céu, nuvens, noite, cor) e **FFmpeg** (montagem).

## Como funciona

1. `cena/` modela o lugar em cada época: torre, sede, letreiro, ruas, casas, carros, vegetação e a cidade real ao fundo.
2. `placas.py` renderiza cada câmera uma vez por época, com a luz **separada**: céu em três partes, dezenas de posições do sol, luz rebatida, postes, letreiro, balizas e janelas.
3. `filme/` junta as luzes na proporção certa para qualquer hora do dia. Assim o sol anda de verdade, com sombras corretas, sem renderizar cada quadro em 3D.
4. `filme/trans.py` calcula em que instante cada ponto da imagem passa de uma época para a outra. É assim que a torre sobe, o reboco corre pela parede e as letras entram uma a uma.

## Passo a passo

```bash
pip install bpy numpy scipy numba opencv-python-headless pillow pyoidn OpenEXR opencolorio soundfile
# 1) cenas 3D (uma por época)
PY=python ./cenas.sh
# 2) placas com a luz separada (em 4 núcleos leva cerca de 1h30; no máximo 2 por vez com 16 GB de memória)
python -m filme.plano fila $(which python) 2
# 3) conferir uma tomada antes de renderizar
python -m filme.roteiro lista
python -m filme.roteiro previa 07_obra 8 /tmp/obra.jpg
# 4) trilha
python -m filme.trilha
# 5) todos os quadros e o vídeo final
python renderiza.py
```

O que é gerado fica em `../build/`, fora do git.

## Onde mexer

| O quê | Arquivo |
|-------|---------|
| Tempo das tomadas, textos, horas do dia, ritmo dos anos | `filme/roteiro.py` |
| Intensidade das luzes da noite e cor de cada época | `filme/tomadas.py` |
| Câmeras | `cena/cameras.py` |
| Sede, letreiro, faixa arco-íris, portões | `cena/sede.py`, `cena/letreiro.py` |
| Carros e placas de carro | `cena/carros.py` |
| Música e efeitos | `filme/trilha.py` |

## Dados e licenças

| O quê | Fonte | Licença |
|-------|-------|---------|
| Relevo e serra | Copernicus DEM GLO-30 (© DLR/Airbus, ESA) | uso livre com crédito |
| Cor do vale e da serra | Copernicus Sentinel-2, 3 de agosto de 2024 | uso livre com crédito |
| Construções e ruas | © OpenStreetMap e Overture Maps | ODbL |
| Estrelas | catálogo do `d3-celestial`; as mais fracas, na Via Láctea, são inventadas | BSD-3 |
| Fontes Barlow Condensed e Jost | Google Fonts, via Fontsource | SIL OFL (em `filme/fontes/`) |

As fotos de referência do canal serviram só para olhar; nenhuma entra no vídeo nem no repositório. "Vanguarda" e "TV Vanguarda Paulista" são marcas dos seus donos e aparecem aqui apenas na reconstituição do lugar, em um projeto de fã sem fins comerciais.
