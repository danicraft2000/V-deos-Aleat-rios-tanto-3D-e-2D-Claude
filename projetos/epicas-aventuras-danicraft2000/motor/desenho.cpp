// =============================================================================
//  Motor de desenho 2D  -  Épicas Aventuras de DANICRAFT2000
//
//  C++17 puro, sem nenhuma biblioteca externa. O Python (estudio/motor.py) chama
//  estas funções por ctypes: o Python diz ONDE fica cada curva, e o C++ pinta.
//
//  Ideia central: tudo vira "máscara" (quanto cada pixel está coberto, de 0 a 1).
//   - masc_poligono : pinta por dentro de um contorno (balde de tinta sem falhas)
//   - masc_traco    : pincel redondo com espessura variável (traço de nanquim)
//   - masc_op, masc_desloca, masc_desfoca, masc_dilata, masc_volume : sombras e luz
//   - tela_pinta    : joga cor/degradê na tela através de uma máscara
//   - tela_afim, tela_brilho, tela_onda, tela_fita, tela_cor : a câmera e os efeitos do filme
//
//  Compilar:  python3 motor/compilar.py
// =============================================================================
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <thread>
#include <vector>

#if defined(_WIN32)
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C" __attribute__((visibility("default")))
#endif

namespace {

constexpr int SUB = 16;  // sub-linhas por pixel no preenchimento (antialias)

struct Masc {
    int x0 = 0, y0 = 0, w = 0, h = 0;
    std::vector<float> a;
    float at(int x, int y) const {
        x -= x0;
        y -= y0;
        if (x < 0 || y < 0 || x >= w || y >= h) return 0.f;
        return a[size_t(y) * w + x];
    }
};

struct Tela {
    int w = 0, h = 0;
    std::vector<float> p;  // RGBA pré-multiplicado, 0..1
};

Masc* nova(int x0, int y0, int x1, int y1) {
    auto* m = new Masc;
    m->x0 = x0;
    m->y0 = y0;
    m->w = std::max(0, x1 - x0);
    m->h = std::max(0, y1 - y0);
    m->a.assign(size_t(m->w) * m->h, 0.f);
    return m;
}

inline float prende(float v) { return v < 0.f ? 0.f : (v > 1.f ? 1.f : v); }

unsigned nucleos = 0;  // 0 = usa o computador todo

template <class F>
void paralelo(int n, F f) {
    unsigned nt = nucleos ? nucleos : std::min<unsigned>(std::max(1u, std::thread::hardware_concurrency()), 8);
    if (n < 64 || nt == 1) {
        f(0, n);
        return;
    }
    std::vector<std::thread> v;
    for (unsigned t = 0; t < nt; ++t) {
        int a = int(int64_t(n) * t / nt), b = int(int64_t(n) * (t + 1) / nt);
        v.emplace_back([=] { f(a, b); });
    }
    for (auto& t : v) t.join();
}

// Transformada de distância exata (Felzenszwalb & Huttenlocher), guardando qual
// foi o pixel mais próximo: com ele a borda sai suave e não em degraus.
void edt(const Masc& m, bool dentro, std::vector<float>& dist) {
    const int w = m.w, h = m.h;
    const float INF = 1e12f;
    std::vector<float> g(size_t(w) * h, INF);
    std::vector<int> gy(size_t(w) * h, -1);
    auto marcado = [&](int x, int y) {
        float c = m.a[size_t(y) * w + x];
        return dentro ? c < 0.5f : c >= 0.5f;
    };
    paralelo(w, [&](int a, int b) {
        for (int x = a; x < b; ++x) {
            int ult = -1;
            for (int y = 0; y < h; ++y) {
                if (marcado(x, y)) ult = y;
                if (ult >= 0) {
                    g[size_t(y) * w + x] = float(y - ult) * float(y - ult);
                    gy[size_t(y) * w + x] = ult;
                }
            }
            ult = -1;
            for (int y = h - 1; y >= 0; --y) {
                if (marcado(x, y)) ult = y;
                if (ult >= 0) {
                    float d = float(ult - y) * float(ult - y);
                    if (d < g[size_t(y) * w + x]) {
                        g[size_t(y) * w + x] = d;
                        gy[size_t(y) * w + x] = ult;
                    }
                }
            }
        }
    });
    dist.assign(size_t(w) * h, INF);
    paralelo(h, [&](int ya, int yb) {
        std::vector<int> v(w);
        std::vector<float> z(w + 1);
        for (int y = ya; y < yb; ++y) {
            const float* f = &g[size_t(y) * w];
            int k = -1;
            for (int q = 0; q < w; ++q) {
                if (f[q] >= INF) continue;
                float s = -std::numeric_limits<float>::infinity();
                while (k >= 0) {
                    int r = v[k];
                    s = ((f[q] + float(q) * q) - (f[r] + float(r) * r)) / (2.f * (q - r));
                    if (s <= z[k])
                        --k;
                    else
                        break;
                }
                if (k < 0) s = -std::numeric_limits<float>::infinity();
                ++k;
                v[k] = q;
                z[k] = s;
                z[k + 1] = std::numeric_limits<float>::infinity();
            }
            if (k < 0) continue;
            int j = 0;
            for (int q = 0; q < w; ++q) {
                while (z[j + 1] < q) ++j;
                int r = v[j];
                float d = std::sqrt(float(q - r) * (q - r) + f[r]);
                float c = m.a[size_t(gy[size_t(y) * w + r]) * w + r];
                // corrige com a cobertura parcial do pixel da borda
                float aj = dentro ? (0.5f - c) : (c - 0.5f);
                dist[size_t(y) * w + q] = d - prende(aj + 0.5f) + 0.5f;
            }
        }
    });
}

void caixa_h(std::vector<float>& s, std::vector<float>& d, int w, int h, int r) {
    paralelo(h, [&](int a, int b) {
        const float inv = 1.f / float(2 * r + 1);
        for (int y = a; y < b; ++y) {
            const float* in = &s[size_t(y) * w];
            float* out = &d[size_t(y) * w];
            double soma = 0;
            for (int x = 0; x <= std::min(r, w - 1); ++x) soma += in[x];
            for (int x = 0; x < w; ++x) {
                out[x] = float(soma) * inv;
                if (x + r + 1 < w) soma += in[x + r + 1];
                if (x - r >= 0) soma -= in[x - r];
            }
        }
    });
}

void caixa_v(std::vector<float>& s, std::vector<float>& d, int w, int h, int r) {
    paralelo(w, [&](int a, int b) {
        const float inv = 1.f / float(2 * r + 1);
        std::vector<double> soma(size_t(b - a), 0.0);
        for (int y = 0; y <= std::min(r, h - 1); ++y)
            for (int x = a; x < b; ++x) soma[x - a] += s[size_t(y) * w + x];
        for (int y = 0; y < h; ++y) {
            for (int x = a; x < b; ++x) d[size_t(y) * w + x] = float(soma[x - a]) * inv;
            if (y + r + 1 < h)
                for (int x = a; x < b; ++x) soma[x - a] += s[size_t(y + r + 1) * w + x];
            if (y - r >= 0)
                for (int x = a; x < b; ++x) soma[x - a] -= s[size_t(y - r) * w + x];
        }
    });
}

void desfoca(std::vector<float>& a, int w, int h, double sigma) {
    if (sigma < 0.3 || w == 0 || h == 0) return;
    const int n = 3;
    double ideal = std::sqrt(12.0 * sigma * sigma / n + 1.0);
    int wl = int(std::floor(ideal));
    if (wl % 2 == 0) --wl;
    int m = int(std::lround((12.0 * sigma * sigma - n * wl * wl - 4.0 * n * wl - 3.0 * n) / (-4.0 * wl - 4.0)));
    std::vector<float> t(a.size());
    for (int i = 0; i < n; ++i) {
        int r = ((i < m ? wl : wl + 2) - 1) / 2;
        if (r <= 0) continue;
        caixa_h(a, t, w, h, r);
        caixa_v(t, a, w, h, r);
    }
}

inline float mistura(int modo, float b, float s) {
    switch (modo) {
        case 1: return b * s;                              // multiplicar (sombra)
        case 2: return b + s - b * s;                      // tela (luz)
        case 3: return std::min(1.f, b + s);               // somar (brilho)
        case 4: return b <= 0.5f ? 2 * b * s : 1 - 2 * (1 - b) * (1 - s);  // sobrepor
        default: return s;
    }
}

}  // namespace

