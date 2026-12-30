in vec2 uv; uniform sampler2D T; uniform vec2 px; uniform float peso; out vec4 o;
void main(){ vec3 c=vec3(0); for(int x=-1;x<=1;x++) for(int y=-1;y<=1;y++) c+=texture(T,uv+px*vec2(x,y)).rgb*float((2-abs(x))*(2-abs(y))); o=vec4(c/16.*peso,1); }
