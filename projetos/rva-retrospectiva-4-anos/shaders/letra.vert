in vec2 in_pos; uniform mat4 VP,M; out vec2 uv; out vec3 wp; void main(){ uv=vec2(in_pos.x+.5,.5-in_pos.y); vec4 w=M*vec4(in_pos.x,0,in_pos.y,1); wp=w.xyz; gl_Position=VP*w; }
