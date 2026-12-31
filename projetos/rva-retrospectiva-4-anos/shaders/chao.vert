in vec2 in_pos; uniform mat4 VP; uniform vec3 centro; uniform float lado,z0; out vec3 wp; void main(){ wp=vec3(centro.xy+in_pos*lado,z0); gl_Position=VP*vec4(wp,1); }
