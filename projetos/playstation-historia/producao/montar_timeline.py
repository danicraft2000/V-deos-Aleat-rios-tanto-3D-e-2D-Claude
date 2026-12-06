"""Monta timeline.json a partir da duração real de cada fala (build/voz/duracoes.json).

Uso: python montar_timeline.py
A linha do tempo é a mesma para o vídeo (render/) e para o som (audio_mix.py):
- cenas: início e fim de cada cena
- falas: quando cada fala começa (t) e quanto dura (d)
- ev: momentos marcados (batidas visuais), usados pelas animações e pelos efeitos sonoros
- sfx: efeitos sonoros [nome, tempo]
- musica: seções da trilha
"""
import json
import pathlib

AQUI = pathlib.Path(__file__).parent
DUR = json.loads((AQUI / "build" / "voz" / "duracoes.json").read_text())

# (cena, respiro antes da 1ª fala, [(fala, respiro antes), ...], respiro depois da última fala)
ROTEIRO = [
    ("gancho", 1.6, [("g1", 0), ("g2", 0.35), ("g3", 1.5)], 2.4),
    ("origem", 1.4, [("o1", 0), ("o2", 0.9), ("o3", 1.0), ("o4", 0.5), ("o5", 0.9)], 4.6),
    ("ps1", 3.6, [("p1a", 0), ("p1b", 0.7), ("p1c", 0.9), ("p1d0", 1.8), ("p1d1", 0.4), ("p1d2", 0.4),
                  ("p1d3", 0.4), ("p1d4", 0.4), ("p1e", 1.0)], 3.0),
    ("ps2", 3.6, [("p2a", 0), ("p2b", 0.5), ("p2c", 0.8), ("p2d", 0.5), ("p2e", 1.0)], 3.0),
    ("portateis", 1.6, [("pp1", 0), ("pp2", 0.5)], 2.6),
    ("ps3", 3.4, [("p3a", 0), ("p3b", 0.2), ("p3c", 1.2), ("p3d", 0.8), ("p3e", 0.8)], 2.8),
    ("ps4", 3.4, [("p4a", 0), ("p4b", 0.6), ("p4c", 1.0), ("p4d", 1.0), ("p4e", 0.6)], 2.8),
    ("ps5", 3.8, [("p5a", 0), ("p5b", 0.7), ("p5c", 0.8), ("p5d", 1.6), ("p5e", 1.0)], 3.0),
    ("final", 3.5, [("f1", 0), ("f2", 1.4), ("f3", 1.6)], 6.0),
]

cenas, falas = [], {}
t = 0.0
for cena, lead, linhas, tail in ROTEIRO:
    ini = t
    t += lead
    for i, (fid, gap) in enumerate(linhas):
        if i:
            t += gap
        falas[fid] = {"t": round(t, 3), "d": DUR[fid]}
        t += DUR[fid]
    t += tail
    cenas.append({"id": cena, "ini": round(ini, 3), "fim": round(t, 3)})
DURACAO = round(t, 3)
C = {c["id"]: c for c in cenas}
F = lambda k: falas[k]["t"]
FE = lambda k: falas[k]["t"] + falas[k]["d"]

# ---------------------------------------------------------------- momentos visuais (ev)
ev = {}
def E(nome, tempo):
    ev[nome] = round(tempo, 3)

# gancho
E("disco_cai", 0.3)
E("disco_pousa", 2.6)
for i, s in enumerate(["tri", "bola", "xis", "quad"]):
    E(f"simb_{s}", 3.0 + i * 0.32)
E("titulo", F("g3"))
# origem
o = C["origem"]["ini"]
E("chip", o + 0.6)
E("prototipo", F("o2") - 0.2)
E("cd_entra", F("o2") + 2.2)
E("ces", F("o3"))
E("dia_seguinte", F("o4"))
E("racha", F("o4") + 1.6)
E("explode", F("o5") - 0.15)
E("curiosidade", FE("o5") + 0.6)
# PS1
p = C["ps1"]["ini"]
E("ps1_monta", p + 0.2)
E("ps1_solido", p + 2.0)
E("ps1_titulo", p + 2.3)
E("ps1_tampa", F("p1b") - 0.1)
E("ps1_jogos", F("p1b") + 0.6)
E("ps1_palco", F("p1c"))
E("ps1_299", F("p1c") + 3.15)
E("ps1_saiu", FE("p1c") - 0.5)
E("ps1_controle", F("p1d0") - 0.3)
for k in range(1, 5):
    E(f"ps1_s{k}", F(f"p1d{k}") - 0.05)
