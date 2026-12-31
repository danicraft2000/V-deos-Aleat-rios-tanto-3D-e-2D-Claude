// motion blur de câmera: reprojeta cada pixel pela profundidade
in vec2 uv; uniform sampler2D T,Z; uniform mat4 iVP,VPa; uniform float obturador; uniform vec2 extra; out vec4 o;
void main(){ float z=texture(Z,uv).r; vec4 w=iVP*vec4(vec3(uv,z)*2.-1.,1); vec4 q=VPa*(w/w.w); vec2 v=(uv-(q.xy/q.w*.5+.5))*obturador; if(q.w<=0.) v=vec2(0); v+=extra; float l=length(v); if(l>.06) v*=.06/l;
  vec3 c=max(texture(T,uv).rgb,0.); if(l<.0006){ o=vec4(c,1); return; } float j=hash2(gl_FragCoord.xy)-.5;
  c=vec3(0); for(int i=0;i<11;i++) c+=clamp(texture(T,uv+v*((float(i)+j)/10.-.5)).rgb,0.,12.); o=vec4(c/11.,1); }