// ----------------------------------------------------------------- máscaras ---
API void masc_livre(Masc* m) { delete m; }

API void masc_info(const Masc* m, int* out) {
    out[0] = m->x0;
    out[1] = m->y0;
    out[2] = m->w;
    out[3] = m->h;
}

API void masc_dados(const Masc* m, float* out) {
    if (!m->a.empty()) std::memcpy(out, m->a.data(), m->a.size() * sizeof(float));
}

API Masc* masc_de_dados(const float* in, int x0, int y0, int w, int h) {
    Masc* m = nova(x0, y0, x0 + w, y0 + h);
    if (!m->a.empty()) std::memcpy(m->a.data(), in, m->a.size() * sizeof(float));
    return m;
}

// Preenche um ou mais contornos. regra 0 = "não-zero", 1 = "par-ímpar" (faz furos).
API Masc* masc_poligono(const double* xy, const int* tam, int nc, int regra, int W, int H) {
    double mx0 = 1e18, my0 = 1e18, mx1 = -1e18, my1 = -1e18;
    int total = 0;
    for (int c = 0; c < nc; ++c) total += tam[c];
    for (int i = 0; i < total; ++i) {
        mx0 = std::min(mx0, xy[2 * i]);
        mx1 = std::max(mx1, xy[2 * i]);
        my0 = std::min(my0, xy[2 * i + 1]);
        my1 = std::max(my1, xy[2 * i + 1]);
    }
    if (total < 3) return nova(0, 0, 0, 0);
    int x0 = std::max(0, int(std::floor(mx0))), y0 = std::max(0, int(std::floor(my0)));
    int x1 = std::min(W, int(std::ceil(mx1)) + 1), y1 = std::min(H, int(std::ceil(my1)) + 1);
    if (x1 <= x0 || y1 <= y0) return nova(0, 0, 0, 0);
    Masc* m = nova(x0, y0, x1, y1);
    const int nl = m->h * SUB;

    struct Cruz {
        float x;
        int d;
    };
    std::vector<int> cont(size_t(nl) + 1, 0);
    auto percorre = [&](auto&& fn) {
        int base = 0;
        for (int c = 0; c < nc; ++c) {
            int n = tam[c];
            for (int i = 0; i < n; ++i) {
                const double* p = xy + 2 * (base + i);
                const double* q = xy + 2 * (base + (i + 1) % n);
                double ax = p[0], ay = p[1], bx = q[0], by = q[1];
                int dir = 1;
                if (ay == by) continue;
                if (ay > by) {
                    std::swap(ax, bx);
                    std::swap(ay, by);
                    dir = -1;
                }
                double sa = (ay - y0) * SUB - 0.5, sb = (by - y0) * SUB - 0.5;
                int l0 = std::max(0, int(std::ceil(sa))), l1 = std::min(nl - 1, int(std::ceil(sb)) - 1);
                double inc = (bx - ax) / (by - ay);
                for (int l = l0; l <= l1; ++l) {
                    double yy = y0 + (l + 0.5) / SUB;
                    fn(l, float(ax + (yy - ay) * inc - x0), dir);
                }
            }
            base += n;
        }
    };
    percorre([&](int l, float, int) { ++cont[size_t(l) + 1]; });
    for (int l = 0; l < nl; ++l) cont[size_t(l) + 1] += cont[l];
    std::vector<Cruz> cr(cont[nl]);
    std::vector<int> pos(cont.begin(), cont.end() - 1);
    percorre([&](int l, float x, int d) { cr[pos[l]++] = {x, d}; });

    paralelo(m->h, [&](int ya, int yb) {
        for (int y = ya; y < yb; ++y) {
            float* linha = &m->a[size_t(y) * m->w];
            for (int s = 0; s < SUB; ++s) {
                int l = y * SUB + s;
                Cruz* a = cr.data() + cont[l];
                Cruz* b = cr.data() + cont[size_t(l) + 1];
                std::sort(a, b, [](const Cruz& p, const Cruz& q) { return p.x < q.x; });
                int volta = 0;
                for (Cruz* c = a; c + 1 < b; ++c) {
                    volta += c->d;
                    bool cheio = regra == 1 ? (((c - a) & 1) == 0) : volta != 0;
                    if (!cheio) continue;
                    float xa = std::max(0.f, c->x), xb = std::min(float(m->w), (c + 1)->x);
                    if (xb <= xa) continue;
                    int ia = int(xa), ib = int(xb);
                    if (ia == ib) {
                        linha[ia] += (xb - xa) / SUB;
                    } else {
                        linha[ia] += (ia + 1 - xa) / SUB;
                        for (int i = ia + 1; i < ib; ++i) linha[i] += 1.f / SUB;
                        if (ib < m->w) linha[ib] += (xb - ib) / SUB;
                    }
                }
            }
            for (int x = 0; x < m->w; ++x) linha[x] = prende(linha[x]);
        }
    });
    return m;
}