E("ps1_cem", F("p1e"))
# PS2
p = C["ps2"]["ini"]
E("ps2_revela", p + 0.1)
E("ps2_titulo", p + 2.2)
E("ps2_bandeja", F("p2a") + 2.2)
E("ps2_casa", F("p2b"))
E("ps2_jogos", F("p2c") - 0.2)
E("ps2_brasil", F("p2d"))
E("ps2_linha", F("p2e"))
E("ps2_coroa", F("p2e") + 3.4)
# portáteis
p = C["portateis"]["ini"]
E("psp", p + 0.3)
E("vita", F("pp2") + 1.6)
# PS3
p = C["ps3"]["ini"]
E("ps3_revela", p + 0.1)
E("ps3_titulo", p + 2.0)
E("ps3_bluray", F("p3a") + 2.0)
E("ps3_599", F("p3b") + 0.9)
E("ps3_dificil", F("p3b") + 2.2)
E("ps3_psn", F("p3c"))
E("ps3_formatos", F("p3c") + 2.0)
E("ps3_jogos", F("p3d") - 0.2)
E("ps3_virada", F("p3e"))
# PS4
p = C["ps4"]["ini"]
E("ps4_revela", p + 0.1)
E("ps4_luz", p + 1.0)
E("ps4_titulo", p + 2.0)
E("ps4_399", F("p4b"))
E("ps4_usado", F("p4b") + 1.7)
E("ps4_share", F("p4b") + 3.4)
E("ps4_real", F("p4c") + 1.3)
E("ps4_meme", FE("p4c") - 0.6)
E("ps4_jogos", F("p4d") - 0.2)
E("ps4_conta", F("p4e"))
# PS5
p = C["ps5"]["ini"]
E("ps5_sobe", p + 0.2)
E("ps5_luz", p + 1.6)
E("ps5_titulo", p + 2.3)
E("ps5_ssd", F("p5b") - 0.1)
E("ps5_dualsense", F("p5b") + 2.0)
E("ps5_esgotado", F("p5c"))
E("ps5_slimpro", FE("p5c") + 0.2)
E("ps5_30anos", F("p5d") + 1.2)
E("ps5_cem", F("p5e") + 2.0)
# final
p = C["final"]["ini"]
E("fila", p + 0.1)
E("total", F("f1"))
E("proximo", F("f2"))
E("coracao", F("f3") - 0.4)
E("aviso", FE("f3") + 1.6)

# ---------------------------------------------------------------- efeitos sonoros
sfx = []
def S(nome, tempo):
    sfx.append([nome, round(tempo, 3)])

S("whoosh_lento", ev["disco_cai"])
S("disco", ev["disco_pousa"])
for s in ["tri", "bola", "xis", "quad"]:
    S("simbolo", ev[f"simb_{s}"])
S("impacto_grande", ev["titulo"])
S("brilho", ev["titulo"] + 0.1)
S("digital", ev["chip"])
S("pop", ev["prototipo"])
S("bandeja", ev["cd_entra"])
for k in range(5):
    S("flash_foto", ev["ces"] + 0.25 + k * 0.33)
S("carimbo", ev["dia_seguinte"])
S("racha", ev["racha"])
S("estilhaco", ev["explode"])
S("pop", ev["curiosidade"])
S("subida_curta", ev["ps1_monta"])
S("impacto", ev["ps1_solido"])
S("tampa", ev["ps1_tampa"])
S("spot", ev["ps1_palco"])
S("impacto_grande", ev["ps1_299"])
S("whoosh", ev["ps1_controle"])
for k in range(1, 5):
    S("botao", ev[f"ps1_s{k}"])
