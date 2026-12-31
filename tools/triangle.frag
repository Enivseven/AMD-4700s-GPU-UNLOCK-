#version 450
layout(location=0) out uvec4 color;
void main() {
    uvec2 p=uvec2(gl_FragCoord.xy);
    color=uvec4(3u*p.x,4u*p.y,211u,255u);
}