// Pincel redondo: união de "cápsulas" entre pontos (x, y, raio).
API Masc* masc_traco(const double* xyr, int n, int fechado, int W, int H) {
    if (n < 1) return nova(0, 0, 0, 0);
    double mx0 = 1e18, my0 = 1e18, mx1 = -1e18, my1 = -1e18;
    for (int i = 0; i < n; ++i) {
        double r = xyr[3 * i + 2] + 1.0;
        mx0 = std::min(mx0, xyr[3 * i] - r);
        mx1 = std::max(mx1, xyr[3 * i] + r);
        my0 = std::min(my0, xyr[3 * i + 1] - r);
        my1 = std::max(my1, xyr[3 * i + 1] + r);
    }
    int x0 = std::max(0, int(std::floor(mx0))), y0 = std::max(0, int(std::floor(my0)));
    int x1 = std::min(W, int(std::ceil(mx1)) + 1), y1 = std::min(H, int(std::ceil(my1)) + 1);
    if (x1 <= x0 || y1 <= y0) return nova(0, 0, 0, 0);
    Masc* m = nova(x0, y0, x1, y1);
    int seg = fechado ? n : std::max(1, n - 1);
    for (int i = 0; i < seg; ++i) {
        const double* p = xyr + 3 * i;
        const double* q = xyr + 3 * ((i + 1) % n);
        double ax = p[0], ay = p[1], ar = p[2], bx = q[0], by = q[1], br = q[2];
        double rm = std::max(ar, br) + 1.0;
        int ix0 = std::max(x0, int(std::floor(std::min(ax, bx) - rm)));
        int ix1 = std::min(x1, int(std::ceil(std::max(ax, bx) + rm)) + 1);
        int iy0 = std::max(y0, int(std::floor(std::min(ay, by) - rm)));
        int iy1 = std::min(y1, int(std::ceil(std::max(ay, by) + rm)) + 1);
        double vx = bx - ax, vy = by - ay, l2 = vx * vx + vy * vy;
        double inv = l2 > 1e-12 ? 1.0 / l2 : 0.0;
        for (int y = iy0; y < iy1; ++y) {
            float* lin = &m->a[size_t(y - y0) * m->w];
            for (int x = ix0; x < ix1; ++x) {
                double px = x + 0.5 - ax, py = y + 0.5 - ay;
                double t = (px * vx + py * vy) * inv;
                t = t < 0 ? 0 : (t > 1 ? 1 : t);
                double dx = px - t * vx, dy = py - t * vy;
                double r = ar + (br - ar) * t;
                double lim = r + 0.5;
                double d2 = dx * dx + dy * dy;
                if (d2 >= lim * lim) continue;
                double c = lim - std::sqrt(d2);
                // traço mais fino que 1 pixel fica mais transparente, não some
                float v = prende(float(c)) * (r < 0.5 ? float(std::max(0.0, 2 * r)) : 1.f);
                float& o = lin[x - x0];
                if (v > o) o = v;
            }
        }
    }
    return m;
}

API Masc* masc_copia(const Masc* m, int dx, int dy) {
    auto* r = new Masc(*m);
    r->x0 += dx;
    r->y0 += dy;
    return r;
}

