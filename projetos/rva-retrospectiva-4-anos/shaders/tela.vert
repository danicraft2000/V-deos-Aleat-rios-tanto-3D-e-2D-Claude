in vec2 in_pos;                       // grade -0.5..0.5
uniform mat4 VP,M; uniform vec2 tam; uniform float curva,bojo;
out vec2 uv; out vec3 wp,nn;
void main(){ uv=in_pos+.5; vec3 p,n=vec3(0,-1,0);
  if(abs(curva)>.0001){ float a=in_pos.x*tam.x*curva; p=vec3(sin(a)/curva,(cos(a)-1.)/curva,in_pos.y*tam.y); n=vec3(-sin(a),-cos(a),0); }
  else p=vec3(in_pos.x*tam.x,0,in_pos.y*tam.y);
  if(bojo>0.){ vec2 q=in_pos*2.; p.y-=bojo*(1.-.5*dot(q,q)); n=normalize(vec3(bojo*q.x*2./tam.x,-1,bojo*q.y*2./tam.y)); }
  vec4 w=M*vec4(p,1); wp=w.xyz; nn=normalize(mat3(M)*n); gl_Position=VP*w; }
