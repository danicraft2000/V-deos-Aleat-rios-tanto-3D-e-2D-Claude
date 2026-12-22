// Nuvens volumétricas (ray marching), sombra das nuvens no chão e neblina rasteira.
// g++ -O3 -march=native -ffast-math -fopenmp -shared -fPIC -o libnuvens.so nuvens.cpp
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#if defined(__AVX512F__) && defined(__AVX512DQ__)
#include <immintrin.h>
#define LARGO 1                                    // 16 raios de nuvem por vez; sem AVX-512 vale a versão de um raio só, com a mesma conta
#endif
using std::max; using std::min;
typedef float F;
static const F PI = 3.14159265f;
static std::vector<F> BASE, DET, CLIMA, CIRRO;
static std::vector<uint16_t> B16, D16, BV, DV, CV;            // BASE e DET em 16 bits: metade da memória, menos espera pelo cache
static const int NB = 128, ND = 64, NW = 512, NC = 1024;

static inline uint32_t hsh(uint32_t x){ x ^= x>>16; x*=0x7feb352dU; x^=x>>15; x*=0x846ca68bU; x^=x>>16; return x; }
static inline F rnd(int x,int y,int z,int s){ return (hsh(hsh(hsh(hsh(x)+y)+z)+s)&0xffffff)/16777216.f; }
static inline int md(int a,int n){ a%=n; return a<0?a+n:a; }
static inline F sua(F t){ return t*t*t*(t*(t*6-15)+10); }
static inline F sst(F a,F b,F x){ F t=min(1.f,max(0.f,(x-a)/(b-a))); return t*t*(3-2*t); }
static inline F remap(F v,F a,F b,F c,F d){ return c+(v-a)/(b-a)*(d-c); }
static F perlin(F x,F y,F z,int p,int s){
  int i=floorf(x),j=floorf(y),k=floorf(z); F u=x-i,v=y-j,w=z-k,r=0;
  for(int a=0;a<2;a++)for(int b=0;b<2;b++)for(int c=0;c<2;c++){
    uint32_t h=hsh(hsh(hsh(hsh(md(i+a,p))+md(j+b,p))+md(k+c,p))+s);
    F t=(h&1023)/1024.f*2*PI, q=((h>>10)&1023)/1023.f*2-1, m=sqrtf(max(0.f,1-q*q));
    F g=(cosf(t)*m)*(u-a)+(sinf(t)*m)*(v-b)+q*(w-c);
    r+=g*(a?sua(u):1-sua(u))*(b?sua(v):1-sua(v))*(c?sua(w):1-sua(w)); }
  return r; }
static F worley(F x,F y,F z,int p,int s){
  int i=floorf(x),j=floorf(y),k=floorf(z); F m=9;
  for(int a=-1;a<2;a++)for(int b=-1;b<2;b++)for(int c=-1;c<2;c++){
    int X=md(i+a,p),Y=md(j+b,p),Z=md(k+c,p);
    F dx=i+a+rnd(X,Y,Z,s)-x,dy=j+b+rnd(X,Y,Z,s+1)-y,dz=k+c+rnd(X,Y,Z,s+2)-z; m=min(m,dx*dx+dy*dy+dz*dz); }
  return 1-min(1.f,sqrtf(m)); }
static F fbmP(F x,F y,F z,int p,int o,int s){ F a=1,r=0,t=0; for(int i=0;i<o;i++){ r+=a*perlin(x*p,y*p,z*p,p,s+i); t+=a; a*=.5f; p*=2; } return r/t; }
static F fbmW(F x,F y,F z,int p,int s){ return worley(x*p,y*p,z*p,p,s)*.625f+worley(x*p*2,y*p*2,z*p*2,p*2,s+7)*.25f+worley(x*p*4,y*p*4,z*p*4,p*4,s+13)*.125f; }