// op: 0 interseção, 1 a menos b, 2 união, 3 soma
API Masc* masc_op(const Masc* a, const Masc* b, int op) {
    int x0, y0, x1, y1;
    if (op == 0) {
        x0 = std::max(a->x0, b->x0);
        y0 = std::max(a->y0, b->y0);
        x1 = std::min(a->x0 + a->w, b->x0 + b->w);
        y1 = std::min(a->y0 + a->h, b->y0 + b->h);
    } else if (op == 1) {
        x0 = a->x0;
        y0 = a->y0;
        x1 = a->x0 + a->w;
        y1 = a->y0 + a->h;
    } else {
        if (a->w == 0 || a->h == 0) return new Masc(*b);
        if (b->w == 0 || b->h == 0) return new Masc(*a);
        x0 = std::min(a->x0, b->x0);
        y0 = std::min(a->y0, b->y0);
        x1 = std::max(a->x0 + a->w, b->x0 + b->w);
        y1 = std::max(a->y0 + a->h, b->y0 + b->h);
    }
    if (x1 <= x0 || y1 <= y0) return nova(0, 0, 0, 0);
    Masc* m = nova(x0, y0, x1, y1);
    paralelo(m->h, [&](int ya, int yb) {
        for (int y = ya; y < yb; ++y)
            for (int x = 0; x < m->w; ++x) {
                float va = a->at(x + x0, y + y0), vb = b->at(x + x0, y + y0);
                float r = op == 0 ? va * vb : op == 1 ? va * (1 - vb) : op == 2 ? std::max(va, vb) : std::min(1.f, va + vb);
                m->a[size_t(y) * m->w + x] = r;
            }
    });
    return m;
}

API Masc* masc_desfoca(const Masc* a, double sigma, int W, int H) {
    int e = int(std::ceil(sigma * 3)) + 1;
    Masc* m = nova(a->x0 - e, a->y0 - e, a->x0 + a->w + e, a->y0 + a->h + e);
    for (int y = 0; y < a->h; ++y)
        std::memcpy(&m->a[size_t(y + e) * m->w + e], &a->a[size_t(y) * a->w], size_t(a->w) * sizeof(float));
    desfoca(m->a, m->w, m->h, sigma);
    (void)W;
    (void)H;
    return m;
}

// Engorda (r > 0) ou afina (r < 0) a máscara, com borda suave.
API Masc* masc_dilata(const Masc* a, double r, int W, int H) {
    if (a->w == 0 || a->h == 0) return new Masc(*a);
    int e = int(std::ceil(std::fabs(r))) + 2;
    Masc* m = nova(a->x0 - e, a->y0 - e, a->x0 + a->w + e, a->y0 + a->h + e);
    for (int y = 0; y < a->h; ++y)
        std::memcpy(&m->a[size_t(y + e) * m->w + e], &a->a[size_t(y) * a->w], size_t(a->w) * sizeof(float));
    std::vector<float> d;
    edt(*m, r < 0, d);
    const float k = float(std::fabs(r));
    for (size_t i = 0; i < m->a.size(); ++i) {
        if (r >= 0)
            m->a[i] = std::max(m->a[i], prende(k - d[i] + 0.5f));
        else
            m->a[i] = std::min(m->a[i], prende(d[i] - k + 0.5f));
    }
    (void)W;
    (void)H;
    return m;
}

// "Infla" a forma como um balão e calcula a sombra pela direção da luz.
// Sai a parte ESCURA (sinal = +1) ou a parte CLARA (sinal = -1).
API Masc* masc_volume(const Masc* a, double inchaco, double lx, double ly, double corte, double macio, int sinal) {
    if (a->w == 0 || a->h == 0) return new Masc(*a);
    int e = 2;
    Masc* m = nova(a->x0 - e, a->y0 - e, a->x0 + a->w + e, a->y0 + a->h + e);
    for (int y = 0; y < a->h; ++y)
        std::memcpy(&m->a[size_t(y + e) * m->w + e], &a->a[size_t(y) * a->w], size_t(a->w) * sizeof(float));
    std::vector<float> d;
    edt(*m, true, d);
    const float R = float(std::max(1.0, inchaco));
    std::vector<float> alt(m->a.size());
    for (size_t i = 0; i < alt.size(); ++i) {
        float t = std::min(1.f, std::max(0.f, d[i]) / R);
        alt[i] = m->a[i] > 0.f ? R * std::sqrt(std::max(0.f, 1 - (1 - t) * (1 - t))) : 0.f;
    }
    desfoca(alt, m->w, m->h, R * 0.03);
    const int w = m->w, h = m->h;
    std::vector<float> out(m->a.size(), 0.f);
    // luz um pouco de frente: é isso que deixa a borda da sombra curva, em "lua"
    const float ln = 1.f / std::sqrt(float(lx * lx + ly * ly) + 0.42f);
    const float Lx = float(lx) * ln, Ly = float(ly) * ln, Lz = 0.648f * ln;
    paralelo(h, [&](int ya, int yb) {
        for (int y = ya; y < yb; ++y)
            for (int x = 0; x < w; ++x) {
                size_t i = size_t(y) * w + x;
                if (m->a[i] <= 0.f) continue;
                float xe = alt[i - (x > 0)], xd = alt[i + (x < w - 1)];
                float yc = alt[i - (y > 0 ? w : 0)], yb2 = alt[i + (y < h - 1 ? w : 0)];
                float gx = (xd - xe) * 0.5f, gy = (yb2 - yc) * 0.5f;
                float nz = 1.f / std::sqrt(gx * gx + gy * gy + 1.f);
                float nx = -gx * nz, ny = -gy * nz;
                float l = float(sinal) * -(nx * Lx + ny * Ly + nz * Lz);
                float s = (l - float(corte)) / float(std::max(1e-4, macio)) + 0.5f;
                s = prende(s);
                s = s * s * (3 - 2 * s);
                out[i] = s * m->a[i];
            }
    });
    m->a.swap(out);
    return m;
}

// -------------------------------------------------------------------- telas ---
API Tela* tela_nova(int w, int h) {
    auto* t = new Tela;
    t->w = w;
    t->h = h;
    t->p.assign(size_t(w) * h * 4, 0.f);
    return t;
}
API void tela_livre(Tela* t) { delete t; }
API void tela_info(const Tela* t, int* out) {
    out[0] = t->w;
    out[1] = t->h;
}

