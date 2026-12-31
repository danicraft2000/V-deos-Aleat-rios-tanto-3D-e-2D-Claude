in vec3 in_pos; in vec3 in_nor; in vec2 in_uv; in vec3 in_cor; in vec4 in_mat; in float in_ao;
uniform mat4 VP,M;
out vec3 wp,nn,cor; out vec2 uv; out vec4 mt; out float ao;
void main(){ vec4 p=M*vec4(in_pos,1); wp=p.xyz; nn=mat3(M)*in_nor; uv=in_uv; cor=in_cor; mt=in_mat; ao=in_ao; gl_Position=VP*p; }