S("contador", ev["ps1_cem"] + 0.2)
S("ding", ev["ps1_cem"] + 1.9)
S("subida_curta", ev["ps2_revela"])
S("impacto", ev["ps2_titulo"] - 0.1)
S("bandeja", ev["ps2_bandeja"])
S("whoosh", ev["ps2_jogos"])
S("apito", ev["ps2_brasil"] + 0.1)
S("contador", ev["ps2_linha"] + 0.3)
S("impacto_grande", ev["ps2_coroa"])
S("brilho", ev["ps2_coroa"] + 0.1)
S("whoosh", ev["psp"])
S("pop", ev["psp"] + 1.0)
S("whoosh", ev["vita"] - 0.6)
S("pop", ev["vita"])
S("impacto", ev["ps3_titulo"] - 0.1)
S("bandeja", ev["ps3_bluray"])
S("impacto", ev["ps3_599"])
S("racha", ev["ps3_599"] + 0.5)
S("descida", ev["ps3_dificil"])
S("pop", ev["ps3_psn"])
S("pop", ev["ps3_formatos"])
S("whoosh", ev["ps3_jogos"])
S("subida_curta", ev["ps3_virada"] - 0.6)
S("contador", ev["ps3_virada"] + 0.4)
S("liga_luz", ev["ps4_luz"])
S("impacto", ev["ps4_titulo"] - 0.1)
S("pop", ev["ps4_399"])
S("whoosh", ev["ps4_usado"])
S("clique", ev["ps4_share"])
S("pop", ev["ps4_real"])
S("carimbo", ev["ps4_meme"])
S("whoosh", ev["ps4_jogos"])
S("contador", ev["ps4_conta"] + 0.1)
S("subida", ev["ps5_sobe"] - 0.2)
S("liga_luz", ev["ps5_luz"])
S("impacto_grande", ev["ps5_titulo"] - 0.1)
S("whoosh", ev["ps5_ssd"])
S("haptico", ev["ps5_dualsense"] + 0.4)
for k in range(3):
    S("carimbo", ev["ps5_esgotado"] + k * 0.38)
S("pop", ev["ps5_slimpro"])
S("brilho", ev["ps5_30anos"])
S("contador", ev["ps5_cem"] - 1.6)
S("ding", ev["ps5_cem"] + 0.2)
S("whoosh_lento", ev["fila"])
S("contador", ev["total"] + 0.4)
S("spot", ev["proximo"] + 0.8)
S("brilho", ev["coracao"] + 1.2)
# transições entre cenas (os 4 símbolos atravessam a tela)
TRANS = [c["ini"] for c in cenas[1:]]
for tt in TRANS:
    S("whoosh_simbolos", tt - 0.45)

# ---------------------------------------------------------------- música
musica = [
    {"secao": "abertura", "ini": 0.0, "fim": C["gancho"]["fim"], "tipo": "abertura"},
    {"secao": "origem", "ini": C["origem"]["ini"], "fim": F("o4"), "tipo": "projeto", "bpm": 100},
    {"secao": "ruptura", "ini": F("o4"), "fim": C["origem"]["fim"], "tipo": "tensao"},
    {"secao": "ps1", "ini": C["ps1"]["ini"], "fim": C["ps1"]["fim"], "tipo": "anos90", "bpm": 126},
    {"secao": "ps2", "ini": C["ps2"]["ini"], "fim": C["ps2"]["fim"], "tipo": "trance", "bpm": 134},
    {"secao": "portateis", "ini": C["portateis"]["ini"], "fim": C["portateis"]["fim"], "tipo": "chip", "bpm": 120},
    {"secao": "ps3_inicio", "ini": C["ps3"]["ini"], "fim": F("p3c"), "tipo": "epico_menor", "bpm": 92},
    {"secao": "ps3_virada", "ini": F("p3c"), "fim": C["ps3"]["fim"], "tipo": "epico", "bpm": 92},
    {"secao": "ps4", "ini": C["ps4"]["ini"], "fim": C["ps4"]["fim"], "tipo": "moderno", "bpm": 110},
    {"secao": "ps5", "ini": C["ps5"]["ini"], "fim": C["ps5"]["fim"], "tipo": "cinematico", "bpm": 100},
    {"secao": "final", "ini": C["final"]["ini"], "fim": DURACAO, "tipo": "emocao", "bpm": 84},
]

out = {
    "_obs": "Gerado por montar_timeline.py (não edite à mão). Mesma linha do tempo para o vídeo e para o som.",
    "fps": 30, "largura": 1920, "altura": 1080, "duracao": DURACAO,
    "cenas": cenas, "falas": falas, "ev": ev, "transicoes": TRANS, "sfx": sfx, "musica": musica,
}
(AQUI / "timeline.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
m, s = divmod(DURACAO, 60)
print(f"duração: {DURACAO:.1f}s ({int(m)}:{s:04.1f})")
for c in cenas:
    print(f"  {c['id']:<10} {c['ini']:7.2f} -> {c['fim']:7.2f}  ({c['fim'] - c['ini']:.1f}s)")