// Pinta através da máscara.
//  tipo: 0 cor lisa, 1 degradê reto (g = x0,y0,x1,y1), 2 degradê radial (g = cx,cy,r0,r1)
//  cores: n paradas de (posição, r, g, b, a)
//  modo: 0 normal, 1 multiplicar, 2 tela, 3 somar, 4 sobrepor
//  alvo: 0 normal, 1 só onde já tem tinta, 2 por trás do que já existe, 3 apagar
API void tela_pinta(Tela* t, const Masc* m, int tipo, const double* g, const double* cores, int n, int modo, int alvo,
                    double opac) {
    int x0 = std::max(0, m->x0), y0 = std::max(0, m->y0);
    int x1 = std::min(t->w, m->x0 + m->w), y1 = std::min(t->h, m->y0 + m->h);
    if (x1 <= x0 || y1 <= y0) return;
    double gx = 0, gy = 0, gl = 1;
    if (tipo == 1) {
        gx = g[2] - g[0];
        gy = g[3] - g[1];
        gl = gx * gx + gy * gy;
        if (gl < 1e-9) gl = 1e-9;
    }
    paralelo(y1 - y0, [&](int ya, int yb) {
        for (int yy = ya; yy < yb; ++yy) {
            int y = y0 + yy;
            const float* ml = &m->a[size_t(y - m->y0) * m->w - m->x0];
            float* tl = &t->p[size_t(y) * t->w * 4];
            for (int x = x0; x < x1; ++x) {
                float cob = ml[x];
                if (cob <= 0.f) continue;
                float cr, cg, cb, ca;
                if (tipo == 0 || n == 1) {
                    cr = float(cores[1]);
                    cg = float(cores[2]);
                    cb = float(cores[3]);
                    ca = float(cores[4]);
                } else {
                    double u;
                    if (tipo == 1) {
                        u = ((x + 0.5 - g[0]) * gx + (y + 0.5 - g[1]) * gy) / gl;
                    } else {
                        double dx = x + 0.5 - g[0], dy = y + 0.5 - g[1];
                        u = (std::sqrt(dx * dx + dy * dy) - g[2]) / std::max(1e-9, g[3] - g[2]);
                    }
                    int k = 0;
                    while (k < n - 1 && u > cores[5 * (k + 1)]) ++k;
                    if (k >= n - 1 || u <= cores[0]) {
                        const double* c = cores + 5 * (u <= cores[0] ? 0 : n - 1);
                        cr = float(c[1]);
                        cg = float(c[2]);
                        cb = float(c[3]);
                        ca = float(c[4]);
                    } else {
                        const double *c = cores + 5 * k, *d = c + 5;
                        double f = (u - c[0]) / std::max(1e-9, d[0] - c[0]);
                        cr = float(c[1] + (d[1] - c[1]) * f);
                        cg = float(c[2] + (d[2] - c[2]) * f);
                        cb = float(c[3] + (d[3] - c[3]) * f);
                        ca = float(c[4] + (d[4] - c[4]) * f);
                    }
                }
                float as = prende(cob * float(opac) * ca);
                if (as <= 0.f) continue;
                float* p = tl + 4 * size_t(x);
                float ab = p[3];
                if (alvo == 3) {
                    for (int c = 0; c < 4; ++c) p[c] *= 1 - as;
                    continue;
                }
                if (alvo == 2) {
                    float k = as * (1 - ab);
                    p[0] += cr * k;
                    p[1] += cg * k;
                    p[2] += cb * k;
                    p[3] += k;
                    continue;
                }
                float s[3] = {cr, cg, cb};
                for (int c = 0; c < 3; ++c) {
                    float b = ab > 1e-6f ? p[c] / ab : 0.f;
                    float mix = modo == 0 ? s[c] : mistura(modo, b, s[c]);
                    if (alvo == 1)
                        p[c] = p[c] * (1 - as) + as * ab * mix;
                    else
                        p[c] = p[c] * (1 - as) + as * ((1 - ab) * s[c] + ab * mix);
                }
                if (alvo != 1) p[3] = ab + as * (1 - ab);
            }
        }
    });
}

// Cola uma tela sobre a outra (camadas).
API void tela_compoe(Tela* d, const Tela* s, int dx, int dy, double opac, int modo) {
    int x0 = std::max(0, dx), y0 = std::max(0, dy);
    int x1 = std::min(d->w, dx + s->w), y1 = std::min(d->h, dy + s->h);
    if (x1 <= x0 || y1 <= y0) return;
    paralelo(y1 - y0, [&](int ya, int yb) {
        for (int yy = ya; yy < yb; ++yy) {
            int y = y0 + yy;
            float* p = &d->p[(size_t(y) * d->w + x0) * 4];
            const float* q = &s->p[(size_t(y - dy) * s->w + (x0 - dx)) * 4];
            for (int x = x0; x < x1; ++x, p += 4, q += 4) {
                float as = q[3] * float(opac);
                if (as <= 0.f) continue;
                float ab = p[3];
                for (int c = 0; c < 3; ++c) {
                    float cs = q[c] / q[3];
                    float cb = ab > 1e-6f ? p[c] / ab : 0.f;
                    float mix = modo == 0 ? cs : mistura(modo, cb, cs);
                    p[c] = p[c] * (1 - as) + as * ((1 - ab) * cs + ab * mix);
                }
                p[3] = ab + as * (1 - ab);
            }
        }
    });
}

API Masc* masc_de_tela(const Tela* t) {
    int x0 = t->w, y0 = t->h, x1 = 0, y1 = 0;
    for (int y = 0; y < t->h; ++y)
        for (int x = 0; x < t->w; ++x)
            if (t->p[(size_t(y) * t->w + x) * 4 + 3] > 0.f) {
                x0 = std::min(x0, x);
                x1 = std::max(x1, x + 1);
                y0 = std::min(y0, y);
                y1 = std::max(y1, y + 1);
            }
    if (x1 <= x0 || y1 <= y0) return nova(0, 0, 0, 0);
    Masc* m = nova(x0, y0, x1, y1);
    for (int y = 0; y < m->h; ++y)
        for (int x = 0; x < m->w; ++x) m->a[size_t(y) * m->w + x] = t->p[(size_t(y + y0) * t->w + x + x0) * 4 + 3];
    return m;
}

