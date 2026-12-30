in vec2 uv; uniform vec4 cor,cor2; uniform vec2 tam; uniform float raio,traco,eixo; out vec4 o;
void main(){ vec2 p=(uv-.5)*tam,q=abs(p)-tam*.5+raio; float d=length(max(q,0.))+min(max(q.x,q.y),0.)-raio; float a=1.-smoothstep(-1.,.0,d); if(traco>0.) a*=smoothstep(-traco-1.,-traco,d); vec4 c=mix(cor,cor2,eixo>.5?smoothstep(0.,1.,uv.y):uv.x); o=vec4(c.rgb,c.a*a); }
