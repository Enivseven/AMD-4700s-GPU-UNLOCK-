#version 450
const vec2 corners[3] = vec2[3](vec2(8,8),vec2(56,8),vec2(8,40));
void main() {
    gl_Position=vec4(corners[gl_VertexIndex]/32.0-1.0,0.0,1.0);
}
