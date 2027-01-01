#version 450
layout(binding=1) uniform sampler2D pattern;
layout(location=0) in vec2 uv;
layout(location=1) flat in uint face;
layout(location=0) out vec4 color;
void main(){
    vec2 dims=vec2(13,11);
    vec2 pos=(floor(uv*dims*3.0)+vec2(0.25,0.75))/dims-1.0;
    vec4 texel=texture(pattern,pos);
    color=vec4((face&1u)!=0u?texel.arg:texel.rgb,1.0);
}