extern "C" void prepara(int semente){
  BASE.assign(NB*NB*NB,0); DET.assign(ND*ND*ND,0); CLIMA.assign(NW*NW,0); CIRRO.assign(NC*NC,0);
  #pragma omp parallel for schedule(dynamic)
  for(int i=0;i<NB;i++)for(int j=0;j<NB;j++)for(int k=0;k<NB;k++){
    F x=i/(F)NB,y=j/(F)NB,z=k/(F)NB; F pf=fbmP(x,y,z,4,5,semente)*1.25f*.5f+.5f; F w=fbmW(x,y,z,4,semente+31);
    F pw=remap(pf,0.f,1.f,w,1.f);                                       // perlin-worley
    F wf=fbmW(x,y,z,8,semente+57)*.625f+fbmW(x,y,z,16,semente+77)*.25f+.125f*.5f;
    BASE[(i*NB+j)*NB+k]=min(1.f,max(0.f,remap(pw,wf-1.f,1.f,0.f,1.f))); }
  #pragma omp parallel for schedule(dynamic)
  for(int i=0;i<ND;i++)for(int j=0;j<ND;j++)for(int k=0;k<ND;k++) DET[(i*ND+j)*ND+k]=fbmW(i/(F)ND,j/(F)ND,k/(F)ND,4,semente+101);
  #pragma omp parallel for schedule(dynamic)
  for(int i=0;i<NW;i++)for(int j=0;j<NW;j++) CLIMA[i*NW+j]=min(1.f,max(0.f,.5f+1.15f*fbmP(i/(F)NW,j/(F)NW,.37f,5,6,semente+201)));
  #pragma omp parallel for schedule(dynamic)
  for(int i=0;i<NC;i++)for(int j=0;j<NC;j++){
    F x=i/(F)NC,y=j/(F)NC; F a=fbmP(x,y,.1f,3,4,semente+301),b=fbmP(x,y,.6f,3,4,semente+311);
    F q=fbmP(x+a*.16f,y*1.f+b*.16f,.3f,6,7,semente+321); F r=fbmP(x+b*.05f,y+a*.05f,.8f,4,5,semente+331);
    CIRRO[i*NC+j]=max(0.f,.5f+q*1.5f)*sst(-.18f,.35f,r); }
  // normaliza a base para distribuição uniforme (cobertura previsível)
  std::vector<F> s; for(size_t i=0;i<BASE.size();i+=17) s.push_back(BASE[i]); std::sort(s.begin(),s.end());
  #pragma omp parallel for
  for(size_t i=0;i<BASE.size();i++) BASE[i]=(std::lower_bound(s.begin(),s.end(),BASE[i])-s.begin())/(F)s.size();
  B16.resize(BASE.size()); D16.resize(DET.size()); for(size_t i=0;i<BASE.size();i++) B16[i]=BASE[i]*65535.f+.5f; for(size_t i=0;i<DET.size();i++) D16[i]=min(1.f,max(0.f,DET[i]))*65535.f+.5f;
  // cópias com uma coluna a mais: um valor e o seguinte saem juntos da memória, sem tratar a emenda
  auto emenda=[](std::vector<uint16_t>&o,size_t lin,int n,auto f){ o.resize(lin*(n+1)); for(size_t i=0;i<lin;i++)for(int k=0;k<=n;k++) o[i*(n+1)+k]=f(i*n+(k&(n-1))); };
  emenda(BV,NB*NB,NB,[](size_t i){return B16[i];}); emenda(DV,ND*ND,ND,[](size_t i){return D16[i];}); emenda(CV,NW,NW,[](size_t i){return (uint16_t)(CLIMA[i]*65535.f+.5f);});
}
static inline F tri(const std::vector<uint16_t>&T,int n,F x,F y,F z){
  x=(x-floorf(x))*n; y=(y-floorf(y))*n; z=(z-floorf(z))*n; int i=(int)x,j=(int)y,k=(int)z; F a=x-i,b=y-j,c=z-k;
  i&=n-1;j&=n-1;k&=n-1; int i1=(i+1)&(n-1),j1=(j+1)&(n-1),k1=(k+1)&(n-1); const uint16_t*d=T.data();
  const uint16_t*p00=d+(i*n+j)*n,*p01=d+(i*n+j1)*n,*p10=d+(i1*n+j)*n,*p11=d+(i1*n+j1)*n;
  F q0=(p00[k]*(1-c)+p00[k1]*c)*(1-b)+(p01[k]*(1-c)+p01[k1]*c)*b, q1=(p10[k]*(1-c)+p10[k1]*c)*(1-b)+(p11[k]*(1-c)+p11[k1]*c)*b;
  return (q0*(1-a)+q1*a)*(1.f/65535.f); }
static inline F bi(const std::vector<F>&T,int n,F x,F y){
  x=(x-floorf(x))*n; y=(y-floorf(y))*n; int i=(int)x,j=(int)y; F a=x-i,b=y-j; i&=n-1;j&=n-1; int i1=(i+1)&(n-1),j1=(j+1)&(n-1);
  return (T[i*n+j]*(1-b)+T[i*n+j1]*b)*(1-a)+(T[i1*n+j]*(1-b)+T[i1*n+j1]*b)*a; }

struct Par { F base,topo,cob,dens,escala,erosao,vx,vy,evo,cirro,estrato,clima; };   // km; vx,vy,evo = deslocamentos acumulados
static const F RT=6371.f;
static inline F sen(F x){ x*=.15915494f; x-=floorf(x+.5f); F a=fabsf(x); x=a>.25f?copysignf(.5f-a,x):x; F y=x*x;   // erro < 4e-6
  return x*(6.28318531f+y*(-41.3417022f+y*(81.6052493f+y*(-76.7058597f+y*42.0586939f)))); }
static inline void torce(F&X,F&Y){                     // gira 35 graus e entorta de leve: sem isso as repetições do ruído viram riscos no horizonte
  F a=X*.8192f-Y*.5736f+1.5f*sen(Y*.173f+1.f)+.9f*sen(X*.117f+2.f), b=X*.5736f+Y*.8192f+1.5f*sen(X*.151f)+.9f*sen(Y*.131f+4.f); X=a; Y=b; }
