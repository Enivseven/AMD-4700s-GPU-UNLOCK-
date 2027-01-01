#version 450
layout(binding=0,std430) readonly buffer Scene { ivec2 xy[12]; uint atlas[1024]; } scene;
layout(location=0) flat out int face;
void main(){
    face=3-gl_VertexIndex/3;
    int a=3*face;
    vec2 center=vec2(scene.xy[a]+scene.xy[a+1]+scene.xy[a+2])/3.0;
    vec2 p=vec2(scene.xy[a+gl_VertexIndex%3]);
    // Include pixel centers on all three edges. The fragment shader clips the fringe.
    p+=(p-center)/256.0;
    gl_Position=vec4(p/vec2(128.0,96.0)-1.0,0.0,1.0);
}
