in vec2 uv; uniform sampler2D T; uniform vec2 px; uniform float limiar; out vec4 o;
void main(){ vec3 c=texture(T,uv).rgb*4.; c+=texture(T,uv+px*vec2(1,1)).rgb+texture(T,uv+px*vec2(-1,1)).rgb+texture(T,uv+px*vec2(1,-1)).rgb+texture(T,uv+px*vec2(-1,-1)).rgb; c/=8.;
  if(limiar>0.){ c=min(c,vec3(10.)); float l=max(c.r,max(c.g,c.b)); c*=max(0.,l-limiar)/max(l,.001); } o=vec4(c,1); }
