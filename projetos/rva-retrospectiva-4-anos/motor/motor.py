"""Motor de motion graphics 3D da RVA: ModernGL (GLSL) com reflexo, DOF, motion blur, bloom e tipografia.

O mundo usa Z para cima; as peças olham para -Y. Textos e formas de tela usam o espaço 1920x1080.
"""
import functools, json, math, os, pathlib
import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from curvas import *

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SH = RAIZ / "shaders"
FONTES = {"preta": "Jost-Black", "bold": "Jost-Bold", "media": "Jost-Medium", "leve": "Jost-Light", "italica": "Jost-BlackItalic", "osd": "VT323", "mao": "Caveat-Bold"}


# ------------------------------------------------------------------ matrizes (linha-maior; transpostas no envio)
def T(x=0, y=0, z=0):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


def S(x, y=None, z=None):
    return np.diag([x, x if y is None else y, x if z is None else z, 1.0])


def R(eixo, graus):
    a = math.radians(graus); c, s = math.cos(a), math.sin(a); m = np.eye(4)
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[eixo]
    m[i, i] = m[j, j] = c; m[i, j] = -s; m[j, i] = s
    return m


def olhar(olho, alvo, giro=0):
    olho, alvo = np.asarray(olho, float), np.asarray(alvo, float)
    d = alvo - olho; d /= np.linalg.norm(d)
    l = np.cross(d, (0, 0, 1.0)); n = np.linalg.norm(l)
    l = l / n if n > 1e-5 else np.array([1.0, 0, 0])
    c = np.cross(l, d); a = math.radians(giro)
    l, c = l * math.cos(a) + c * math.sin(a), c * math.cos(a) - l * math.sin(a)
    m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = l, c, -d
    m[:3, 3] = -m[:3, :3] @ olho
    return m, l, c, d


def persp(fov, asp, n, f):
    t = 1 / math.tan(math.radians(fov) / 2); m = np.zeros((4, 4))
    m[0, 0], m[1, 1], m[2, 2], m[2, 3], m[3, 2] = t / asp, t, (f + n) / (n - f), 2 * f * n / (n - f), -1
    return m


