in vec2 uv; in vec3 wp,nn;
uniform sampler2D T,T2; uniform vec3 olho,corNeblina,tinta,caixaA; uniform vec2 tam,res; uniform vec4 janela;   // janela: recorte uv (x,y,w,h)
uniform float t,alfa,brilho,raio,neblina,chiado,ligar,mistura,borda,satura,dissolve,semente; uniform int modo;
out vec4 o;
float cantos(vec2 p,vec2 b,float r){ vec2 q=abs(p)-b+r; return length(max(q,0.))+min(max(q.x,q.y),0.)-r; }
vec3 amostra(vec2 u){ vec2 v=janela.xy+vec2(u.x,1.-u.y)*janela.zw; vec3 a=texture(T,v).rgb; if(mistura>0.) a=mix(a,texture(T2,v).rgb,mistura); return a; }
void main(){
  vec2 p=(uv-.5)*tam; float d=cantos(p,tam*.5,raio), aa=fwidth(d); float m=1.-smoothstep(-aa,aa*.2,d); if(m*alfa<.004) discard;
  vec2 u=uv; vec3 c; vec3 V=normalize(olho-wp),N=normalize(nn); float nv=abs(dot(N,V));
  if(modo==1){                                             // cinescópio: varredura, máscara de fósforo, chiado e liga/desliga
    vec2 q=u-.5; u=.5+q*(1.+.14*dot(q,q))/1.07;
    float lg=clamp(ligar,0.,1.), ay=mix(.004,1.,smoothstep(.35,1.,lg)), ax=mix(.02,1.,smoothstep(.0,.45,lg));
    vec2 z=vec2(q.x/ax,q.y/ay); float dentro=step(abs(z.x),.5)*step(abs(z.y),.5); u=lg<1.?z+.5:u;
    float rola=smoothstep(.02,.0,abs(fract(u.y-t*.13)-.5)-.46)*.05; u.x+=(ruido(vec2(u.y*220.,t*40.))-.5)*.0022*(1.+chiado*14.);
    c=vec3(amostra(u+vec2(.0016,0)).r,amostra(u).g,amostra(u-vec2(.0016,0)).b); c=lin(c);
    float ch=chiadoRnd(floor(u*vec2(360,270)),floor(t*30.),semente); c=mix(c,vec3(ch*ch*1.05),chiado);
    float ny=u.y*262., fy=clamp(fwidth(ny)*1.3,0.,1.), nx=u.x*640., fx=clamp(fwidth(nx)*.8,0.,1.);
    c*=mix(.72+.56*pow(sin(ny*3.14159),2.),1.,fy); vec3 mk=.75+.75*vec3(step(fract(nx/3.),.33),step(.33,fract(nx/3.))*step(fract(nx/3.),.66),step(.66,fract(nx/3.)));
    c*=mix(mk,vec3(1.),fx); c+=rola; c*=1.-.55*pow(length(q)*1.25,3.); c*=dentro*mix(5.,1.,smoothstep(.5,1.,lg));
    if(lg<=0.) c=vec3(0);
    c+=vec3(.006,.007,.009);
  } else {
    c=lin(amostra(u));
    if(chiado>0.) c=mix(c,vec3(pow(chiadoRnd(floor(u*vec2(320,180)),floor(t*30.),semente),2.)),chiado);
    if(modo==2){ float ny=u.y*res.y*.5; c*=mix(.9+.2*step(.5,fract(ny)),1.,clamp(fwidth(ny)*1.5,0.,1.)); }          // LED
    if(modo==4&&semente>0.){ vec2 k=(u-res)*vec2(1.7778,1.); float d=dot(k,k); c+=c*tinta*semente*smoothstep(.03,.16,d)/(.10+d); }                   // placa do quarto: a luz da TV vaza para a sala
    if(modo==3){ float g=fbm(u*res*.18)*.12+.92; c*=g; }                                                          // papel
  }
  c=mix(vec3(dot(c,vec3(.2126,.7152,.0722))),c,satura)*(modo==4?vec3(1.):tinta)*brilho;
  if(borda>0.){ float b=smoothstep(borda+aa,borda,-d); c=mix(c,vec3(.9,.94,1.)*1.15,b); }
  if(modo<3){ vec3 R=reflect(-V,N); float s=smoothstep(.0,.35,.32-abs(R.x+.35-R.z*.4))*smoothstep(-.1,.6,R.z); c+=caixaA*s*.035+pow(max(1.-nv,0.),4.)*caixaA*.12; }
  float al=alfa;
  if(dissolve>0.){ float n=fbm(uv*vec2(26,15)+semente)*1.35; float k=smoothstep(dissolve-.02,dissolve+.02,n); al*=k; c+=vec3(1.,.55,.2)*4.*(1.-smoothstep(0.,.06,n-dissolve))*k; if(al<.004) discard; }
  float f=1.-exp(-neblina*distance(olho,wp)); o=vec4(mix(c,corNeblina,f),al*m);
}