struct Col { F w,c,X,Y; };                              // o que só depende da coluna: clima, cobertura e posição torcida
static inline bool coluna(const Par&P,F x,F y,Col&q){
  F X=x+P.vx,Y=y+P.vy; q.w=bi(CLIMA,NW,X/P.clima,Y/P.clima); q.c=min(1.f,max(0.f,P.cob+(q.w-.5f)*1.5f)); if(q.c<=.001f) return false; torce(X,Y); q.X=X; q.Y=Y; return true; }
static inline F corpo(const Par&P,F w,F c,F X,F Y,F z,int fino,F gd){  // fino: 0 forma, 1 + couve-flor, 2 + fiapos (só no contorno; na sombra própria viraria granulado).
                                                                               // gd > 1: nuvem perto da câmera, com couve-flor mais nítida
  F h=(z-P.base)/(P.topo-P.base); if(h<=0||h>=1) return 0;
  F tp=.32f+.68f*w; F hg=sst(0.f,.10f,h)*(1-sst(tp*.35f,tp,h)); hg=hg*(1-P.estrato)+P.estrato*sst(0.f,.25f,h)*(1-sst(.55f,1.f,h));
  F lim=1-c; if((1+P.erosao*.52f)*hg<lim) return 0;
  F s=tri(B16,NB,X/P.escala,Y/P.escala,z/(P.escala*.72f)-P.evo);
  if((s+P.erosao*.52f)*hg<lim) return 0;                               // longe de qualquer borda
  F q=h*3.0f<1?h*3.0f:1, tx=X+P.evo*.9f, e=P.escala*.21f;               // detalhes deslocam a superfície: fiapos embaixo, couve-flor em cima
  F n1=tri(D16,ND,tx/e,Y/e,z/e-P.evo*2.2f)-.52f; F k=n1*(2*q-1);
  F am=P.erosao*.62f; s+=am*(1.f+.3f*(gd-1.f))*k;
  if(fino){ F e2=e*.29f; F n2=tri(D16,ND,tx/e2+n1*.5f,Y/e2-n1*.5f,z/e2-P.evo*5.f)-.52f; s+=am*.50f*(1.f+.6f*(gd-1.f))*n2*(2*q-1);
    if(fino>1){ F e3=e2*.55f; F n3=tri(D16,ND,tx/e3,Y/e3,z/e3-P.evo*9.f)-.52f; s+=am*.22f*n3; } }
  F d=remap(s*hg,lim,1.f,0.f,1.f)*(1.f+.6f*(gd-1.f)); if(d<=0) return 0;
  d=min(1.f,d*1.9f/max(.25f,c)*.35f); return d*(.30f+.70f*d)*P.dens*(.50f+.80f*h); }
static inline F dens(const Par&P,F x,F y,F z,int fino,F gd=1.f){ F h=(z-P.base)/(P.topo-P.base); if(h<=0||h>=1) return 0; Col q; return coluna(P,x,y,q)?corpo(P,q.w,q.c,q.X,q.Y,z,fino,gd):0; }
static inline bool perto(const Par&P,F x,F y,F z){       // teste barato: pode haver nuvem aqui?
  F h=(z-P.base)/(P.topo-P.base); if(h<=0||h>=1) return false; F X=x+P.vx,Y=y+P.vy; F w=bi(CLIMA,NW,X/P.clima,Y/P.clima);
  F c=min(1.f,max(0.f,P.cob+(w-.5f)*1.5f)); if(c<=.001f) return false; F tp=.32f+.68f*w; F hg=sst(0.f,.10f,h)*(1-sst(tp*.35f,tp,h)); hg=hg*(1-P.estrato)+P.estrato*sst(0.f,.25f,h)*(1-sst(.55f,1.f,h));
  torce(X,Y); return tri(B16,NB,X/P.escala,Y/P.escala,z/(P.escala*.72f)-P.evo)*hg>1-c-P.erosao*.46f; }
static inline F hg(F c,F g){ F k=1+g*g-2*g*c; return (1-g*g)/(4*PI*k*sqrtf(k)); }
static inline F entra(F oz,F el,F alt){            // distância (km) até a altitude alt para seno de elevação el
  F r0=RT+oz,r1=RT+alt,b=r0*el,c=r0*r0-r1*r1,d=b*b-c; return d<0?-1:(-b+sqrtf(d)); }

// nuvem alta e fina, por cima do que sobrou de T; fecha o pixel
static inline void fecha(const Par&P,F dx,F dy,F dz,F c,F T,F S,F A,F D,F Dw,F*o){
    if(P.cirro>0){ F t=entra(0,dz,8.5f); F x=(dx*t+P.vx*.55f)/46.f,y=(dy*t+P.vy*.55f)/46.f; F q=bi(CIRRO,NC,x*.62f+y*.30f,y*1.35f-x*.35f);
      F e=1-expf(-P.cirro*q*q*1.6f*min(2.5f,.35f/(dz+.12f)+.55f)); F f=T*e; o[4]=f*(.75f*hg(c,.72f)+.25f*hg(c,-.1f)+.012f); T*=1-e*.80f; A+=f*.55f; if(Dw<1e-4f){D+=f*t;Dw+=f;} }
    o[0]=T;o[1]=S;o[2]=A;o[3]=Dw>0?D/Dw:0; }