// Reduz a tela por um fator inteiro (média), o que deixa os traços muito lisos.
API Tela* tela_reduz(const Tela* s, int f) {
    Tela* d = tela_nova(s->w / f, s->h / f);
    const float inv = 1.f / float(f * f);
    paralelo(d->h, [&](int ya, int yb) {
        for (int y = ya; y < yb; ++y)
            for (int x = 0; x < d->w; ++x) {
                float v[4] = {0, 0, 0, 0};
                for (int j = 0; j < f; ++j) {
                    const float* q = &s->p[(size_t(y * f + j) * s->w + size_t(x) * f) * 4];
                    for (int i = 0; i < f; ++i, q += 4)
                        for (int c = 0; c < 4; ++c) v[c] += q[c];
                }
                float* p = &d->p[(size_t(y) * d->w + x) * 4];
                for (int c = 0; c < 4; ++c) p[c] = v[c] * inv;
            }
    });
    return d;
}

// Exporta em RGBA de 8 bits. "ruido" liga um granulado mínimo contra faixas em degradês.
API void tela_rgba8(const Tela* t, uint8_t* out, double ruido) {
    paralelo(t->h, [&](int ya, int yb) {
        for (int y = ya; y < yb; ++y) {
            uint32_t s = uint32_t(y) * 2654435761u + 12345u;
            for (int x = 0; x < t->w; ++x) {
                const float* p = &t->p[(size_t(y) * t->w + x) * 4];
                uint8_t* o = out + (size_t(y) * t->w + x) * 4;
                float a = prende(p[3]);
                float r = 0.f;
                if (ruido > 0) {
                    s ^= s << 13;
                    s ^= s >> 17;
                    s ^= s << 5;
                    r = (float(s & 0xffff) / 65535.f - 0.5f) * float(ruido);
                }
                for (int c = 0; c < 3; ++c) {
                    float v = a > 1e-6f ? p[c] / a : 0.f;
                    o[c] = uint8_t(std::lround(std::min(255.f, std::max(0.f, v * 255.f + r))));
                }
                o[3] = uint8_t(std::lround(a * 255.f));
            }
        }
    });
}

// ------------------------------------------------- câmera e efeitos do filme ---
namespace {

typedef float Cor4 __attribute__((vector_size(16)));  // um pixel RGBA inteiro de cada vez

inline Cor4 pega(const Tela* s, int x, int y, bool preso) {
    if (preso) {
        x = x < 0 ? 0 : x >= s->w ? s->w - 1 : x;
        y = y < 0 ? 0 : y >= s->h ? s->h - 1 : y;
    } else if (x < 0 || y < 0 || x >= s->w || y >= s->h) {
        return Cor4{0, 0, 0, 0};
    }
    Cor4 v;
    std::memcpy(&v, &s->p[(size_t(y) * s->w + x) * 4], 16);
    return v;
}

// cor no ponto (u, v), misturando os 4 pixels em volta
inline Cor4 amostra(const Tela* s, float u, float v, bool preso) {
    const float fu = std::floor(u), fv = std::floor(v);
    const int x = int(fu), y = int(fv);
    const float a = u - fu, b = v - fv;
    return (pega(s, x, y, preso) * (1 - a) + pega(s, x + 1, y, preso) * a) * (1 - b) +
           (pega(s, x, y + 1, preso) * (1 - a) + pega(s, x + 1, y + 1, preso) * a) * b;
}

inline void pesos(float t, float* w) {  // curva de Catmull-Rom: amplia sem embaçar
    const float t2 = t * t, t3 = t2 * t;
    w[0] = 0.5f * (-t3 + 2 * t2 - t);
    w[1] = 0.5f * (3 * t3 - 5 * t2 + 2);
    w[2] = 0.5f * (-3 * t3 + 4 * t2 + t);
    w[3] = 0.5f * (t3 - t2);
}

// cor no ponto (u, v), misturando os 16 pixels em volta (mais nítido)
inline Cor4 amostra_fina(const Tela* s, float u, float v, bool preso) {
    const float fu = std::floor(u), fv = std::floor(v);
    const int x = int(fu) - 1, y = int(fv) - 1;
    float wx[4], wy[4];
    pesos(u - fu, wx);
    pesos(v - fv, wy);
    Cor4 r = {0, 0, 0, 0};
    if (x >= 0 && y >= 0 && x + 3 < s->w && y + 3 < s->h) {
        for (int j = 0; j < 4; ++j) {
            Cor4 q[4];
            std::memcpy(q, &s->p[(size_t(y + j) * s->w + x) * 4], 64);
            r += (q[0] * wx[0] + q[1] * wx[1] + q[2] * wx[2] + q[3] * wx[3]) * wy[j];
        }
    } else {
        for (int j = 0; j < 4; ++j)
            for (int i = 0; i < 4; ++i) r += pega(s, x + i, y + j, preso) * (wx[i] * wy[j]);
    }
    const float a = prende(r[3]);
    for (int c = 0; c < 3; ++c) r[c] = r[c] < 0 ? 0 : r[c] > a ? a : r[c];
    r[3] = a;
    return r;
}

}  // namespace

// Quantos núcleos cada desenho pode usar. Quem já grava vários quadros ao mesmo tempo pede 1.
API void motor_nucleos(int n) { nucleos = unsigned(std::max(0, n)); }

API void tela_limpa(Tela* t) { std::fill(t->p.begin(), t->p.end(), 0.f); }
API Tela* tela_copia(const Tela* t) { return new Tela(*t); }

