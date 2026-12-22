# Progresso: Vanguarda Mix 2004 | Widescreen Remastered

| Etapa | Situação |
|---|---|
| Análise dos 221 quadros, câmera e tipografia | pronta |
| Rastreamento 3D das 12 letras (posição e rotação em todos os quadros) | pronto |
| Geometria das 12 letras (ITC Avant Garde Bold, V e A especiais) | pronta |
| Animação com keyframes individuais | pronta |
| Materiais, luz, flash e compositor | em ajuste fino |
| Prévia 720p | em render |
| Full HD e 4K | falta |
| Comparações com o original | falta |
| Documentação técnica completa | falta |

Montar a cena: `blender -b --factory-startup -P scripts/vm_cena.py`
Renderizar: `blender -b blend/vanguarda_mix_2004.blend -P scripts/vm_render.py -- --saida quadros --largura 1280`
