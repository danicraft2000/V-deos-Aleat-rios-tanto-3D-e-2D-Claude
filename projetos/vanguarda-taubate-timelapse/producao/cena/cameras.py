"""Câmeras do filme (posição, alvo, lente) e resolução das placas."""
CAMS = {
    # nome: (posição, alvo, lente mm, (largura, altura))
    'W': ((14.0, -112.0, 23.0), (-7.0, 0.0, 29.0), 25.0, (2112, 1188)),      # drone: colina, torre inteira, Cristo e a serra
    'A': ((26.0, -30.5, 8.5), (-4.5, 0.5, 6.3), 25.0, (2112, 1188)),         # esquina, do alto
    'B': ((-2.0, -23.0, 2.3), (-5.2, 0.0, 4.3), 22.0, (2112, 1188)),         # nível da rua (foto de 2011)
    'P': ((-14.5, -22.0, 3.0), (-9.6, -2.0, 4.6), 32.0, (2016, 1134)),       # placa TV Vanguarda Paulista
    'G': ((-6.2, -17.2, 1.7), (-9.0, -8.2, 1.75), 35.0, (2016, 1134)),       # faixa arco-íris do portão
    'L': ((1.0, -14.0, 3.2), (0.0, -3.6, 4.0), 40.0, (2016, 1134)),          # letreiro
    'T': ((24.0, -24.0, 2.0), (0.0, 0.0, 27.0), 24.0, (2112, 2112)),         # da rua, torre inteira contra o céu (placa alta para o movimento de tilt)
}
