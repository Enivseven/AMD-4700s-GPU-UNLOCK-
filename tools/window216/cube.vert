#version 450
layout(binding=0,std430) readonly buffer Scene { vec4 rot; uint tile[256]; } scene;
layout(location=0) out vec2 uv;
layout(location=1) flat out uint face;
const vec2 corners[4]=vec2[](vec2(0,0),vec2(1,0),vec2(1,1),vec2(0,1));
const int order[6]=int[](0,1,2,2,3,0);
void main(){
    int f=gl_VertexIndex/6;
    if(scene.rot.z>0.5) f=5-f;
    face=uint(f);
    uv=corners[order[gl_VertexIndex%6]];
    vec3 v=vec3(uv*2.0-1.0,(f%2==0)?-1.0:1.0);
    if(f/2==1)v=v.zxy;
    if(f/2==2)v=v.yzx;
    float c=scene.rot.x, s=scene.rot.y;
    vec3 r=vec3(c*v.x+s*v.z,v.y,c*v.z-s*v.x);
    vec2 yz=mat2(0.92387953,0.38268343,-0.38268343,0.92387953)*r.yz;
    float w=4.8+yz.y;
    gl_Position=vec4(1.65*r.x,2.2*yz.x,(w-1.0)*1.1,w);
}