#ifdef LARGO
// ---- 16 raios por vez. As funções têm o nome e a conta das de um raio só; M diz quais raios valem
typedef __m512 V; typedef __m512i I; typedef __mmask16 M;
static inline V v1(F a){ return _mm512_set1_ps(a); }
static inline I i1(int a){ return _mm512_set1_epi32(a); }
static inline V pis(V x){ return _mm512_roundscale_ps(x,_MM_FROUND_TO_NEG_INF|_MM_FROUND_NO_EXC); }
static inline V mn(V a,V b){ return _mm512_min_ps(a,b); }
static inline V mx(V a,V b){ return _mm512_max_ps(a,b); }
static inline V l01(V x){ return mn(v1(1.f),mx(v1(0.f),x)); }
static inline M gt(V a,V b){ return _mm512_cmp_ps_mask(a,b,_CMP_GT_OQ); }
static inline M ge(V a,V b){ return _mm512_cmp_ps_mask(a,b,_CMP_GE_OQ); }
static inline V se(M m,V a,V b){ return _mm512_mask_blend_ps(m,b,a); }
static inline V sst(V a,V b,V x){ V t=l01((x-a)/(b-a)); return t*t*(3.f-2.f*t); }
static inline V sst(F a,F b,V x){ V t=l01((x-a)*(1.f/(b-a))); return t*t*(3.f-2.f*t); }
static inline V ex(V x){ x=mx(x,v1(-87.f)); V n=_mm512_roundscale_ps(x*1.44269504f,_MM_FROUND_TO_NEAREST_INT|_MM_FROUND_NO_EXC), r=x-n*.693147181f;
  return _mm512_scalef_ps(1.f+r*(1.f+r*(.5f+r*(.166666667f+r*(.0416666667f+r*.00833333333f)))),n); }
static inline V sen(V x){ x=x*.15915494f; x=x-pis(x+.5f); V a=_mm512_abs_ps(x), s=_mm512_and_ps(x,v1(-0.f)); x=se(gt(a,v1(.25f)),_mm512_or_ps(.5f-a,s),x); V y=x*x;
  return x*(6.28318531f+y*(-41.3417022f+y*(81.6052493f+y*(-76.7058597f+y*42.0586939f)))); }
static inline I hsh(I x){ x=_mm512_xor_si512(x,_mm512_srli_epi32(x,16)); x=_mm512_mullo_epi32(x,i1(0x7feb352d)); x=_mm512_xor_si512(x,_mm512_srli_epi32(x,15)); x=_mm512_mullo_epi32(x,i1((int)0x846ca68b)); return _mm512_xor_si512(x,_mm512_srli_epi32(x,16)); }
static inline V par(I idx,const uint16_t*d,M m,V c){                                     // valor e vizinho seguinte numa leitura só, já interpolados
  I g=_mm512_mask_i32gather_epi32(_mm512_setzero_si512(),m,idx,d,2); V a=_mm512_cvtepi32_ps(_mm512_and_si512(g,i1(0xffff))), b=_mm512_cvtepi32_ps(_mm512_srli_epi32(g,16)); return a+(b-a)*c; }
template<int L> static inline V tri(const uint16_t*d,V x,V y,V z,M m){ const F n=1<<L; const I u=i1((1<<L)-1), um=i1(1);
  x=(x-pis(x))*n; y=(y-pis(y))*n; z=(z-pis(z))*n; I i=_mm512_cvttps_epi32(x),j=_mm512_cvttps_epi32(y),k=_mm512_cvttps_epi32(z);
  V a=x-_mm512_cvtepi32_ps(i), b=y-_mm512_cvtepi32_ps(j), c=z-_mm512_cvtepi32_ps(k); i=_mm512_and_si512(i,u); j=_mm512_and_si512(j,u); k=_mm512_and_si512(k,u);
  I ii=_mm512_slli_epi32(_mm512_and_si512(_mm512_add_epi32(i,um),u),L), jj=_mm512_and_si512(_mm512_add_epi32(j,um),u); i=_mm512_slli_epi32(i,L);
  auto en=[&](I r,I q){ I s=_mm512_add_epi32(r,q); return _mm512_add_epi32(_mm512_add_epi32(_mm512_slli_epi32(s,L),s),k); };
  V p=par(en(i,j),d,m,c), q=par(en(i,jj),d,m,c), r=par(en(ii,j),d,m,c), s=par(en(ii,jj),d,m,c); p=p+(q-p)*b; r=r+(s-r)*b; return (p+(r-p)*a)*(1.f/65535.f); }
