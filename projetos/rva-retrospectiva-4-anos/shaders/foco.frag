// profundidade de campo (coleta em espiral áurea, meia resolução); alfa = círculo de confusão
// o que está atrás nunca borra por cima do que está na frente: a borda de um objeto em foco fica limpa contra o fundo desfocado
in vec2 uv; uniform sampler2D T,Z; uniform float perto,longe,foco,abertura,aspecto; out vec4 o;
float prof(vec2 u){ float z=texture(Z,u).r*2.-1.; return 2.*perto*longe/(longe+perto-z*(longe-perto)); }
float coc(float d){ return clamp(abs(1.-foco/d)*abertura,0.,.014); }
void main(){ float d0=prof(uv),c0=coc(d0); vec3 s=texture(T,uv).rgb; float w=1.,raio=c0;
  for(int i=0;i<16;i++){ float b=.3927*float(i),r=i%2==0?.0045:.0095; float d=prof(uv+vec2(cos(b),sin(b)*aspecto)*r),c=coc(d); if(d<d0*.985 && c>r*.8) raio=max(raio,c); }      // desfoque do primeiro plano avança sobre quem está atrás
  float a=6.28*fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(.06711056,.00583715))));
  if(raio>.0007) for(int i=1;i<26;i++){ float r=sqrt(float(i)/25.); a+=2.39996; vec2 u=uv+vec2(cos(a),sin(a)*aspecto)*r*raio; float d=prof(u),ci=coc(d); if(d>d0*1.015) ci=min(ci,c0);
    float k=smoothstep(r*raio*.6-.0004,r*raio+.0004,ci); vec3 q=min(texture(T,u).rgb,vec3(9.)); k*=1.+dot(q,vec3(.18)); s+=q*k; w+=k; }
  o=vec4(s/w,max(c0,raio*.6)); }