class Motor:
    def __init__(s, W=1920, H=1080, escala=1.0, msaa=4, qualidade=1):
        s.ctx = moderngl.create_standalone_context(**({"backend": "egl"} if os.name != "nt" else {}))
        c = s.ctx
        s.W, s.H, s.w, s.h = W, H, round(W * escala / 2) * 2, round(H * escala / 2) * 2
        s.prog = {}
        comum = (SH / "comum.glsl").read_text()
        for nome, vert in [("malha",) * 2, ("tela",) * 2, ("chao",) * 2, ("poeira",) * 2, ("pontos",) * 2, ("feixe",) * 2, ("letra",) * 2, ("halo", "tela")] + [(x, "cheio") for x in ("fundo", "movimento", "foco", "reduz", "amplia", "risco", "final")]:
            s.prog[nome] = c.program(vertex_shader="#version 330\n" + (SH / f"{vert}.vert").read_text(), fragment_shader="#version 330\n" + comum + (SH / f"{nome}.frag").read_text())
        s.prog["forma"] = c.program(vertex_shader="#version 330\n" + (SH / "letra.vert").read_text(), fragment_shader="#version 330\n" + comum + (SH / "forma.frag").read_text())
        q = c.buffer(np.array([[-.5, -.5], [.5, -.5], [-.5, .5], [.5, .5]], "f4"))
        s.quad = {n: c.vertex_array(p, [(q, "2f", "in_pos")]) for n, p in s.prog.items() if n not in ("malha", "poeira", "pontos")}
        nx, ny = 28, 14
        g = np.array([[x / nx - .5, y / ny - .5] for y in range(ny + 1) for x in range(nx + 1)], "f4")
        ix = np.array([[a, a + 1, a + nx + 1, a + 1, a + nx + 2, a + nx + 1] for y in range(ny) for x in range(nx) for a in [y * (nx + 1) + x]], "i4")
        s.grade = c.vertex_array(s.prog["tela"], [(c.buffer(g), "2f", "in_pos")], c.buffer(ix))
        inst = c.buffer(np.random.default_rng(7).random((900, 4)).astype("f4"))
        s.poeira_va = c.vertex_array(s.prog["poeira"], [(q, "2f", "in_pos"), (inst, "4f/i", "in_s")])
        s.b_pontos = c.buffer(reserve=4000 * 28)
        s.pontos_va = c.vertex_array(s.prog["pontos"], [(q, "2f", "in_pos"), (s.b_pontos, "4f 3f/i", "in_p", "in_c")])
        hdr = lambda w, h, n=4: c.texture((w, h), n, dtype="f2")
        w, h = s.w, s.h
        s.zres = c.depth_texture((w, h)); s.zres.compare_func = ""
        s.res = c.framebuffer([hdr(w, h)], s.zres)
        s.ms = c.framebuffer([c.renderbuffer((w, h), 4, samples=msaa, dtype="f2")], c.depth_renderbuffer((w, h), samples=msaa)) if msaa else s.res
        s.refl = c.framebuffer([hdr(w // 2, h // 2)], c.depth_renderbuffer((w // 2, h // 2)))
        s.refl.color_attachments[0].filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        s.mov = c.framebuffer([hdr(w, h)])
        s.dof = c.framebuffer([hdr(w // 2, h // 2)])
        s.flor = [c.framebuffer([hdr(max(w >> k, 4), max(h >> k, 4))]) for k in range(2, 8)]
        s.risco = c.framebuffer([hdr(w // 8, h // 8)])
        for f in [s.refl, s.mov, s.dof, s.res, s.risco, *s.flor]:
            f.color_attachments[0].repeat_x = f.color_attachments[0].repeat_y = False
        s.saida = c.framebuffer([c.texture((W, H), 3)])
        s.branco = c.texture((2, 2), 3, b"\xff" * 12)
        s.preto = c.texture((2, 2), 3, b"\0" * 12)
        s.malhas, s.vid, s.img, s.glifos = {}, {}, {}, {}
        s.indice = json.loads((RAIZ / "cache/trechos/indice.json").read_text())
        s.vp_ant = None

    # -------------------------------------------------------------- recursos
    def malha(s, nome):
        if nome not in s.malhas:
            z = np.load(RAIZ / "cache/malhas" / f"{nome}.npz")
            p = s.prog["malha"]
            s.malhas[nome] = [(k[3:], s.ctx.vertex_array(p, [(s.ctx.buffer(z[k].tobytes()), "3f 3f 2f 3f 4f 1f", "in_pos", "in_nor", "in_uv", "in_cor", "in_mat", "in_ao")]), z["o" + k[:2]]) for k in z.files if "|" in k]
        return s.malhas[nome]

    def _tex(s, arr, canais=3):
        h, w = arr.shape[:2]
        t = s.ctx.texture((w, h), canais, np.ascontiguousarray(arr).tobytes(), alignment=1)
        t.build_mipmaps(); t.anisotropy = 4.0; t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        t.repeat_x = t.repeat_y = False
        return t

    def video(s, nome, t, vel=1.0, ini=0.0, laco=True):
        """Quadro do trecho no instante t (s). Vai e volta suavemente quando acaba."""
        n = s.indice[nome][0]
        f = int(round((ini + max(t, 0) * vel) * 30))
        f = min(f, n - 1) if not laco else (f % (2 * n - 2) if n > 1 else 0)
        f = 2 * n - 2 - f if f >= n else f
        ch = s.vid.get(nome)
        if ch is None:
            a = np.load(RAIZ / "cache/trechos" / f"{nome}.npy", mmap_mode="r")
            tx = s._tex(np.asarray(a[f])); tx.swizzle = "BGR1"
            s.vid[nome] = ch = [a, tx, f]
        elif ch[2] != f:
            ch[1].write(np.ascontiguousarray(ch[0][f]).tobytes(), alignment=1); ch[1].build_mipmaps(); ch[2] = f
        return ch[1]

    def cor_media(s, nome):
        """Cor média (linear) do quadro atual do vídeo, para iluminar a cena com a tela."""
        ch = s.vid[nome]
        m = ch[0][ch[2]][::24, ::24].reshape(-1, 3).mean(0)[::-1] / 255
        return (m ** 2.2).astype(float)

    def imagem(s, cam):
        if cam not in s.img:
            s.img[cam] = s._tex(np.asarray(Image.open(RAIZ / cam).convert("RGB")))
        return s.img[cam]

    def thumb(s, i):
        return s.imagem(f"fontes/thumbs/{i}.jpg")

    @functools.lru_cache(maxsize=None)
    def fonte(s, f, px):
        return ImageFont.truetype(str(RAIZ / "fontes/tipografia" / f"{FONTES[f]}.ttf"), px)

    def glifo(s, f, ch):
        k = (f, ch)
        if k not in s.glifos:
            px, m = 300, 40
            ft = s.fonte(f, px); x0, y0, x1, y1 = ft.getbbox(ch, anchor="ls")
            w, h = max(x1 - x0, 1) + 2 * m, max(y1 - y0, 1) + 2 * m
            im = Image.new("L", (w, h)); ImageDraw.Draw(im).text((m - x0, m - y0), ch, 255, ft, anchor="ls")
            s.glifos[k] = (s._tex(np.asarray(im), 1), (x0 - m) / px, -(y1 + m) / px, w / px, h / px)
        return s.glifos[k]

    @functools.lru_cache(maxsize=4096)
    def medir(s, f, txt, esp=0.0):
        """Posições x de cada letra e largura total, em unidades de corpo."""
        ft = s.fonte(f, 300)
        xs = [ft.getlength(txt[:i + 1]) / 300 - ft.getlength(txt[i]) / 300 + i * esp for i in range(len(txt))]
        return xs, (ft.getlength(txt) / 300 + max(len(txt) - 1, 0) * esp if txt else 0)

    @functools.lru_cache(maxsize=16)
    def pontos(s, txt, n, larg=6.8, fonte="preta"):
        """n posições (x, z) distribuídas por igual dentro do texto, em ordem embaralhada."""
        ft = s.fonte(fonte, 300); x0, y0, x1, y1 = ft.getbbox(txt, anchor="ls")
        im = Image.new("L", (x1 - x0, y1 - y0)); ImageDraw.Draw(im).text((-x0, -y0), txt, 255, ft, anchor="ls")
        a = np.asarray(im) > 128; h, w = a.shape; ini, fim = 4.0, 60.0
        def malha(p):
            r = [(x + (p / 2 if j % 2 else 0), y) for j, y in enumerate(np.arange(p / 2, h, p * .866)) for x in np.arange(p / 2, w, p)]
            return [(x, y) for x, y in r if x < w and a[int(y), int(x)]]
        for _ in range(24):
            m = (ini + fim) / 2
            ini, fim = (m, fim) if len(malha(m)) >= n else (ini, m)
        r = np.array(malha(ini)); g = np.random.default_rng(4); r = r[g.permutation(len(r))[:n]]
        return np.stack([(r[:, 0] / w - .5) * larg, (.5 - r[:, 1] / h) * larg * h / w], 1)

    # -------------------------------------------------------------- quadro
    def quadro(s, t):
        return Quadro(s, t)

    def _u(s, p, **k):
        for n, v in k.items():
            if n in p:
                u = p[n]
                if isinstance(v, np.ndarray) and v.ndim == 2 and v.shape == (4, 4):
                    u.write(v.T.astype("f4").tobytes())
                elif isinstance(v, np.ndarray) and v.ndim == 2:
                    u.write(v.astype("f4").tobytes())
                else:
                    u.value = tuple(map(float, v)) if hasattr(v, "__len__") else v

    def cheio(s, nome, alvo, tex, **k):
        p = s.prog[nome]; alvo.use()
        for i, (n, tx) in enumerate(tex.items()):
            tx.use(i); s._u(p, **{n: i})
        s._u(p, **k); s.quad[nome].render(moderngl.TRIANGLE_STRIP)


class Quadro:
    """Acumula o que aparece em um quadro; render() desenha e devolve RGB."""

    def __init__(q, m, t):
        q.tl = t
        q.m, q.t, q.opacos, q.transp, q.adit, q.frente, q.luzes = m, t, [], [], [], [], []
        q.f = dict(modo=0, corA=(.02, .03, .07), corB=(.004, .005, .012), corC=(.05, .1, .25), forca=1.0)
        q.est = dict(ceu=(.10, .13, .22), solo=(.012, .012, .02), caixaA=(1.0, .95, .88), caixaB=(.55, .7, 1.0))
        q.nev, q.cnev = 0.0, (.004, .005, .012)
        q.ch = None
        q.p = dict(grao=.028, vinheta=.55, aberra=.0022, bloom=.42, exposicao=1.0, satura=1.08, fade=0.0, corFade=(0, 0, 0), clarao=0.0, corClarao=(1, 1, 1), vhs=0.0, anamorf=.3, sombra=(.94, .98, 1.08), luz=(1.03, 1.0, .96))
        q.abertura, q.foco, q.obt, q.extra, q.cam = .010, None, .5, (0, 0), None

    def camera(q, olho, alvo, fov=38, giro=0, foco=None, abertura=None, mao=.012):
        t = q.t
        olho = np.asarray(olho, float) + mao * np.array([tremido(t, 1), tremido(t, 2) * .5, tremido(t, 3)])
        alvo = np.asarray(alvo, float) + mao * np.array([tremido(t, 4), 0, tremido(t, 5)])
        q.olho, q.alvo = olho, alvo
        q.V, q.lado, q.cima, q.dir = olhar(olho, alvo, giro + mao * 14 * tremido(t, 6))
        q.P = persp(fov, q.m.w / q.m.h, .05, 120)
        q.VP = q.P @ q.V
        q.foco = foco if foco is not None else float(np.linalg.norm(alvo - olho))
        if abertura is not None:
            q.abertura = abertura

    def fundo(q, modo=0, **k): q.f.update(modo=modo, **k)
    def estudio(q, **k): q.est.update(k)
    def neblina(q, d, cor): q.nev, q.cnev = d, cor
    def pos(q, **k): q.p.update(k)
    def luz(q, pos, cor, forca=1.0): q.luzes.append((np.asarray(pos, float), np.asarray(cor, float) * forca))

    def chao(q, z=0.0, cor=(.008, .009, .014), rugoso=.35, reflexo=.8, grade=0.0, corGrade=(.1, .3, .8), ondas=0.0):
        q.ch = dict(z0=z, cor=cor, rugoso=rugoso, reflexo=reflexo, grade=grade, corGrade=corGrade, ondas=ondas)

    def objeto(q, nome, M=None, pecas=None, so=None, tinta=None, metal=-1.0, rugoso=-1.0, emissao=(0, 0, 0), brilho=1.0, k_tinta=1.0):
        """Malha 3D. pecas: {nome: matriz local} aplicada em torno da origem de cada peça; None esconde."""
        M = np.eye(4) if M is None else M
        for n, va, o in q.m.malha(nome):
            if so and n not in so:
                continue
            L = np.eye(4)
            if pecas and n in pecas:
                if pecas[n] is None:
                    continue
                L = T(*o) @ pecas[n] @ T(*-o)
            em = emissao(n) if callable(emissao) else emissao
            ti = tinta(n) if callable(tinta) else tinta

            def d(vp, olho, va=va, Mt=M @ L, em=em, ti=ti):
                q.m._u(q.m.prog["malha"], VP=vp, M=Mt, olho=olho, tinta=ti or (1, 1, 1), usaTinta=k_tinta if ti else 0.0, metal=float(metal), rugoso=float(rugoso), emissao=em, alfa=1.0, brilho=brilho)
                va.render()
            q.opacos.append(d)

    def tela(q, tex, M=None, tam=(1.6, .9), modo=0, brilho=1.0, alfa=1.0, raio=.02, curva=0.0, bojo=0.0, chiado=0.0, ligar=1.0, borda=0.0, satura=1.0, dissolve=0.0, tinta=(1, 1, 1), janela=(0, 0, 1, 1), tex2=None, mistura=0.0, res=(640, 480), semente=0.0, encaixar=None):
        """Tela de vídeo/foto no espaço 3D. encaixar: 'cobre' recorta para a proporção da tela, sem esticar."""
        if alfa <= .003:
            return
        M = np.eye(4) if M is None else M
        if encaixar == "cobre":
            a, b = tex.width / tex.height, tam[0] / tam[1]
            fx, fy = (b / a, 1) if a > b else (1, a / b)
            janela = (janela[0] + janela[2] * (1 - fx) / 2, janela[1] + janela[3] * (1 - fy) / 2, janela[2] * fx, janela[3] * fy)
        m = q.m

        def d(vp, olho):
            tex.use(0); (tex2 or tex).use(1)
            m._u(m.prog["tela"], VP=vp, M=M, olho=olho, T=0, T2=1, tam=tam, res=res, janela=janela, t=q.t, alfa=alfa, brilho=brilho, raio=raio, chiado=chiado, ligar=ligar, mistura=mistura, borda=borda, satura=satura, dissolve=dissolve, semente=semente, modo=modo, curva=curva, bojo=bojo, tinta=tinta, caixaA=q.est["caixaA"], neblina=q.nev, corNeblina=q.cnev)
            m.grade.render()
        q.transp.append((M[:3, 3], d))

    def halo(q, M, tam, cor, brilho=.3, alfa=1.0):
        m = q.m
        def d(vp, olho):
            m._u(m.prog["halo"], VP=vp, M=M, tam=tam, tinta=cor, brilho=brilho, alfa=alfa, curva=0.0, bojo=0.0)
            m.quad["halo"].render(moderngl.TRIANGLE_STRIP)
        q.adit.append(d)

    def feixe(q, a, b, r0, r1, cor, forca=.3):
        m = q.m
        def d(vp, olho):
            m._u(m.prog["feixe"], VP=vp, olho=olho, a=a, b=b, r0=float(r0), r1=float(r1), cor=cor, forca=forca, t=q.t)
            m.quad["feixe"].render(moderngl.TRIANGLE_STRIP)
        q.adit.append(d)

    def poeira(q, cor=(.6, .7, 1.0), forca=.5, tam=.012, volume=(9, 9, 5), vento=(.05, .02, .03), arco=0.0, n=600):
        m = q.m
        def d(vp, olho):
            m._u(m.prog["poeira"], VP=vp, olho=q.olho, dir=q.dir, cima=q.cima, lado=q.lado, volume=volume, vento=vento, t=q.t, tam=tam, cor=cor, forca=forca, arco=arco)
            m.poeira_va.render(moderngl.TRIANGLE_STRIP, instances=n)
        q.adit.append(d)

    def pontos(q, pos, cor, tam):
        """Pontos de luz em posições livres (até 4000)."""
        if not len(pos):
            return
        m = q.m; a = np.concatenate([np.asarray(pos, "f4"), np.asarray(tam, "f4").reshape(-1, 1), np.asarray(cor, "f4")], 1)
        def d(vp, olho):
            m.b_pontos.write(a.tobytes()); m._u(m.prog["pontos"], VP=vp, cima=q.cima, lado=q.lado)
            m.pontos_va.render(moderngl.TRIANGLE_STRIP, instances=len(a))
        q.adit.append(d)

    # ---------------------------------------------------------- texto no mundo
    def letreiro(q, txt, M=None, alt=.5, fonte="preta", cor=(1, 1, 1), brilho=1.0, alfa=1.0, esp=0.0, arco=0.0, arcoX=0.0, arcoL=.12, macio=0.0, contorno=0.0, letra=None):
        """Texto 3D centrado em M (altura do corpo em unidades). letra(i, n) -> (matriz, alfa) anima cada uma."""
        M = np.eye(4) if M is None else M
        m = q.m; xs, larg = m.medir(fonte, txt, esp)
        for i, ch in enumerate(txt):
            if ch == " ":
                continue
            tx, gx, gy, gw, gh = m.glifo(fonte, ch)
            L, al = letra(i, len(txt)) if letra else (np.eye(4), 1.0)
            if al * alfa <= .004:
                continue
            Mt = M @ S(alt) @ T(xs[i] - larg / 2 + gx + gw / 2, 0, gy + gh / 2 - .35) @ L @ S(gw, 1, gh)

            def d(vp, olho, tx=tx, Mt=Mt, al=al, i=i, gw=gw):
                tx.use(0)
                m._u(m.prog["letra"], VP=vp, M=Mt, T=0, cor=(*cor, alfa * al), cor2=(*cor, alfa * al), macio=macio, corte=2.0, arco=arco, arcoX=arcoX + (xs[i] + gx) / max(larg, .01) * arcoL, arcoL=arcoL * gw / max(larg, .01), linear=brilho, contorno=contorno, px=(1 / tx.width, 1 / tx.height))
                m.quad["letra"].render(moderngl.TRIANGLE_STRIP)
            q.transp.append((Mt[:3, 3], d))

    # ---------------------------------------------------------- texto e formas de tela (1920x1080, y para baixo)
    def _orto(q):
        m = np.eye(4); m[0, 0], m[1, 1], m[1, 2], m[2, 2] = 2 / 1920, 0, -2 / 1080, 0
        m[0, 3], m[1, 3] = -1, 1
        return m

    def forma(q, x, y, w, h, cor=(1, 1, 1, 1), raio=0, traco=0, cor2=None, giro=0, eixo=0):
        m, k = q.m, q.m.H / 1080
        if max(cor[3], (cor2 or cor)[3]) <= .003 or w <= 0 or h <= 0:
            return
        def d():
            m._u(m.prog["forma"], VP=q._orto(), M=T(x, 0, y) @ R("y", giro) @ S(w, 1, -h), cor=cor, cor2=cor2 or cor, tam=(w * k, h * k), raio=raio * k, traco=traco * k, eixo=float(eixo))
            m.quad["forma"].render(moderngl.TRIANGLE_STRIP)
        q.frente.append(d)

    def titulo(q, txt, x, y, corpo, ini=0.0, fim=1e9, modo="sobe", fonte="preta", cor=(1, 1, 1), cor2=None, esp=0.0, alinha="c", alfa=1.0, sombra=.55, arco=0.0, arcoX=0.0, arcoL=.5, passo=.028, dur=.55, contorno=0.0, sai="corta", giro=0):
        """Tipografia cinética. modo: sobe, mola, abre, digita, gira, foco, bate. (x, y) = linha de base."""
        t = q.tl
        if t < ini or t > fim:
            return
        m = q.m; xs, larg = m.medir(fonte, txt, esp)
        x0 = x - {"c": larg / 2, "e": 0, "d": larg}[alinha] * corpo
        if alinha == "c":
            cx = x
        else:
            cx = x0 + larg * corpo / 2
        n = len(txt)
        for i, ch in enumerate(txt):
            if ch == " ":
                continue
            tx, gx, gy, gw, gh = m.glifo(fonte, ch)
            d = t - ini - i * passo
            if d < 0:
                continue
            k, dx, dy, ex, ey, al, corte, mac = lim(d / dur), 0, 0, 1, 1, alfa, 2.0, 0.0
            if modo == "sobe":
                dy = (1 - chega(k)) * corpo * .95; corte = 1.0; al *= lim(k * 5)
            elif modo == "mola":
                ex = ey = max(mola(d, 2.4, .45), 0); al *= lim(k * 4)
            elif modo == "abre":
                e = chega(lim((t - ini) / (dur * 2.2))); dx = (xs[i] + gx + gw / 2 - larg / 2) * corpo * .5 * (e - 1) * -.7; al *= lim((t - ini) / dur - i * .02); mac = (1 - e) * 4
            elif modo == "digita":
                al *= 1.0 if d > 0 else 0
            elif modo == "gira":
                ey = math.sin(chega(k) * math.pi / 2); al *= lim(k * 3); dy = (1 - ey) * corpo * -.3
            elif modo == "foco":
                e = suave(k); mac = (1 - e) * 5; al *= e; ex = ey = 1 + (1 - e) * .25
            elif modo == "bate":
                e = chega(lim((t - ini) / .32)); ex = ey = 1; z = 1 + (1 - e) * 1.6; dx = (xs[i] + gx + gw / 2 - larg / 2) * corpo * (z - 1); ex = ey = z; al *= lim((t - ini) / .12)
            if fim < 1e8:
                f = faixa(t, fim - .38 + min(i * .008, .1), fim)
                if sai == "corta":
                    dy -= parte(f) * corpo * .8; al *= 1 - f
                elif sai == "some":
                    al *= 1 - f
                elif sai == "zoom":
                    z = 1 + parte(f) * 1.5; dx += (xs[i] + gx + gw / 2 - larg / 2) * corpo * (z - 1); ex *= z; ey *= z; al *= 1 - f
            gxx, gyy = x0 + (xs[i] + gx + gw / 2) * corpo + dx, y - (gy + gh / 2) * corpo + dy
            clip = 2.0
            if modo == "sobe" and k < 1:                       # máscara na linha de base
                topo = gyy - gh * corpo / 2; clip = (y + corpo * .24 - topo) / (gh * corpo)
            if giro:
                a = math.radians(giro); rx, ry = gxx - cx, gyy - y
                gxx, gyy = cx + rx * math.cos(a) - ry * math.sin(a), y + rx * math.sin(a) + ry * math.cos(a)
            c2 = cor2 or cor

            def dd(tx=tx, gxx=gxx, gyy=gyy, ex=ex, ey=ey, al=al, clip=clip, mac=mac, i=i, gw=gw, gh=gh):
                p = m.prog["letra"]; tx.use(0)
                Mt = lambda ox, oy, f: T(gxx + ox, 0, gyy + oy) @ R("y", giro) @ S(gw * corpo * ex * f, 1, -gh * corpo * ey * f)
                b = dict(VP=q._orto(), T=0, linear=0.0, contorno=0.0, px=(1 / tx.width, 1 / tx.height))
                if sombra:
                    m._u(p, M=Mt(0, corpo * .035, 1.0), cor=(0, 0, 0, al * sombra), cor2=(0, 0, 0, al * sombra), macio=4.6, corte=clip, arco=0.0, **b)
                    m.quad["letra"].render(moderngl.TRIANGLE_STRIP)
                b["contorno"] = contorno
                m._u(p, M=Mt(0, 0, 1.0), cor=(*cor, al), cor2=(*c2, al), macio=mac, corte=clip, arco=arco, arcoX=arcoX + (xs[i] + gx) / larg * arcoL, arcoL=arcoL * gw / larg, **b)
                m.quad["letra"].render(moderngl.TRIANGLE_STRIP)
            q.frente.append(dd)

    # ---------------------------------------------------------- execução
    def _mundo(q, vp, olho, refl=False):
        m, c = q.m, q.m.ctx
        c.disable(moderngl.DEPTH_TEST); c.disable(moderngl.BLEND)
        m._u(m.prog["fundo"], iVP=np.linalg.inv(vp), olho=olho, t=q.t, **q.f); m.quad["fundo"].render(moderngl.TRIANGLE_STRIP)
        c.enable(moderngl.DEPTH_TEST)
        L = (q.luzes + [(np.zeros(3), np.zeros(3))] * 6)[:6]
        m._u(m.prog["malha"], neblina=q.nev, corNeblina=q.cnev, nL=min(len(q.luzes), 6), Lp=np.array([a for a, _ in L]), Lc=np.array([b for _, b in L]), **q.est)
        for d in q.opacos:
            d(vp, olho)
        c.enable(moderngl.BLEND); c.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA, moderngl.ONE, moderngl.ONE
        if q.ch and not refl:
            m.refl.color_attachments[0].use(0)
            m._u(m.prog["chao"], VP=vp, centro=tuple(q.olho), lado=130.0, T=0, tela=(m.w, m.h), olho=olho, neblina=q.nev, corNeblina=q.cnev, t=q.t, **q.ch)
            m.quad["chao"].render(moderngl.TRIANGLE_STRIP)
        for _, d in sorted(q.transp, key=lambda i: -np.dot(i[0] - q.olho, q.dir)):
            d(vp, olho)
        m.ms.depth_mask = m.refl.depth_mask = False
        c.blend_func = moderngl.ONE, moderngl.ONE
        for d in q.adit:
            d(vp, olho)
        m.ms.depth_mask = m.refl.depth_mask = True

    def render(q):
        m, c = q.m, q.m.ctx
        if q.ch:
            z = q.ch["z0"]; E = T(0, 0, 2 * z) @ S(1, 1, -1)
            m.refl.use(); m.refl.clear(depth=1.0)
            o = q.olho.copy(); o[2] = 2 * z - o[2]
            q._mundo(q.VP @ E, o, True)
            m.refl.color_attachments[0].build_mipmaps()
        m.ms.use(); m.ms.clear(depth=1.0)
        q._mundo(q.VP, q.olho)
        if m.ms is not m.res:
            c.copy_framebuffer(m.res, m.ms)
        c.disable(moderngl.DEPTH_TEST); c.disable(moderngl.BLEND)
        cor, iVP = m.res.color_attachments[0], np.linalg.inv(q.VP)
        vpa = m.vp_ant if m.vp_ant is not None and q.obt > 0 else q.VP
        m.cheio("movimento", m.mov, dict(T=cor, Z=m.zres), iVP=iVP, VPa=vpa, obturador=q.obt, extra=q.extra)
        m.vp_ant = q.VP
        a = m.mov.color_attachments[0]
        m.cheio("foco", m.dof, dict(T=a, Z=m.zres), perto=.05, longe=120.0, foco=float(q.foco), abertura=q.abertura, aspecto=m.w / m.h)
        ant = m.dof.color_attachments[0]
        for i, f in enumerate(m.flor):
            m.cheio("reduz", f, dict(T=ant), px=(1 / ant.width, 1 / ant.height), limiar=1.0 if i == 0 else 0.0); ant = f.color_attachments[0]
        m.cheio("risco", m.risco, dict(T=m.flor[1].color_attachments[0]), passo=.0085)
        c.enable(moderngl.BLEND); c.blend_func = moderngl.ONE, moderngl.ONE
        for f, g in zip(m.flor[-2::-1], m.flor[:0:-1]):
            tx = g.color_attachments[0]; m.cheio("amplia", f, dict(T=tx), px=(1 / tx.width, 1 / tx.height), peso=.85)
        c.disable(moderngl.BLEND)
        m.cheio("final", m.saida, dict(T=a, B=m.flor[0].color_attachments[0], D=m.dof.color_attachments[0], F=m.risco.color_attachments[0]), res=(1920, 1080), rs=(m.w, m.h), t=q.t, tremor=0.0, **q.p)
        c.enable(moderngl.BLEND); c.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        for d in q.frente:
            d()
        c.disable(moderngl.BLEND)
        return np.frombuffer(m.saida.read(components=3, alignment=1), np.uint8).reshape(m.H, m.W, 3)[::-1]
