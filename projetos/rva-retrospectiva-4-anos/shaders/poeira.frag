in vec2 uv; in float b; in vec4 s; uniform vec3 cor; uniform float arco,forca; out vec4 o;
void main(){ float r=length(uv); if(r>1.) discard; vec3 c=mix(cor,espectro(s.w*1.3-.15),arco); o=vec4(c*b*forca*smoothstep(1.,.2,r),0); }
