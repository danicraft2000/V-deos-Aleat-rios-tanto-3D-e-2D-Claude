in vec2 uv; uniform mat4 iVP; uniform vec3 olho,corA,corB,corC; uniform float t,forca; uniform int modo; out vec4 o;
void main(){
  vec4 a=iVP*vec4(uv*2.-1.,1,1); vec3 d=normalize(a.xyz/a.w-olho); vec3 c; float h=d.z;
  vec2 e=vec2(atan(d.x,d.y),asin(clamp(h,-1.,1.)));
  c=mix(corB,corA,smoothstep(-.25,.6,h+.12*fbm(e*2.+t*.03)));
  c+=corC*exp(-pow(abs(h)*5.,2.))*.35;                                   // faixa de luz no horizonte
  if(modo==1){ float n=fbm(vec2(e.x*2.2+t*.05,e.y*3.-t*.02)); vec3 r=espectro(abs(fract(e.x*.16+n*.25+t*.006)*2.-1.)); c+=r*pow(n,2.2)*2.2*forca*smoothstep(-.5,.3,h); }   // aurora arco-íris
  if(modo==2){ vec2 g=e*vec2(60,60); vec2 i=floor(g); float s=hash2(i); vec2 f=fract(g)-.5-(vec2(hash2(i+3.1),hash2(i+8.7))-.5)*.7; c+=step(.93,s)*exp(-dot(f,f)*160.)*(.5+.5*sin(t*2.+s*90.))*2.*forca; }      // estrelas
  if(modo==3){ for(int k=0;k<3;k++){ float z=3.+float(k)*2.3; vec2 g=e*z+vec2(t*.02*float(k+1),t*.015); vec2 i=floor(g); vec2 f=fract(g)-.5; float s=hash2(i+float(k)*7.); float r=.12+.3*hash2(i+4.);
      float b=smoothstep(r,r-.03,length(f-(vec2(hash2(i+1.),hash2(i+2.))-.5)*.35)); c+=mix(corC,vec3(1.,.55,.2),hash2(i+9.))*b*step(.45,s)*.16*forca*(.6+.4*sin(t*1.3+s*40.)); } }  // bokeh
  if(modo==4){ float b=pow(max(0.,1.-abs(e.x-.2*sin(e.y*3.+t*.2))*.9),6.); c+=corC*b*.5*forca; c+=corA*pow(max(0.,sin(e.x*14.+fbm(e*4.)*3.)),9.)*.25*forca; }                          // feixes verticais
  if(modo==5){ float g=smoothstep(.94,1.,cos(e.x*40.))+smoothstep(.94,1.,cos(e.y*40.)); c+=corC*g*.08*forca; }                                                                    // malha técnica
  c+=(hash2(uv*913.+t)-.5)*.004; o=vec4(max(c,0.),1);
}
