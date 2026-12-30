in vec2 uv; in vec3 wp; uniform sampler2D T; uniform vec4 cor,cor2; uniform float macio,corte,arco,arcoX,arcoL,linear,contorno; uniform vec2 px; out vec4 o;
void main(){ if(uv.y>corte) discard; float a=macio>0.?textureLod(T,uv,macio).r:texture(T,uv).r;
  if(contorno>0.){ float m=0.; for(int i=0;i<8;i++){ float k=float(i)*.7854; m=max(m,texture(T,uv+vec2(cos(k),sin(k))*px*contorno).r); } a=max(0.,m-a); }
  vec3 c=mix(cor.rgb,cor2.rgb,uv.y); if(arco>0.) { vec3 e=espectro(abs(fract((arcoX+uv.x*arcoL)*.5)*2.-1.)); c=mix(c,linear>0.?e:pow(e,vec3(1./2.2)),arco); } a*=cor.a; if(a<.003) discard; o=vec4(linear>0.?lin(c)*linear:c,a); }
