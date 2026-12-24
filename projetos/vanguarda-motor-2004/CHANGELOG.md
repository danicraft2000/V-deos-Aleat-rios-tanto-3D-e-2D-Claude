# Histórico de mudanças

## 24/12/2026: primeira versão (em produção)

### Cena
- Câmera original reconstruída nos 313 quadros a partir dos contornos das peças e letras.
- 14 letras independentes feitas da ITC Avant Garde Gothic Bold, com V e A especiais. O A e o V foram ajustados ao desenho de 2004, que é um pouco diferente do da fonte.
- Pistões com o contorno das letras, canaletas, pino cromado, anéis de trava, quatro bielas e virabrequim inteiro.
- Movimento medido no vídeo: giro a cada 20,1 quadros, explosões no topo do curso de cada pistão.
- Estúdio de luz recuperado dos reflexos do próprio vídeo, com caixas de luz de borda definida para 4K.

### Fogo
- Simulador de combustão próprio, com volumes 3D renderizados no Cycles.
- Fogo da marca guiado por um mapa grosseiro medido no original; o desenho das chamas é novo.
- Filamentos da foto de chamas do cliente arrastados pelo fluido como textura animada.
- Luz do fogo no metal com intensidade medida em cada explosão.

### Correções durante a produção
- Luzes esféricas do fogo deixavam borda dura e um véu roxo nas letras azuis. Foram trocadas por luz calculada pela distância.
- Explosões estavam ocas. Ganharam um miolo macio e denso, como no vídeo.
- Curvas das peças foram refinadas: em 4K apareciam faixas verticais na lateral do pistão.
- O fogo morria à direita do R, onde o quadro 4:3 acaba. Agora continua para fora e some aos poucos.
- O fogo da marca passou a sair de uma única simulação. Em duas metades, o desenho saltava no quadro 246.
- A medida do fogo no vídeo foi refeita. Agora separa o fogo do metal que aparece através dele e distingue laranja, amarelo e fumaça.
- A transparência do fogo da marca passou a seguir a do original. Antes, VAN escurecia atrás das chamas; no vídeo ela fica laranja e clara.
- As labaredas subiam cerca de dez vezes mais rápido que as de 2004. O ritmo agora é o medido.
- MOTO entrava adiantado e em pé. Agora desliza inclinado 29%, para no quadro 212 e balança até o 232, como no vídeo.
- As quinas e as laterais das letras de aço usavam a mesma luz para todas. Agora cada letra tem a sua, medida no vídeo: fio claro no A e no N, D escuro, parede do N quase branca.
- As laterais das letras azuis ganharam o cromado do original.
- As laterais de MOTO apareciam na frente do fogo. No vídeo o fogo as cobre; só a face fica na frente. A ordem foi corrigida, inclusive dentro do furo do segundo O.