static inline V clima(V x,V y,M m){ const F n=NW; const I u=i1(NW-1);
  x=(x-pis(x))*n; y=(y-pis(y))*n; I i=_mm512_cvttps_epi32(x),j=_mm512_cvttps_epi32(y); V a=x-_mm512_cvtepi32_ps(i), b=y-_mm512_cvtepi32_ps(j); i=_mm512_and_si512(i,u); j=_mm512_and_si512(j,u);
  I ii=_mm512_and_si512(_mm512_add_epi32(i,i1(1)),u); auto en=[&](I r){ return _mm512_add_epi32(_mm512_add_epi32(_mm512_slli_epi32(r,9),r),j); };
  V p=par(en(i),CV.data(),m,b), q=par(en(ii),CV.data(),m,b); return (p+(q-p)*a)*(1.f/65535.f); }
static inline void torce(V&X,V&Y){ V a=X*.8192f-Y*.5736f+1.5f*sen(Y*.173f+1.f)+.9f*sen(X*.117f+2.f), b=X*.5736f+Y*.8192f+1.5f*sen(X*.151f)+.9f*sen(Y*.131f+4.f); X=a; Y=b; }
struct Col16 { V w,c,X,Y; };
static inline M coluna(const Par&P,V x,V y,Col16&q,M m){
  V X=x+P.vx,Y=y+P.vy; F e=1.f/P.clima; q.w=clima(X*e,Y*e,m); q.c=l01(P.cob+(q.w-.5f)*1.5f); torce(X,Y); q.X=X; q.Y=Y; return m&gt(q.c,v1(.001f)); }
static inline V perfil(const Par&P,V w,V h){ V tp=.32f+.68f*w, g=sst(0.f,.10f,h)*(1.f-sst(tp*.35f,tp,h));
  return P.estrato>0?g*(1.f-P.estrato)+P.estrato*sst(0.f,.25f,h)*(1.f-sst(.55f,1.f,h)):g; }
static inline V corpo(const Par&P,V w,V c,V X,V Y,V z,int fino,V gd,M m){                  // igual à de um raio: zero onde não há nuvem
  const V o=v1(0.f); V h=(z-P.base)*(1.f/(P.topo-P.base)); m&=gt(h,o)&gt(v1(1.f),h); if(!m) return o;
  V g=perfil(P,w,h), lim=1.f-c; const F er=P.erosao*.52f; m&=ge((1.f+er)*g,lim); if(!m) return o;
  F e=1.f/P.escala; V s=tri<7>(BV.data(),X*e,Y*e,z*(e/.72f)-P.evo,m); m&=ge((s+er)*g,lim); if(!m) return o;
  V q=2.f*mn(h*3.f,v1(1.f))-1.f, tx=X+P.evo*.9f; e/=.21f; V n1=tri<6>(DV.data(),tx*e,Y*e,z*e-P.evo*2.2f,m)-.52f; F am=P.erosao*.62f; s=s+am*(1.f+.3f*(gd-1.f))*n1*q;
  if(fino){ e/=.29f; V n2=tri<6>(DV.data(),tx*e+n1*.5f,Y*e-n1*.5f,z*e-P.evo*5.f,m)-.52f; s=s+am*.50f*(1.f+.6f*(gd-1.f))*n2*q;
    if(fino>1){ e/=.55f; V n3=tri<6>(DV.data(),tx*e,Y*e,z*e-P.evo*9.f,m)-.52f; s=s+am*.22f*n3; } }
  V d=(s*g-lim)/(1.f-lim)*(1.f+.6f*(gd-1.f)); m&=gt(d,o); d=mn(v1(1.f),d*(1.9f*.35f)/mx(v1(.25f),c));
  return _mm512_maskz_mov_ps(m,d*(.30f+.70f*d)*P.dens*(.50f+.80f*h)); }
static inline M perto(const Par&P,V x,V y,V z,M m){ const V o=v1(0.f);
  V h=(z-P.base)*(1.f/(P.topo-P.base)); m&=gt(h,o)&gt(v1(1.f),h); if(!m) return 0; V X=x+P.vx,Y=y+P.vy; F e=1.f/P.clima; V w=clima(X*e,Y*e,m), c=l01(P.cob+(w-.5f)*1.5f);
  m&=gt(c,v1(.001f)); if(!m) return 0; V g=perfil(P,w,h), lim=1.f-c-P.erosao*.46f; m&=gt(g,lim); if(!m) return 0;
  torce(X,Y); e=1.f/P.escala; return m&gt(tri<7>(BV.data(),X*e,Y*e,z*(e/.72f)-P.evo,m)*g,lim); }
static inline V hg(V c,F g){ V k=1.f+g*g-2.f*g*c; return ((1.f-g*g)/(4.f*PI))/(k*_mm512_sqrt_ps(k)); }
static inline V entra(V el,F alt){ F c=RT*RT-(RT+alt)*(RT+alt); V b=RT*el; return _mm512_sqrt_ps(b*b-c)-b; }