// Cola uma tela sobre a outra em qualquer posição, tamanho e giro.
//  m: matriz 2x3 que leva um ponto da tela colada (em pixels) para a tela de destino
//  jeito: 1 = a beirada da imagem continua para fora (para fundos); 2 = conta rápida, para o que já é borrado
API void tela_afim(Tela* d, const Tela* s, const double* m, double opac, int modo, int jeito, const Masc* rec) {
    const bool preso = jeito & 1, rapido = jeito & 2;
    const double det = m[0] * m[4] - m[1] * m[3];
    if (std::fabs(det) < 1e-12 || opac <= 0 || s->w == 0 || s->h == 0) return;
    const double ia = m[4] / det, ib = -m[1] / det, ic = -m[3] / det, id = m[0] / det;
    double x0 = 0, y0 = 0, x1 = d->w, y1 = d->h;
    if (!preso) {
        double ax = 1e18, ay = 1e18, bx = -1e18, by = -1e18;
        for (int i = 0; i < 4; ++i) {
            const double u = (i & 1) ? s->w : 0, v = (i & 2) ? s->h : 0;
            const double x = m[0] * u + m[1] * v + m[2], y = m[3] * u + m[4] * v + m[5];
            ax = std::min(ax, x);
            bx = std::max(bx, x);
            ay = std::min(ay, y);
            by = std::max(by, y);
        }
        x0 = std::max(x0, std::floor(ax) - 1);
        y0 = std::max(y0, std::floor(ay) - 1);
        x1 = std::min(x1, std::ceil(bx) + 1);
        y1 = std::min(y1, std::ceil(by) + 1);
    }
    if (rec) {
        x0 = std::max<double>(x0, rec->x0);
        y0 = std::max<double>(y0, rec->y0);
        x1 = std::min<double>(x1, rec->x0 + rec->w);
        y1 = std::min<double>(y1, rec->y0 + rec->h);
    }
    const int X0 = int(x0), Y0 = int(y0), X1 = int(x1), Y1 = int(y1);
    if (X1 <= X0 || Y1 <= Y0) return;
    const double passo = std::max(std::hypot(ia, ic), std::hypot(ib, id));  // pixels da fonte por pixel do destino
    const int n = passo <= 1.08 || rapido ? 1 : std::min(6, int(std::ceil(passo)));
    const float inv = 1.f / float(n * n);
    paralelo(Y1 - Y0, [&](int ya, int yb) {
        for (int y = Y0 + ya; y < Y0 + yb; ++y) {
            float* p = &d->p[(size_t(y) * d->w + X0) * 4];
            for (int x = X0; x < X1; ++x, p += 4) {
                float op = float(opac);
                if (rec) {
                    op *= rec->a[size_t(y - rec->y0) * rec->w + (x - rec->x0)];
                    if (op <= 0.f) continue;
                }
                Cor4 q;
                if (n == 1) {
                    const double dx = x + 0.5 - m[2], dy = y + 0.5 - m[5];
                    const float u = float(ia * dx + ib * dy - 0.5), v = float(ic * dx + id * dy - 0.5);
                    q = rapido ? amostra(s, u, v, preso) : amostra_fina(s, u, v, preso);
                } else {
                    q = Cor4{0, 0, 0, 0};
                    for (int j = 0; j < n; ++j)
                        for (int i = 0; i < n; ++i) {
                            const double dx = x + (i + 0.5) / n - m[2], dy = y + (j + 0.5) / n - m[5];
                            q += amostra(s, float(ia * dx + ib * dy - 0.5), float(ic * dx + id * dy - 0.5), preso);
                        }
                    q *= inv;
                }
                const float as = q[3] * op;
                if (as <= 0.f) continue;
                if (modo == 0) {
                    for (int c = 0; c < 4; ++c) p[c] = p[c] * (1 - as) + q[c] * op;
                    continue;
                }
                const float ab = p[3];
                for (int c = 0; c < 3; ++c) {
                    const float cs = q[c] / q[3], cb = ab > 1e-6f ? p[c] / ab : 0.f;
                    p[c] = p[c] * (1 - as) + as * ((1 - ab) * cs + ab * mistura(modo, cb, cs));
                }
                p[3] = ab + as * (1 - ab);
            }
        }
    });
}

// Muda todas as cores de uma vez. m: 3 linhas de (r, g, b, soma).
API void tela_cor(Tela* t, const double* m) {
    float k[12];
    for (int i = 0; i < 12; ++i) k[i] = float(m[i]);
    paralelo(t->h, [&](int ya, int yb) {
        for (int y = ya; y < yb; ++y) {
            float* p = &t->p[size_t(y) * t->w * 4];
            for (int x = 0; x < t->w; ++x, p += 4) {
                const float r = p[0], g = p[1], b = p[2], a = p[3];
                for (int c = 0; c < 3; ++c) {
                    const float v = k[4 * c] * r + k[4 * c + 1] * g + k[4 * c + 2] * b + k[4 * c + 3] * a;
                    p[c] = v < 0 ? 0 : v > a ? a : v;
                }
            }
        }
    });
}

