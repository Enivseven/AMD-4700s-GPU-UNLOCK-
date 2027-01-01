#version 450
layout(binding=0,std430) readonly buffer Scene { ivec2 xy[12]; uint atlas[1024]; } scene;
layout(location=0) flat in int face;
layout(location=0) out uvec4 color;
int edge(ivec2 a,ivec2 b,ivec2 p){
    return (b.x-a.x)*(p.y-a.y)-(b.y-a.y)*(p.x-a.x);
}
void main(){
    int k=3*face;
    ivec2 a=scene.xy[k],b=scene.xy[k+1],c=scene.xy[k+2];
    ivec2 p=ivec2(gl_FragCoord.xy*2.0);
    int area=edge(a,b,c),u=edge(b,c,p),v=edge(c,a,p);
    if(area<=0 || min(u,v)<0 || u+v>area)discard;
    int scale=1048576/area;
    int idx=min(31,u*scale/32768)+32*min(31,v*scale/32768);
    uint t=scene.atlas[(face&1)==1?1023-idx:idx];
    color=uvec4(t&255u,(t>>8)&255u,(t>>16)&255u,255u);
}
