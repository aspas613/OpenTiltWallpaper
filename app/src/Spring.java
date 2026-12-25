package org.opentilt.wallpaper;
final class Spring {
    float x,v,lag,bend,tail;
    void reset(){x=v=lag=bend=tail=0;}
    boolean step(float target,float dt){
        int steps=Math.max(1,(int)Math.ceil(dt*120));float h=dt/steps;
        for(int i=0;i<steps;i++){
            v+=((target-x)*92-12*v)*h;
            x+=v*h;lag+=(x-lag)*9*h;
        }
        if(Math.abs(target-x)+Math.abs(x-lag)+Math.abs(v)*.1f<.002f){
            x=lag=target;v=bend=tail=0;return false;
        }
        bend=Math.max(-1.3f,Math.min(1.3f,(target-x)*2.4f));
        tail=Math.max(-.62f,Math.min(.62f,(x-lag)*1.55f));return true;
    }
}
