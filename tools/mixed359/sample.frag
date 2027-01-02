#version 450
layout(binding=0) uniform sampler2D tex;
layout(push_constant) uniform Params {vec2 dim;} p;
layout(location=0) out vec4 outColor;
void main(){
 vec2 uv=vec2(gl_FragCoord.x/32.0-0.1234,gl_FragCoord.y/16.0+0.0781);
 float l=floor(gl_FragCoord.y*0.5);
 float scale=exp2(l);
 vec4 a=textureLod(tex,uv,l);
 vec4 b=textureLod(tex,uv,l+0.25);
 vec4 c=textureGrad(tex,uv,vec2(scale/p.dim.x,0),vec2(0,scale/p.dim.y));
 vec4 d=texture(tex,gl_FragCoord.xy*4.0/p.dim+0.003);
 int i=int(gl_FragCoord.x)/16;
 outColor=i==0?a:i==1?b:i==2?c:d;
}
