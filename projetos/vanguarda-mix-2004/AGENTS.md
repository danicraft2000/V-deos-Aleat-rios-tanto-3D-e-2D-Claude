# AGENTS.md: guia para o Codex (e qualquer outro agente)

Projeto: recriação em 3D, em 16:9 nativo, da vinheta Vanguarda Mix de 2004. O Claude Code construiu geometria, materiais, luz e animação. O papel do Codex é revisão técnica, comparação quadro a quadro, correção de divergências e otimização.

Leia nesta ordem: este arquivo, `PROGRESS.md`, `docs/DOCUMENTACAO_TECNICA.md`.

## Regras do cliente

1. Fidelidade histórica vem primeiro na animação, no enquadramento e nas cores do MIX.
2. VANGUARDA é **cromado claro**, mais claro que cinza comum. MIX tem **metal em 0,5**. Os dois foram pedidos depois do briefing e valem para a entrega.
3. Nada de barras pretas, imagem esticada ou corte de elementos.
4. Só a fonte fornecida. Nada de fonte substituta nem low poly.
5. Áudio: manter a trilha original como referência. Não gerar música nem efeitos por IA.
6. Não declarar render pronto sem conferir o arquivo.
7. Falar com o cliente em português do Brasil, sem jargão.

## Repositório público

Não envie `mix.mp4`, arquivos `.ttf` ou `.otf`, nem quadros extraídos do vídeo. Peça esses arquivos ao cliente quando precisar deles.

## Mapa

| Caminho | Conteúdo |
|---|---|
| `blend/vanguarda_mix_2004.blend` | Cena pronta, com caminhos relativos |
| `scripts/vm_cena.py` | Monta a cena do zero e salva o `.blend` |
| `scripts/vm_geometria.py`, `vm_animacao.py`, `vm_materiais.py`, `vm_luz.py` | Partes da cena |
| `scripts/vm_render.py` | Renderiza quadros; pula os que já existem |
| `scripts/vm_entrega.py` | Codifica os MP4 e confere cada arquivo |
| `scripts/vm_curvas.py` | Reduz `cena_densa.json` a keyframes |
| `scripts/gerar_estudio.py`, `gerar_texturas.py`, `extrair_contornos.py` | Geram texturas e contornos |
| `ferramentas/comparar.py` | Lado a lado, sobreposição e métricas |
| `ferramentas/recuperar_reflexos.py` | Recupera e refina os mapas de reflexo |
| `ferramentas/ajustar_profundidade.py` | Aplica a profundidade medida de M, X e do A de "DA" |
| `dados/` | Contornos, calibração, animação e flash |
| `entregas/` | Vídeos finais e `verificacao.json`, com a conferência de cada um |
| `comparacoes/` | Métricas quadro a quadro. Os vídeos de comparação mostram o original, então não ficam no repositório |

## Comandos

```bash
# montar a cena
blender -b --factory-startup -P scripts/vm_cena.py

# versão de entrega
blender -b blend/vanguarda_mix_2004.blend -P scripts/vm_render.py -- --saida quadros --largura 3840 --amostras 8 --limiar 0

# versão histórica, a única que serve para medir fidelidade
blender -b blend/vanguarda_mix_2004.blend -P scripts/vm_render.py -- --saida quadros_hist --largura 1280 --amostras 8 --limiar 0 --cromado 0 --metal-mix 0

# comparar com o original
python3 ferramentas/comparar.py mix.mp4 quadros_hist --saida comparacoes

# codificar e conferir
python3 scripts/vm_entrega.py quadros
```

Dá para usar o módulo `bpy` no lugar do Blender: `python scripts/vm_render.py --blend blend/vanguarda_mix_2004.blend --saida quadros`.

Testado no Blender 4.5.18 LTS e no 5.3.1, abrindo o `.blend` e montando do zero. A imagem é a mesma nos dois. O arquivo do repositório foi salvo no 4.5, que é o mais antigo que abre.

## Editou um script? Remonte o `.blend`

O `.blend` é gerado por `vm_cena.py`. Uma mudança feita só no `.blend` se perde na próxima montagem. Leve a mudança para o script.

## Onde vale a pena revisar

1. **Letra I, quadros 7 a 18.** É a pose menos precisa.
2. **Laterais do 16:9 entre os quadros 50 e 70.** Os reflexos ali são estimados.
3. **Brilhos em estrela** (quadros 21 a 28, 36 a 42, 54 a 70). Estão nos mapas de reflexo, mais suaves que no vídeo.
4. **Render por placa de vídeo.** Tudo aqui foi feito no processador. Falta uma opção em `vm_render.py` para usar a GPU.

## Cuidados

- Para mudar só quem passa na frente, mexa na `escala` da letra em `cena_densa.json` junto com a posição, sempre em torno da câmera. A imagem fica igual e só a ordem muda.
- A pose de uma letra muda o que ela reflete. Se mexer em `animacao.json`, refaça os mapas com `recuperar_reflexos.py`.
- Os materiais usam `emission_sampling = 'NONE'` de propósito. Com `AUTO` o render fica bem mais lento e granulado.
- O denoise usa só a imagem (`RGB`). Com albedo e normal sem pré-filtro aparecem pontinhos brancos no cromado.
