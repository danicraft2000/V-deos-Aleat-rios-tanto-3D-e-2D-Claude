in vec2 uv; in vec3 wp; uniform vec3 cor; uniform float t,forca; out vec4 o;
void main(){ float x=clamp(abs(uv.x-.5)*2.,0.,1.); float k=pow(1.-x,1.8)*pow(clamp(1.-uv.y,0.,1.),1.35)*smoothstep(0.,.03,uv.y); k*=.65+.7*fbm(wp.xz*1.3+vec2(t*.12,-t*.07)); o=vec4(cor*k*forca,0); }
