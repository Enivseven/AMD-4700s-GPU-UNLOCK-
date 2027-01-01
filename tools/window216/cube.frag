#version 450
layout(binding=0,std430) readonly buffer Scene { vec4 rot; uint tile[256]; } scene;
layout(location=0) in vec2 uv;
layout(location=1) flat in uint face;
layout(location=0) out vec4 color;
const uvec3 paint[6]=uvec3[](uvec3(39,225,199),uvec3(255,157,63),
    uvec3(87,127,253),uvec3(254,82,117),uvec3(241,211,91),uvec3(175,99,255));
void main(){
    ivec2 t=clamp(ivec2(uv*16.0),ivec2(0),ivec2(15));
    uint value=scene.tile[16*t.y+t.x];
    color=vec4(uvec4(value==0u?uvec3(19,31,53):paint[face]*value/255u,255u))/255.0;
}
