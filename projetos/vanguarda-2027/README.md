# Vanguarda 2027

Remake de fã, em 3D, das 20 vinhetas que a Rede Vanguarda usou em 2004. Cada programa ganhou uma ideia própria, com movimentos que não existiam na época, e todas terminam na mesma assinatura de três linhas: **VAN / GUAR / DA**.

Tudo é código. O Python monta as cenas no Blender e o Cycles calcula a luz por path tracing. Nenhum gerador de vídeo por IA entra no processo.

![As 20 vinhetas](storyboards/00_colecao.jpg)

- [As 20 ideias, com os storyboards](CONCEITOS.md)
- [Prévias em movimento](previas/) (sem som no repositório)
- [Arquivos .blend editáveis](blend/)

## Renderizar em Full HD ou 4K no seu PC

Para Windows com placa NVIDIA. Os scripts procuram OptiX, depois CUDA e, se não houver placa, usam o processador.

1. Instale o [Blender 5.3](https://www.blender.org/download/), que é gratuito.
2. Baixe o projeto em ZIP nesta mesma página (botão **Code**, depois **Download ZIP**) e extraia a pasta inteira.
3. Dê dois cliques em `RENDERIZAR.bat`. Se o Windows avisar que o arquivo é desconhecido, clique em **Mais informações** e em **Executar assim mesmo**.
4. Na primeira vez ele abre a pasta das fontes. Copie para lá a ITC Avant Garde Gothic Bold e a Demi (`.ttf`). Elas são comerciais, por isso não estão aqui.
5. Escolha a qualidade e o número da vinheta.

Pode fechar no meio: ao abrir de novo, ele continua de onde parou. A tela mostra a porcentagem da vinheta e da coleção inteira, e o PC não entra em repouso enquanto renderiza. Os vídeos saem em `build/videos/`.

Comece por uma vinheta curta, como a 02, em prévia. Ela mostra quanto tempo a sua placa leva antes de você deixar as 20 rodando.

No Linux e no macOS: `./renderizar.sh 05 final`.

### Colocar as trilhas novas

1. Coloque os arquivos em `material/trilhas/`, com o número na frente: `05 News.wav`, `06 Esporte.mp3`.
2. Abra `RENDERIZAR.bat` e escolha a opção 5. Ela remonta os vídeos com o som novo, sem renderizar nada de novo.

A animação segue as batidas da trilha de 2004 (anotadas em `producao/batidas_2004.json`). Se a trilha nova tiver outro andamento, os tempos da cena precisam ser ajustados.

### Só abrir e mexer

Os arquivos de `blend/` abrem direto no Blender, com letras, luzes, câmera e animação. As letras já são malha, então não precisam da fonte. O script de cada cena continua sendo o original: é nele que se muda uma ideia pela raiz.

## Regras de direção de arte

- **Fundo sempre preto.** A câmera nunca vê céu, parede ou chão aceso. As luzes são ligadas só às peças, então o que aparece é o que a luz toca.
- **A assinatura não muda.** VAN / GUAR / DA em ITC Avant Garde Gothic, com o V e o A especiais. Durante a vinheta as letras podem se soltar, girar e quebrar, mas o final fica legível e de frente.
- **A cor nasce de um fenômeno.** Óxido de titânio, plasma, filme de sabão, gelo, eclipse. Em 2004 ela era pintada no fundo.
- **Um programa, uma linguagem.** Nenhuma vinheta repete o movimento ou a câmera de outra.

## Como está organizado

| Pasta ou arquivo | O que tem |
|---|---|
| `producao/cenas/` | Uma vinheta por arquivo, com a ideia escrita no topo |
| `producao/vg/` | A oficina: letras, metais, vidro, luz, câmera, fluido e efeitos |
| `producao/render.py` | Renderiza qualquer cena, quadro ou trecho |
| `producao/montar.py` | Junta quadros e som em MP4 |
| `producao/baixar_recursos.py` | Baixa HDRIs e texturas livres (opção 4 do menu) |
| `producao/gera_malhas.py`, `gera_texturas.py` | Simulações e texturas próprias, já calculadas (líquido do Mix, geada do Inverno, desgaste dos metais) |
| `storyboards/`, `previas/`, `blend/` | O que já foi renderizado e exportado |
| `material/` | Suas fontes, trilhas e referência. Fica só na sua máquina |

Para testar um quadro só: `python producao/render.py --cena 05 --perfil quadro --tempos 2.5`.

## O que já foi feito e o que falta

- Storyboards e prévias foram renderizados em Cycles num servidor sem placa de vídeo, em resolução menor e com poucas amostras. O final em Full HD ou 4K ainda não foi renderizado: ele depende do seu PC.
- Os arquivos `.blend` foram abertos e conferidos num Blender limpo, versão 5.3.1.
- `RENDERIZAR.bat` foi testado num Windows simulado (Wine), com um Blender de mentira no lugar do verdadeiro. Num Windows real, com placa NVIDIA, ainda não. Se der erro, a mensagem na tela diz onde parou.

## Créditos

- Vinhetas originais: Rede Vanguarda, 2004. O projeto não tem ligação oficial com a emissora.
- HDRIs: [Poly Haven](https://polyhaven.com/hdris), CC0.
- Tipografia: ITC Avant Garde Gothic, da International Typeface Corporation. Não distribuída aqui.