// dirs: n x 3 (referencial da cena, z para cima). saída n x 5: T, sol, ambiente, distância, cirro
extern "C" void nuvens(const F*dirs,const uint8_t*masc,int n,const F*par,const F*sol,F*out,int passos,uint32_t sem){
  Par P=*(const Par*)par; const F lx=sol[0],ly=sol[1],lz=sol[2],q100=100.f/passos,ih=1.f/(P.topo-P.base);
  std::vector<int> L; L.reserve(n+16); for(int i=0;i<n;i++){ if(masc[i]) L.push_back(i); else { F*o=out+i*5; o[0]=1;o[1]=o[2]=o[3]=o[4]=0; } }
  const int N=L.size();
  #pragma omp parallel for schedule(dynamic,32)
  for(int p=0;p<(N+15)/16;p++){
    alignas(64) F a[8][16]; alignas(64) int id[16]; const int m0=min(16,N-p*16);
    for(int q=0;q<16;q++){ int i=id[q]=L[min(N-1,p*16+q)]; a[0][q]=dirs[3*i]; a[1][q]=dirs[3*i+1]; a[2][q]=max(.004f,dirs[3*i+2]); }
    const V dx=_mm512_load_ps(a[0]),dy=_mm512_load_ps(a[1]),dz=_mm512_load_ps(a[2]),zero=v1(0.f),um=v1(1.f); const I ii=_mm512_load_si512(id);
    const V c=dx*lx+dy*ly+dz*lz; V T=um,S=zero,A=zero,D=zero,Dw=zero;
    if(P.cob>-.4f){
      const V t0=entra(dz,P.base), t1=mn(entra(dz,P.topo),v1(70.f)); M viva=((1u<<m0)-1)&gt(t1,t0);
      const V jit=_mm512_cvtepi32_ps(_mm512_and_si512(hsh(_mm512_add_epi32(hsh(ii),i1(sem))),i1(0xffff)))*(1.f/65536.f);
      V ph[4]; F ga=1; for(int q=0;q<4;q++){ ph[q]=.70f*hg(c,.80f*ga)+.30f*hg(c,-.22f*ga); ga*=.55f; }
      V t=t0+jit*.05f*(1.f+t0*.25f),li=zero,tl=v1(-1.f); M dentro=0; I vaz=_mm512_setzero_si512(),np=vaz; const I u1=i1(1),lote=i1(900); Col16 q,ql;
      for(;;){
        viva&=gt(t1,t)&_mm512_cmplt_epi32_mask(np,lote);
        for(M f=viva&~dentro;f;f=viva&~dentro){                  // no ar limpo: passos largos até todos os raios acharem nuvem
          np=_mm512_mask_add_epi32(np,f,np,u1); V dc=q100*(.045f+t*.0125f); M s=perto(P,dx*t,dy*t,dz*t+t*t*(.5f/RT),f);
          V v=t-dc*.76f*(.5f+.5f*jit); v=se(gt(t0,v),t0+jit*dc*.24f,v); t=_mm512_mask_mov_ps(_mm512_mask_add_ps(t,f&~s,t,dc),s,v);
          vaz=_mm512_mask_mov_epi32(vaz,s,_mm512_setzero_si512()); dentro|=s; viva&=(M)~f|(gt(t1,t)&_mm512_cmplt_epi32_mask(np,lote)); }
        if(!viva) break;
        np=_mm512_mask_add_epi32(np,viva,np,u1); const V df=q100*.24f*(.045f+t*.0125f), x=dx*t,y=dy*t,z=dz*t+t*t*(.5f/RT);
        const V gd=2.f-sst(3.f,11.f,t); M m=coluna(P,x,y,q,viva); const V d=m?corpo(P,q.w,q.c,q.X,q.Y,z,2,gd,m):zero; const M ch=viva&gt(d,zero), vz=viva&~ch;
        vaz=_mm512_mask_add_epi32(_mm512_mask_mov_epi32(vaz,ch,_mm512_setzero_si512()),vz,vaz,u1); dentro&=~(vz&_mm512_cmpgt_epi32_mask(vaz,i1(5))); t=_mm512_mask_add_ps(t,vz,t,df*.75f);
        if(!ch) continue;
        const M lu=ch&(gt(t-tl,df*.8f)|gt(zero,tl));
        if(lu){ tl=_mm512_mask_mov_ps(tl,lu,t); V tau=zero; static const F pl[6]={.045f,.11f,.23f,.44f,.80f,1.35f};   // luz do sol a cada passo inteiro; nos meios-passos vale a anterior
          if(lz>-.09f){ const V jl=_mm512_cvtepi32_ps(_mm512_and_si512(hsh(_mm512_add_epi32(hsh(_mm512_add_epi32(_mm512_mullo_epi32(ii,i1(7)),np)),i1(sem))),i1(0xffff)))*(1.f/65536.f);
            coluna(P,x+lx,y+ly,ql,lu); const V jw=ql.w-q.w,jx=ql.X-q.X,jy=ql.Y-q.Y; M at=lu; F s0=0;       // clima e torção variam devagar: interpola ao longo de 1 km de raio
            for(int k=0;k<6&&at;k++){ const F ds=pl[k]-s0; const V e=s0+ds*(.35f+.3f*jl); s0=pl[k]; const V w=q.w+jw*e, cc=l01(P.cob+(w-.5f)*1.5f); const M mk=at&gt(cc,v1(.001f)); if(!mk) continue;
              tau=_mm512_mask_add_ps(tau,mk,tau,mn(corpo(P,w,cc,q.X+jx*e,q.Y+jy*e,z+max(lz,.02f)*e,k<3?1:0,gd,mk),v1(26.f))*(ds*(k<3?1.f:.75f))); at&=~gt(tau,v1(14.f)); } }
          V l=zero; F aa=1,b=1; for(int k=0;k<4;k++){ l=l+aa*ex(-tau*b)*ph[k]; aa*=.54f; b*=.40f; } li=_mm512_mask_mov_ps(li,lu,l); }
        const V am=(.20f+.80f*(z-P.base)*ih)*(.45f+.55f*ex(-d*.045f)), w=_mm512_maskz_mov_ps(ch,T*(1.f-ex(-d*df)));
        S=S+w*li; A=A+w*am; D=D+w*t; Dw=Dw+w; T=T-w; const M fim=ch&gt(v1(.012f),T); T=_mm512_mask_mov_ps(T,fim,zero); viva&=~fim; t=_mm512_mask_add_ps(t,ch,t,df*se(gt(T,v1(.35f)),v1(.5f),um)); } }
    _mm512_store_ps(a[3],c); _mm512_store_ps(a[4],T); _mm512_store_ps(a[5],S); _mm512_store_ps(a[6],A); _mm512_store_ps(a[7],D); alignas(64) F w[16]; _mm512_store_ps(w,Dw);
    for(int q=0;q<m0;q++) fecha(P,a[0][q],a[1][q],a[2][q],a[3][q],a[4][q],a[5][q],a[6][q],a[7][q],w[q],out+id[q]*5); } }
