// profundidade de campo (coleta em espiral áurea, meia resolução); alfa = círculo de confusão
in vec2 uv; uniform sampler2D T,Z; uniform float perto,longe,foco,abertura,aspecto; out vec4 o;
float coc(vec2 u){ float z=texture(Z,u).r*2.-1.; float d=2.*perto*longe/(longe+perto-z*(longe-perto)); return clamp(abs(1.-foco/d)*abertura,0.,.014); }
void main(){ float c0=coc(uv); vec3 s=texture(T,uv).rgb; float w=1.; float a=6.28*fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(.06711056,.00583715))));
  float raio=max(c0,max(coc(uv+vec2(.006,0)),coc(uv-vec2(.006,0)))); if(raio>.0007) for(int i=1;i<26;i++){ float r=sqrt(float(i)/25.); a+=2.39996; vec2 u=uv+vec2(cos(a),sin(a)*aspecto)*r*raio; float ci=coc(u); float k=smoothstep(r*raio*.6-.0004,r*raio+.0004,ci);
    vec3 q=min(texture(T,u).rgb,vec3(9.)); k*=1.+dot(q,vec3(.18)); s+=q*k; w+=k; } o=vec4(s/w,max(c0,raio*.6)); }
