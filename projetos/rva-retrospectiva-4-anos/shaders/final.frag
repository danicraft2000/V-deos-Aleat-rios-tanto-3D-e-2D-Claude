in vec2 uv; uniform sampler2D T,B,D,F; uniform vec2 res,rs; uniform float t,grao,vinheta,aberra,bloom,exposicao,satura,fade,clarao,vhs,anamorf,tremor; uniform vec3 corFade,corClarao,sombra,luz; out vec4 o;
vec3 bic(sampler2D S,vec2 u){ vec2 p=u*rs-.5,f=fract(p); p-=f; vec2 w0=f*(-.5+f*(1.-.5*f)),w1=1.+f*f*(-2.5+1.5*f),w2=f*(.5+f*(2.-1.5*f)),w3=f*f*(-.5+.5*f),w12=w1+w2; vec2 a=(p-.5)/rs,b=(p+w2/w12+.5)/rs,c=(p+2.5)/rs;
  return max(texture(S,vec2(b.x,a.y)).rgb*w12.x*w0.y+texture(S,vec2(a.x,b.y)).rgb*w0.x*w12.y+texture(S,b).rgb*w12.x*w12.y+texture(S,vec2(c.x,b.y)).rgb*w3.x*w12.y+texture(S,vec2(b.x,c.y)).rgb*w12.x*w3.y,0.)/(w12.x*w0.y+w0.x*w12.y+w12.x*w12.y+w3.x*w12.y+w12.x*w3.y); }
vec4 des(vec2 u){ vec2 e=3.2/rs; vec4 s=vec4(0); float w=1e-6; for(int i=0;i<4;i++){ vec2 k=i==0?vec2(.9,.4):i==1?vec2(-.4,.9):i==2?vec2(-.9,-.4):vec2(.4,-.9); vec4 d=texture(D,u+e*k); s+=d*(d.a+1e-6); w+=d.a+1e-6; } return vec4(s.rgb/w,texture(D,u).a); }   // alisa o grão da coleta sem puxar a cor de quem está em foco
vec3 img(vec2 u){ vec4 d=des(u); return mix(bic(T,u),d.rgb,smoothstep(.0007,.0024,d.a)); }
vec3 curva(vec3 x){ return mix(x,.62+.38*(1.-exp(-(x-.62)/.38)),step(.62,x)); }
void main(){ vec2 u=uv; vec2 q=u-.5;
  if(vhs>0.){ float l=floor(u.y*270.); u.x+=(hash2(vec2(l,floor(t*30.)))-.5)*.012*vhs+smoothstep(.985,1.,ruido(vec2(l*.06,t*9.)))*.05*vhs; }
  vec3 c; float ab=aberra*(.25+dot(q,q)*3.)+vhs*.003; if(ab>.0002){ c.r=img(u+q*ab).r; vec4 g=vec4(img(u),1); c.g=g.g; c.b=img(u-q*ab).b; } else c=img(u);
  vec3 b=texture(B,u).rgb; c+=b*bloom; c+=texture(F,u).rgb*vec3(.45,.62,1.)*anamorf;
  c*=exposicao; c*=1.-vinheta*smoothstep(.25,.95,length(q*vec2(1.,.82))*1.35); float l=dot(c,vec3(.2126,.7152,.0722)); c=max(mix(vec3(l),c,satura),0.); c=mix(c*sombra,c*luz,smoothstep(0.,.55,l));
  c=c*mix(1.,smoothstep(0.,.16,l),.32); c=curva(c); c=mix(c,corClarao,clarao); c=mix(c,corFade,fade); c=pow(clamp(c,0.,1.),vec3(1./2.2)); 
  float g=hash2(floor(uv*res*.62)+fract(t*7.31)*91.)+hash2(floor(uv*res*.62)+fract(t*3.17)*57.)-1.; c+=g*grao*(1.-.6*l); o=vec4(c,1); }