#else
extern "C" void nuvens(const F*dirs,const uint8_t*masc,int n,const F*par,const F*sol,F*out,int passos,uint32_t sem){
  Par P=*(const Par*)par; F lx=sol[0],ly=sol[1],lz=sol[2];
  #pragma omp parallel for schedule(dynamic,512)
  for(int i=0;i<n;i++){
    F*o=out+i*5; o[0]=1;o[1]=o[2]=o[3]=o[4]=0; if(!masc[i]) continue;
    F dx=dirs[3*i],dy=dirs[3*i+1],dz=dirs[3*i+2]; if(dz<.004f) dz=.004f;
    F c=dx*lx+dy*ly+dz*lz; F T=1,S=0,A=0,D=0,Dw=0;
    if(P.cob>-.4f){
      F t0=entra(0,dz,P.base),t1=entra(0,dz,P.topo); t1=min(t1,70.f);
      if(t1>t0){
        F jit=(hsh(hsh(i)+sem)&0xffff)/65536.f;
        F ph[4],ga=1; for(int q=0;q<4;q++){ ph[q]=.70f*hg(c,.80f*ga)+.30f*hg(c,-.22f*ga); ga*=.55f; }
        F t=t0+jit*.05f*(1+t0*.25f); bool dentro=false; int vaz=0,np=0; F li=0,tl=-1; Col q,ql; F q100=100.f/passos;
        while(t<t1 && np++<900){
          F dc=q100*(.045f+t*.0125f), df=dc*.24f; F x=dx*t,y=dy*t,z=dz*t+t*t/(2*RT);
          if(!dentro){ if(perto(P,x,y,z)){ dentro=true; vaz=0; t-=dc*.76f*(.5f+.5f*jit); if(t<t0) t=t0+jit*df; continue; } t+=dc; continue; }
          F gd=1.f+(1.f-sst(3.f,11.f,t)); F d=coluna(P,x,y,q)?corpo(P,q.w,q.c,q.X,q.Y,z,2,gd):0; if(d<=0){ if(++vaz>5) dentro=false; t+=df*.75f; continue; } vaz=0;
          if(t-tl>df*.8f||tl<0){ tl=t;                            // luz do sol a cada passo inteiro; nos meios-passos vale a anterior
            F tau=0,s0=0,jl=(hsh(hsh(i*7+np)+sem)&0xffff)/65536.f; static const F pl[6]={.045f,.11f,.23f,.44f,.80f,1.35f};
            if(lz>-.09f){ bool tem=coluna(P,x+lx,y+ly,ql); F jw=ql.w-q.w,jx=ql.X-q.X,jy=ql.Y-q.Y;       // clima e torção variam devagar: interpola ao longo de 1 km de raio
              if(!tem){ F X=x+lx+P.vx,Y=y+ly+P.vy; torce(X,Y); jx=X-q.X; jy=Y-q.Y; }
              for(int k=0;k<6;k++){ F s=pl[k],ds=s-s0; F e=s0+ds*(.35f+.3f*jl); s0=s; F w=q.w+jw*e,c=min(1.f,max(0.f,P.cob+(w-.5f)*1.5f)); if(c<=.001f) continue;
                F v=corpo(P,w,c,q.X+jx*e,q.Y+jy*e,z+max(lz,.02f)*e,k<3?1:0,gd); tau+=min(v,26.f)*ds*(k<3?1.f:.75f); if(tau>14) break; } }
            li=0; F a=1,b=1; for(int k=0;k<4;k++){ li+=a*expf(-tau*b)*ph[k]; a*=.54f; b*=.40f; } }
          F h=(z-P.base)/(P.topo-P.base); F am=(.20f+.80f*h)*(.45f+.55f*expf(-d*.045f));
          F al=1-expf(-d*df); S+=T*al*li; A+=T*al*am; D+=T*al*t; Dw+=T*al; T*=1-al; if(T<.012f){T=0;break;} t+=df*(T>.35f?.5f:1.f); } } }
    fecha(P,dx,dy,dz,c,T,S,A,D,Dw,o); } }
