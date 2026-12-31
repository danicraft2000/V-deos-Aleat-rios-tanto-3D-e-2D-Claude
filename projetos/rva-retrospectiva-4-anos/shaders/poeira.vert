in vec2 in_pos; in vec4 in_s;
uniform mat4 VP; uniform vec3 olho,dir,cima,lado,volume,vento; uniform float t,tam,aspecto; out vec2 uv; out float b; out vec4 s;
void main(){ s=in_s; vec3 p=in_s.xyz*volume+vento*t*(.5+in_s.w)+.25*sin(vec3(t*.4+in_s.w*40.,t*.33+in_s.x*50.,t*.27+in_s.y*30.)); vec3 c=olho+dir*volume.y*.35; p=mod(p-c+volume*.5,volume)-volume*.5+c;
  float d=dot(p-olho,dir); uv=in_pos*2.; b=smoothstep(.15,.9,d)*smoothstep(volume.y*.8,volume.y*.35,d)*(.35+.65*pow(in_s.w,3.));
  float r=tam*(.4+in_s.w)*(1.+max(0.,1.6-d)*2.2); b/=1.+max(0.,1.6-d)*3.; gl_Position=VP*vec4(p+(lado*in_pos.x+cima*in_pos.y)*r,1); }
