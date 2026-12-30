in vec2 uv; in vec3 c; out vec4 o;
void main(){ float r=length(uv); if(r>1.) discard; o=vec4(c*(smoothstep(.55,.35,r)+.35*pow(1.-r,2.)),0); }
