#version 300 es
precision highp float;
precision highp sampler2DArray;
precision highp int;
in vec2 screen;
in vec2 neutral;
in vec4 uv;
in vec4 angled;
flat in ivec4 pages;
flat in vec3 weights;
out vec4 color;
uniform sampler2D city;
uniform sampler2DArray drawings;
uniform vec4 pose;
uniform vec4 frame;
float band(float v, float a,float b,float c,float d){
 return smoothstep(a,b,v)*(1.-smoothstep(c,d,v));
}
vec4 drawView(vec2 p,int page){
 vec3 coord=vec3(vec2(clamp(p.x,1.,626.)+float(page%2)*627.,clamp(p.y,1.,1253.))/1254.,float(page/2));
 vec4 sampleColor=textureLod(drawings,coord,0.);
 sampleColor.a=(sampleColor.a*255.-128.)/3.;
 return sampleColor;
}
const float portrait=0.; // Set to 1 only after adapting the portrait masks.
void main(){
 float x=pose.x, y=pose.y;
 vec2 q=vec2((screen.x-frame.z)*frame.y,screen.y);
 float scale=max(1.12,frame.x*1.885);
 vec2 ext=vec2(frame.x/.75,1.)/scale;
 vec2 sky=(q-.5)*ext+vec2(max(.443,.5*ext.x+.093),.5);
 sky-=vec2(.081*x,.046*y)*(1.-.64*smoothstep(.63,1.,sky.y));
 vec3 bg=textureLod(city,clamp(sky,.001,.999),0.).rgb;
 vec2 p=neutral;
 if(p.y< -1.||p.x< -10.||p.x>638.){color=vec4(bg,1.);return;}
 float t=weights.x;
 float reveal=pages.x==4?portrait*band(p.x,343.,383.,436.,469.)*band(p.y,155.,200.,310.,345.):0.;
 float weight=mix(smoothstep(.04,.96,t),smoothstep(.0,.57,t),reveal);
 // The mouth has fine expression lines. Ease through the narrow overlap a bit earlier.
 float lips=portrait*band(p.y,274.,294.,310.,327.)*band(p.x,248.,277.,412.,434.);
 float pw=mix(weights.y,smoothstep(0.,.67,weights.y),lips*.85);
 float r0=weights.z;
 float yawBlend=smoothstep(.345,.655,r0);
 vec4 l=vec4(0.),r=vec4(0.);
 if(weight<1.)l=drawView(uv.xy,pages.x);
 if(weight>0.)r=drawView(uv.zw,pages.y);
 // Uniform pose selects 0, 1 or 2 tilted draws. Identical decisions per quad.
 vec4 v=l,u=l;
 if(weights.y>0.){
   if(yawBlend<1.)v=drawView(angled.xy,pages.z);
   if(yawBlend>0.)u=drawView(angled.zw,pages.w);
 }
 // Reprojected neutral supplies the occluded areas where widely spaced
 // pitch drawings have no shared outline. Keep the same pitch geometry.
 float mid=smoothstep(.10,.535,min(r0,1.-r0));
 vec3 guide=mix(l.rgb,r.rgb,weight);
 vec3 view=mix(v.rgb,u.rgb,yawBlend);
 float err=length(view-guide);
 float mismatch=smoothstep(.042,.27,err);
 // Keep fine ink together through the crossover instead of giving two
 // misregistered mouths an equal contribution. Ease into the neckline later.
 float radius=min(r0,1.-r0);
 float face=portrait*band(p.y,125.,178.,339.,372.)*band(p.x,175.,214.,460.,495.);
 float transition=mix(mid,smoothstep(.155,.485,radius),face);
 transition=mix(transition,smoothstep(.205,.460,radius),lips*.94);
 // The nose goes behind the foreground lock as yaw moves off profile.
 // Give the nearer drawing priority where nose and hair overlap.
 float profile=portrait*band(p.y,238.,259.,287.,303.)*band(p.x,350.,381.,448.,473.)*(1.-smoothstep(-.62,-.42,x));
 transition=mix(transition,smoothstep(.105,.365,radius),profile*.86);
 float support=transition*(.79+.17*mismatch);

 pw*=1.-support;
 // A continuous, bounded bias in ambiguous ink regions. No page threshold.
 float bias=mismatch*weights.y*.62;
 pw=mix(pw,smoothstep(.08,.92,pw),bias);
 vec4 w=vec4((1.-weight)*(1.-pw),weight*(1.-pw),(1.-yawBlend)*pw,yawBlend*pw);
 // Interpolate the full outline distance along shoulders. Opacity blending
 // alone would show the street through an arm during a diagonal move.
 float contour=portrait*band(p.y,340.,395.,926.,1010.)*smoothstep(160.,225.,p.x);
 // A single interpolated contour for the neck, where the jaw reveals skin.
 float joint=portrait*band(p.y,289.,319.,383.,436.)*band(p.x,225.,265.,398.,430.);
 float influence=weights.y*4.*transition*(1.-transition);
 float throat=joint*influence;
 float range=5.+contour*35.+throat*16.;
 vec4 d=clamp(vec4(l.a,r.a,v.a,u.a),-range,range);
 float dist=dot(d,w);
 vec4 coverage=smoothstep(vec4(-.49),vec4(1.05),d);
 float feather=dot(coverage,w);
 float fly=portrait*band(p.y,199.,259.,373.,405.)*smoothstep(38.,81.,abs(p.x-325.));
 float variance=dot(w,abs(d-dist));
 float soft=max(fly,.75*smoothstep(.7,2.5,variance))*(1.-.95*contour);
 // At a disocclusion, let the fitted contour determine coverage.
 // Preserve fractional coverage for the original fine hair at the anchor poses.
 float bridge=max(mid*weights.y,4.*pw*(1.-pw));
 float occlusion=smoothstep(.8,3.8,variance)*bridge;
 soft*=(1.-occlusion*(1.-.35*fly))*(1.-.84*throat);
 float alpha=mix(smoothstep(-.49,1.05,dist),feather,soft);
 vec4 m=smoothstep(vec4(-.72),vec4(.6),d)*w;
 vec3 rgb=(l.rgb*m.x+r.rgb*m.y+v.rgb*m.z+u.rgb*m.w)/max(dot(m,vec4(1.)),.0001);
 rgb*=.83+.17*smoothstep(-.46,1.52,dist);
 color=vec4(mix(bg,rgb,alpha),1.);
}
