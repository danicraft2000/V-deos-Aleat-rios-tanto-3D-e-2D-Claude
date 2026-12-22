"""18 · HORA CERTA: um relógio de sol em que a sombra da marca percorre as horas."""
from nucleo.base import *
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'HORA CERTA'


def montar():
    c = Cena(5.0, 18)
    c.mundo_degrade([(-1, (.02, .02, .02)), (0, (1.15, .52, .20)), (.045, (.66, .36, .23)), (.12, (.24, .25, .30)), (.35, (.12, .21, .30)), (1, (.06, .14, .22))], .5,
                    nuvens=.8, cor_nuvem=(1.15, .60, .36))
    calc = mt.pedra('calcario', (.70, .58, .43, 1), (.54, .42, .29, 1), 1.0, .70, .45)
    esc = mt.pedra('piso', (.20, .17, .145, 1), (.10, .085, .075, 1), .8, .8, .7, plana=True)
    lat = mt.latao(.20)
    plano(c, 500, esc, -.42)
    torno(c, [(0, 0), (3.55, 0), (3.60, -.02), (3.64, -.08), (3.64, -.26), (3.70, -.32), (3.95, -.34), (3.98, -.42)], calc, 160, nome='mostrador', suaviza=4, graus=25)
    for r0 in (3.34, 2.22):                                             # filetes de latão
        torno(c, [(r0, .004), (r0 + .012, .012), (r0 + .028, .012), (r0 + .040, .004)], lat, 160, nome='filete', suaviza=0)
    for i in range(6, 19):
        a = math.radians((i - 12) * 12.6)
        dx, dy = math.sin(a), -math.cos(a)
        r, _, _ = texto3d(c, FB, str(i), lat, .34, .05, .008, deitado=True, seg=2)
        r.location = (dx * 2.93, dy * 2.93, .012)
        r.rotation_euler = (-math.pi / 2, 0, a)
        r.rotation_mode = 'XYZ'
        for k, (rr, l) in enumerate(((2.42, .24), *(((2.36, .10),) if i < 18 else ()))):
            aa = a + (math.radians(6.3) if k else 0)
            o = caixa(c, (.035 if not k else .022, l, .02), lat, .005, 1, (math.sin(aa) * rr, -math.cos(aa) * rr, .002))
            o.rotation_euler = (0, 0, aa)
    t = Titulo(c, PROGRAMA, mt.metal('bronze', (.55, .31, .15, 1), .30, .14, .2, mancha=(.16, .085, .045, 1)), calc, mt.esmalte('petroleo', cor('#0F3440'), .30), chanfro=.026)
    s = Centelha(c, .185, 62, (1, .76, .48))
    arco = [(i * .1, (-7.2 * math.cos(math.pi * suave(i / 27) * .93), 3.4, .7 + 4.6 * math.sin(math.pi * suave(i / 27) * .93))) for i in range(0, 27, 3)]
    s.animar(voo([*arco[:-1], (2.75, (3.6, 2.4, 3.3))], t.pouso(.185), 3.45, .7))
    s.intensidade(lambda t: mix(34, 1, passo(t, 2.0, 3.3)) + lampejo(t, 3.45, 1.6))
    c.forca_mundo(lambda t: .30 + .34 * math.sin(math.pi * limita(t / 3.6)) + .42 * passo(t, 2.6, 4.0))
    c.area((-4, -6, 4), (0, 0, .5), 75, 4, (1, .84, .68))

    def cam(t):
        k = passo(t, .0, 3.7)
        return dict(pos=caminho([(0, (-1.9, -7.4, 4.9)), (3.7, (.0, -7.3, 1.66)), (5, (0, -6.9, 1.52))], t),
                    alvo=vmix((-.2, -.75, 0), (0, -.2, .84), k), foco=vmix((-.3, -1.9, 0), (0, -.2, .7), k), lente=46, f=mix(5, 6, k), giro=mix(4, 0, k))
    c.camera(cam, .08)
    c.calmos = [(3.9, 5)]
    c.pos.update(bloom=.06, risco=.03, raios=.05)

    return c
