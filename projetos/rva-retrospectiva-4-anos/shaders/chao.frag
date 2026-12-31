in vec3 wp; uniform sampler2D T; uniform vec2 tela; uniform vec3 olho,cor,corNeblina,corGrade; uniform float rugoso,neblina,reflexo,grade,t,ondas; out vec4 o;
void main(){ vec2 s=gl_FragCoord.xy/tela; vec3 V=normalize(olho-wp); float d=distance(olho,wp); float n=fbm(wp.xy*2.2);
  s+=(vec2(ruido(wp.xy*3.+t*ondas),ruido(wp.xy*3.+9.+t*ondas))-.5)*(.004+.02*ondas);
  float lod=rugoso*5.*(.65+.7*n); vec3 r=textureLod(T,s,lod).rgb*.6+textureLod(T,s,lod+1.5).rgb*.4;
  float F=.06+.94*pow(1.-max(V.z,0.),4.); vec3 c=cor*(.8+.4*n)+r*mix(F,1.,.28)*reflexo;
  if(grade>0.){ vec2 g=abs(fract(wp.xy)-.5); vec2 w=fwidth(wp.xy)*1.2; float l=max(smoothstep(.5-w.x-.008,.5,g.x),smoothstep(.5-w.y-.008,.5,g.y)); c+=corGrade*l*grade*exp(-d*.12); }
  float f=1.-exp(-neblina*d); o=vec4(mix(c,corNeblina,f),1.-smoothstep(12.,48.,d)); }
