in vec2 in_pos; in vec4 in_p; in vec3 in_c; uniform mat4 VP; uniform vec3 cima,lado; out vec2 uv; out vec3 c;
void main(){ uv=in_pos*2.; c=in_c; gl_Position=VP*vec4(in_p.xyz+(lado*in_pos.x+cima*in_pos.y)*in_p.w*2.,1); }
