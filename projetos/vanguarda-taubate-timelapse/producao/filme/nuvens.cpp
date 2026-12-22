// Nuvens volumétricas (ray marching), sombra das nuvens no chão e neblina rasteira.
// g++ -O3 -march=native -ffast-math -fopenmp -shared -fPIC -o libnuvens.so nuvens.cpp
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
using std::max; using std::min;
typedef float F;
static const F PI = 3.14159265f;
static std::vector<F> BASE, DET, CLIMA, CIRRO;
static std::vector<uint16_t> B16, D16;            // BASE e DET em 16 bits: metade da memória, menos espera pelo cache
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

// dirs: n x 3 (referencial da cena, z para cima). saída n x 5: T, sol, ambiente, distância, cirro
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
    if(P.cirro>0){ F t=entra(0,dz,8.5f); F x=(dx*t+P.vx*.55f)/46.f,y=(dy*t+P.vy*.55f)/46.f; F q=bi(CIRRO,NC,x*.62f+y*.30f,y*1.35f-x*.35f);
      F e=1-expf(-P.cirro*q*q*1.6f*min(2.5f,.35f/(dz+.12f)+.55f)); F f=T*e; o[4]=f*(.75f*hg(c,.72f)+.25f*hg(c,-.1f)+.012f); T*=1-e*.80f; A+=f*.55f; if(Dw<1e-4f){D+=f*t;Dw+=f;} }
    o[0]=T;o[1]=S;o[2]=A;o[3]=Dw>0?D/Dw:0; } }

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
