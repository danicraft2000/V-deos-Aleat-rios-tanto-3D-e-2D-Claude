in vec2 in_pos; uniform mat4 VP; uniform vec3 a,b,olho; uniform float r0,r1; out vec2 uv; out vec3 wp;
void main(){ uv=in_pos+.5; vec3 e=normalize(b-a); wp=mix(a,b,uv.y); vec3 l=normalize(cross(e,olho-wp)); wp+=l*in_pos.x*2.*mix(r0,r1,uv.y); gl_Position=VP*vec4(wp,1); }
