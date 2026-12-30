// utilidades compartilhadas por todos os shaders
float hash1(float n){ return fract(sin(n*91.3458)*47453.5453); }
float chiadoRnd(vec2 p,float q,float s){ uvec3 v=uvec3(ivec3(ivec2(p)+4096,int(q)+int(s*97.)+4096)); v=v*1664525u+1013904223u; v.x+=v.y*v.z; v.y+=v.z*v.x; v.z+=v.x*v.y; v^=v>>16u; v.x+=v.y*v.z; return float(v.x>>8u)/16777215.; }
float hash2(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float ruido(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ return .5*ruido(p)+.25*ruido(p*2.03+7.1)+.125*ruido(p*4.1+3.7); }
vec3 lin(vec3 c){ return c*c*(.305306*c+.682171)+.012523*c; }          // sRGB -> linear (aprox.)
vec3 espectro(float x){                                                 // as dez faixas do V
  vec3 c[10]=vec3[10](vec3(.455,.075,1.),vec3(.318,.561,.996),vec3(.2,.831,.945),vec3(0.,.949,.627),vec3(.482,.988,.176),
    vec3(.996,.914,.071),vec3(1.,.631,.004),vec3(1.,.325,.004),vec3(1.,0.,.086),vec3(.992,0.,.49));
  x=clamp(x,0.,.9999)*9.; int i=int(x); return lin(mix(c[i],c[min(i+1,9)],smoothstep(0.,1.,fract(x)))); }