#endif

// sombra das nuvens em pontos do chão (km). saída: transmitância 0..1
extern "C" void sombra(const F*xy,int n,const F*par,const F*sol,F*out){
  Par P=*(const Par*)par; F lz=max(sol[2],.07f);
  #pragma omp parallel for schedule(static)
  for(int i=0;i<n;i++){ F tau=0; const int m=9; F t0=P.base/lz,t1=P.topo/lz,dt=(t1-t0)/m;
    if(P.cob>-.4f) for(int k=0;k<m;k++){ F t=t0+(k+.5f)*dt; tau+=dens(P,xy[2*i]+sol[0]*t,xy[2*i+1]+sol[1]*t,lz*t,0)*min(dt,.9f); if(tau>8)break; }
    out[i]=.06f+.94f*expf(-tau*.55f); } }

// neblina: extinção ao longo do raio até a profundidade d (m). Densidade exponencial em altura com ruído advectado.
// saída n x 2: transmitância, distância média da neblina
extern "C" void neblina(const F*cam,const F*dirs,const F*dist,int n,F ro,F z0,F H,F esc,F vx,F vy,F evo,F contraste,F*out,uint32_t sem){
  #pragma omp parallel for schedule(dynamic,1024)
  for(int i=0;i<n;i++){ F d=min(dist[i],9000.f),dx=dirs[3*i],dy=dirs[3*i+1],dz=dirs[3*i+2]; F tau=0,w=0; const int m=26; F ja=(hsh(hsh(i)+sem)&0xffff)/65536.f,ant=0;
    for(int k=0;k<m;k++){ F u=(k+ja)/m; F t=d*u*u; F dt=t-ant; ant=t; F x=cam[0]+dx*t,y=cam[1]+dy*t,z=cam[2]+dz*t;
      F e=expf(-max(0.f,z-z0)/H); if(e<1e-4f) continue;
      F r=tri(B16,NB,(x+vx)/esc,(y+vy)/esc,z/(esc*.35f)-evo)*.68f+tri(B16,NB,(x+vx*1.6f)/(esc*.31f),(y+vy*1.6f)/(esc*.31f),z/(esc*.14f)-evo*2.f)*.32f;
      F q=max(0.f,1+contraste*(r*2-1)); F a=ro*e*q*dt; tau+=a; w+=a*t; }
    out[2*i]=expf(-tau); out[2*i+1]=tau>0?w/tau:0; } }

// a mesma neblina em fatias de profundidade: espessura óptica acumulada de cada raio até cada distância ds[0..K-1] (saída n x K).
// Depois cada pixel consulta a fatia da sua distância exata, então fio, poste e folha próximos ficam nítidos na frente da névoa.
extern "C" void neblina_fatias(const F*cam,const F*dirs,int n,const F*ds,int K,F ro,F z0,F H,F esc,F vx,F vy,F evo,F contraste,F*out,uint32_t sem){
  #pragma omp parallel for schedule(dynamic,256)
  for(int i=0;i<n;i++){ F dx=dirs[3*i],dy=dirs[3*i+1],dz=dirs[3*i+2],tau=0,ini=0; const int m=3; F ja=(hsh(hsh(i)+sem)&0xffff)/65536.f;
    for(int k=0;k<K;k++){ F dt=(ds[k]-ini)/m;
      for(int j=0;j<m;j++){ F t=ini+dt*(j+ja); F x=cam[0]+dx*t,y=cam[1]+dy*t,z=cam[2]+dz*t;
        F e=expf(-max(0.f,z-z0)/H); if(e<1e-4f) continue;
        F r=tri(B16,NB,(x+vx)/esc,(y+vy)/esc,z/(esc*.35f)-evo)*.68f+tri(B16,NB,(x+vx*1.6f)/(esc*.31f),(y+vy*1.6f)/(esc*.31f),z/(esc*.14f)-evo*2.f)*.32f;
        tau+=ro*e*max(0.f,1+contraste*(r*2-1))*dt; }
      out[i*K+k]=tau; ini=ds[k]; } } }
