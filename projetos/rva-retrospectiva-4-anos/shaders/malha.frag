in vec3 wp,nn,cor; in vec2 uv; in vec4 mt; in float ao;
uniform vec3 olho,tinta,ceu,solo,caixaA,caixaB,emissao; uniform float usaTinta,metal,rugoso,alfa,neblina,brilho; uniform vec3 corNeblina;
uniform vec3 Lp[6],Lc[6]; uniform int nL;
out vec4 o;
// estúdio analítico: softboxes cujas bordas amolecem com a rugosidade
float caixa(vec3 d,vec3 n,vec3 t,vec2 s,float r){ float k=dot(d,n); if(k<=0.) return 0.; vec3 b=cross(n,t); vec2 p=vec2(dot(d,t),dot(d,b))/k; vec2 e=vec2(.03+r*1.3);
  vec2 q=smoothstep(s+e,s-e,abs(p)); return q.x*q.y; }
vec3 ambiente(vec3 d,float r){
  vec3 c=mix(solo,ceu,smoothstep(-.35-r*.6,.55+r*.6,d.z));
  c+=caixaA*2.6*caixa(d,normalize(vec3(-.75,-.75,.75)),normalize(vec3(1,-1,0)),vec2(.38,.75),r);
  c+=caixaB*2.0*caixa(d,normalize(vec3(.95,-.35,.35)),normalize(vec3(.35,.95,0)),vec2(.22,1.1),r);
  c+=(caixaA+caixaB)*.8*caixa(d,vec3(0,0,1),vec3(1,0,0),vec2(1.6,.25),r);
  c+=caixaB*.9*caixa(d,normalize(vec3(.2,1.,.25)),vec3(1,0,0),vec2(1.4,.12),r);
  c+=(caixaA*.75+caixaB*.35)*caixa(d,normalize(vec3(-.28,-1.,.22)),normalize(vec3(1,-.28,0)),vec2(.34,.5),r+.25);
  c+=caixaB*.35*caixa(d,normalize(vec3(.55,-1.,-.05)),normalize(vec3(1,.55,0)),vec2(.12,1.),r+.12);
  return c; }
void main(){
  vec3 N=normalize(nn),V=normalize(olho-wp); if(dot(N,V)<0.) N=-N;
  vec3 base=mix(cor,tinta,usaTinta); float me=metal<0.?mt.x:metal, ro=clamp(rugoso<0.?mt.y:rugoso,.05,1.);
  vec3 R=reflect(-V,N); float nv=clamp(dot(N,V),.001,1.); vec3 F0=mix(vec3(.04),base,me);
  vec3 F=F0+(max(vec3(1.-ro),F0)-F0)*pow(1.-nv,5.);
  float oc=mix(1.,ao,.92), os=clamp(pow(nv+ao,2.*ro+.3)-1.+ao,0.,1.);
  vec3 dif=ambiente(N,1.)*base*(1.-me)*.55*oc, esp=ambiente(R,ro)*F*os;
  vec3 coat=ambiente(R,.05)*(.04+.96*pow(1.-nv,5.))*mt.w*os;
  for(int i=0;i<nL;i++){ vec3 l=Lp[i]-wp; float d2=dot(l,l); l/=sqrt(d2); vec3 h=normalize(l+V); float nl=max(dot(N,l),0.),nh=max(dot(N,h),0.);
    float a=ro*ro+.002; float dd=max(min(nh,1.)*min(nh,1.)*(a*a-1.)+1.,1e-4), D=a*a/(3.1416*dd*dd); vec3 lc=Lc[i]/(1.+d2);
    dif+=base*(1.-me)*lc*(nl*.9+.1)*oc; esp+=F*lc*min(D,24.)*nl*.35*os; }
  vec3 c=(dif+esp+coat)*brilho+base*mt.z+emissao;
  float f=1.-exp(-neblina*distance(olho,wp)); o=vec4(mix(c,corNeblina,f),alfa);
}
