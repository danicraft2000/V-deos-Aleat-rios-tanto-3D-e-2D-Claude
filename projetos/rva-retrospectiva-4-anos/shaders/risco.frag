// brilho anamórfico: borrão horizontal largo em baixa resolução
in vec2 uv; uniform sampler2D T; uniform float passo; out vec4 o;
void main(){ vec3 c=vec3(0); for(int i=-24;i<=24;i++){ float k=exp(-abs(float(i))*.11); c+=min(texture(T,uv+vec2(float(i)*passo,0)).rgb,vec3(4.))*k; } o=vec4(c*.03,1); }