// Brilho de cinema: o que passa do limiar de claridade espalha luz em volta.
API void tela_brilho(Tela* t, double limiar, double sigma, double forca) {
    const int f = 4, w = (t->w + f - 1) / f, h = (t->h + f - 1) / f;
    std::vector<float> c[3];
    for (auto& v : c) v.assign(size_t(w) * h, 0.f);
    const float lim = float(limiar), k = 1.f / float(std::max(1e-3, 1 - limiar)) / float(f * f);
    paralelo(h, [&](int ya, int yb) {
        for (int y = ya; y < yb; ++y)
            for (int j = y * f; j < std::min(t->h, y * f + f); ++j) {
                const float* p = &t->p[size_t(j) * t->w * 4];
                for (int x = 0; x < t->w; ++x, p += 4) {
                    const float l = std::max(p[0], std::max(p[1], p[2])) - lim;
                    if (l <= 0) continue;
                    for (int i = 0; i < 3; ++i) c[i][size_t(y) * w + x / f] += p[i] * l * k;
                }
            }
    });
    for (auto& v : c) desfoca(v, w, h, sigma / f);
    paralelo(t->h, [&](int ya, int yb) {
        for (int y = ya; y < yb; ++y) {
            const float v = std::max(0.f, (y + 0.5f) / f - 0.5f);
            const int b0 = std::min(h - 1, int(v)), b1 = std::min(h - 1, b0 + 1);
            const float fv = v - b0;
            float* p = &t->p[size_t(y) * t->w * 4];
            for (int x = 0; x < t->w; ++x, p += 4) {
                const float u = std::max(0.f, (x + 0.5f) / f - 0.5f);
                const int a0 = std::min(w - 1, int(u)), a1 = std::min(w - 1, a0 + 1);
                const float fu = u - a0;
                for (int i = 0; i < 3; ++i) {
                    const float* q = c[i].data();
                    float g = (q[size_t(b0) * w + a0] * (1 - fu) + q[size_t(b0) * w + a1] * fu) * (1 - fv) +
                              (q[size_t(b1) * w + a0] * (1 - fu) + q[size_t(b1) * w + a1] * fu) * fv;
                    g = std::min(1.f, g * float(forca));
                    p[i] = p[i] + g * (p[3] - p[i]);
                }
            }
        }
    });
}

// Escurece os cantos, como a lente de uma câmera.
API void tela_vinheta(Tela* t, double forca) {
    paralelo(t->h, [&](int ya, int yb) {
        for (int y = ya; y < yb; ++y) {
            const float v = 2.f * (y + 0.5f) / t->h - 1.f;
            float* p = &t->p[size_t(y) * t->w * 4];
            for (int x = 0; x < t->w; ++x, p += 4) {
                const float u = 2.f * (x + 0.5f) / t->w - 1.f, d = std::max(0.f, (u * u + v * v) * 0.5f - 0.22f);
                const float k = 1.f - float(forca) * std::min(1.f, d * 1.5f);
                p[0] *= k;
                p[1] *= k;
                p[2] *= k;
            }
        }
    });
}

// Onda de choque: um anel que empurra a imagem para fora. (cx, cy, r, larg e forca em pixels)
API void tela_onda(Tela* t, double cx, double cy, double r, double larg, double forca) {
    const Tela s = *t;
    paralelo(t->h, [&](int ya, int yb) {
        for (int y = ya; y < yb; ++y)
            for (int x = 0; x < t->w; ++x) {
                const float dx = float(x - cx), dy = float(y - cy), d = std::sqrt(dx * dx + dy * dy) + 1e-3f;
                const float g = (d - float(r)) / float(larg);
                if (g < -3 || g > 3) continue;
                const float e = float(forca) * std::exp(-g * g) / d;
                const Cor4 q = amostra(&s, x - dx * e, y - dy * e, true);
                std::memcpy(&t->p[(size_t(y) * t->w + x) * 4], &q, 16);
            }
    });
}

// Fita de vídeo velha: linhas tremendo, cores fora do lugar e listras.
API void tela_fita(Tela* t, int semente, double treme, double cores, double listras) {
    const Tela s = *t;
    paralelo(t->h, [&](int ya, int yb) {
        for (int y = ya; y < yb; ++y) {
            uint32_t z = uint32_t(y / 3 + semente * 977) * 2654435761u;
            z ^= z >> 15;
            z *= 2246822519u;
            z ^= z >> 13;
            const float dx = (float(z & 0xffff) / 65535.f - 0.5f) * 2 * float(treme);
            const float esc = (y / 3) % 2 ? 1.f - float(listras) : 1.f;
            for (int x = 0; x < t->w; ++x) {
                const Cor4 a = amostra(&s, x + dx - float(cores), float(y), true), b = amostra(&s, x + dx, float(y), true),
                           c = amostra(&s, x + dx + float(cores), float(y), true);
                float* p = &t->p[(size_t(y) * t->w + x) * 4];
                p[0] = a[0] * esc;
                p[1] = b[1] * esc;
                p[2] = c[2] * esc;
            }
        }
    });
}

// ---------------------------------------------------------------- medidas
// Separa uma máscara de 0 e 1 em "ilhas" (pixels que se encostam) e numera cada uma.
// Usado pelo analisar.py para achar os furinhos brancos da pintura. Devolve quantas são.
API int rotular(const uint8_t* m, int w, int h, int32_t* rot) {
    std::vector<int32_t> pai(1, 0);
    auto raiz = [&](int32_t i) {
        while (pai[i] != i) i = pai[i] = pai[pai[i]];
        return i;
    };
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            size_t i = size_t(y) * w + x;
            rot[i] = 0;
            if (!m[i]) continue;
            int32_t viz[4] = {x ? rot[i - 1] : 0, y ? rot[i - w] : 0, x && y ? rot[i - w - 1] : 0, y && x + 1 < w ? rot[i - w + 1] : 0};
            int32_t r = 0;
            for (int32_t v : viz) {
                if (!v) continue;
                v = raiz(v);
                if (!r) r = v;
                else if (v != r) pai[std::max(v, r)] = std::min(v, r), r = std::min(v, r);
            }
            if (!r) pai.push_back(r = int32_t(pai.size()));
            rot[i] = r;
        }
    }
    std::vector<int32_t> novo(pai.size(), 0);
    int n = 0;
    for (size_t i = 0; i < size_t(w) * h; ++i) {
        if (!rot[i]) continue;
        int32_t r = raiz(rot[i]);
        if (!novo[r]) novo[r] = ++n;
        rot[i] = novo[r];
    }
    return n;
}
