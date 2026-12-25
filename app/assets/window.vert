#version 300 es
precision highp float;
precision highp sampler3D;
uniform sampler3D matchMap;
uniform sampler3D elevation;
uniform vec4 pose;
uniform vec4 frame;
out vec2 screen;
out vec2 neutral;
out vec4 uv;
out vec4 angled;
flat out ivec4 pages;
flat out vec3 weights;
float band(float v,float a,float b,float c,float d){
 return smoothstep(a,b,v)*(1.-smoothstep(c,d,v));
}
const float portrait=0.; // Set to 1 only after adapting the portrait masks.
void main(){
 // Continuous strips over the visible wallpaper. Resolve the inverse maps once per vertex.
 vec2 k=vec2(gl_VertexID/2,gl_InstanceID+(gl_VertexID%2))/vec2(176.,352.);
 float x=pose.x,y=pose.y;
 float zoom=min(1./1548.,frame.x/685.);
 vec2 p=k*vec2(627.,1254.);
 vec2 q=(p-vec2(319.+6.*x,1253.))*zoom/vec2(frame.x,1.)+vec2(.5,1.);
 screen=vec2(q.x/frame.y+frame.z,q.y);
 if(k.x<=0.)screen.x=min(0.,screen.x);
 if(k.x>=1.)screen.x=max(1.,screen.x);
 if(k.y<=0.)screen.y=min(0.,screen.y);
 gl_Position=vec4(screen.x*2.-1.,1.-screen.y*2.,0.,1.);
 // Use the actual position on the extended outside edges.
 p=(vec2((screen.x-frame.z)*frame.y,screen.y)-vec2(.5,1.))*vec2(frame.x,1.)/zoom+vec2(319.+6.*x,1253.);
 int halfId=x<0.?0:1;
 float r=x<0.?1.+x:x;
 float u=r*7., h=abs(y);
 float stepId=min(6.,floor(u));
 float z=(float(halfId)*8.+stepId)*10.+(y<0.?0.:5.)+.5;
 vec2 st=p/vec2(627.,1254.);
 float dr=u-stepId;
 vec4 ref=mix(textureLod(elevation,vec3(st,z/160.),0.),textureLod(elevation,vec3(st,(z+10.)/160.),0.),dr);
 neutral=p+ref.xy*(4.*h*(1.-h))+ref.zw*(h*(2.*h-1.));
 // No tilted paint is visible inside the dead band. Geometry still responds.
 angled=p.xyxy;
 if(h>.05){
 float z1=z+max(1.,h*4.);
 vec4 scroll=mix(textureLod(elevation,vec3(st,z1/160.),0.),textureLod(elevation,vec3(st,(z1+10.)/160.),0.),dr);
 if(h<.25){
   vec4 nextRow=mix(textureLod(elevation,vec3(st,(z+2.)/160.),0.),textureLod(elevation,vec3(st,(z+12.)/160.),0.),dr);
   scroll+=(1.-4.*h)*(scroll-nextRow);
 }
 angled+=scroll;
 }
 float a=band(neutral.x,175.,210.,246.,274.);
 float b=band(neutral.x,359.,395.,441.,482.);
 float bend=smoothstep(233.,377.,neutral.y)*(1.-smoothstep(352.,396.,neutral.y));
 float hair=portrait*bend*((a+.86*b)*pose.z*7.+(a+b)*pose.w*5.);
 neutral.x-=hair;angled.xz-=vec2(hair);
 const float keys[6]=float[6](-1.,-.48,0.,.38,.65,1.);
 int seg=x<-.48?0:x<0.?1:x<.38?2:x<.65?3:4;
 float t=clamp((x-keys[seg])/(keys[seg+1]-keys[seg]),0.,1.);
 uv=neutral.xyxy+textureLod(matchMap,vec3(neutral/vec2(627.,1254.),(float(seg)*6.+.5+5.*t)/30.),0.);
 const int ids[6]=int[6](4,0,2,1,3,5);
 int side=y<0.?8:10;
 int middle=y<0.?6:7;
 pages=ivec4(ids[seg],ids[seg+1],halfId==0?side:middle,halfId==0?middle:side+1);
 weights=vec3(t,smoothstep(.05,.97,h),r);
}
