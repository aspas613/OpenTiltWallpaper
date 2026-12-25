package org.opentilt.wallpaper;
final class Tilt {
    float x, y, sway;
    private float hair;
    private final float[] base=new float[9];
    private boolean ready;
    private float aimX,aimY;
    private long last;
    private int rotation;
    void reset(){ready=false; x=y=hair=sway=0;}
    boolean update(float[] r, boolean vector,int rot,long t, float strength) {
        if (!ready || rotation!=rot) {
            System.arraycopy(r,0,base,0,9);
            aimX=aimY=x=y=hair=sway=0; last=t; rotation=rot; ready=true; return true;
        }
        float a,b;
        if(vector){
            a=base[0]*r[2]+base[3]*r[5]+base[6]*r[8];
            b=-(base[1]*r[2]+base[4]*r[5]+base[7]*r[8]);
        } else {
            a=-(r[0]-base[0]);
            b=(float)(Math.atan2(r[2],Math.hypot(r[0],r[1]))-Math.atan2(base[2],Math.hypot(base[0],base[1])));
        }
        float u=rot==1?-b:rot==2?-a:rot==3?b:a;
        float v=rot==1?a:rot==2?-b:rot==3?-a:b;
        float dt=Math.max(.001f, Math.min(.15f,(t-last)*1e-9f));
        last=t;
        float tx=(float)Math.tanh(u*strength),ty=(float)Math.tanh(v*strength);
        // One camera path for every depth layer. Suppress sensor noise while resting;
        // converge on the last accepted pose without a continuous rendering loop.
        float noise=vector?.0022f:.012f;
        if(Math.hypot(tx-aimX,ty-aimY)>noise){
            aimX=tx;
            aimY=ty;
        }
        float dx=aimX-x,dy=aimY-y;
        if(dx==0 && dy==0 && hair==x)return false;
        float gain=(float)(-Math.expm1(-dt/(vector?.019f:.035f)));
        if(Math.hypot(dx,dy)<.00045f){x=aimX;y=aimY;}
        else{x+=gain*dx;y+=gain*dy;}
        hair+=(x-hair)*(float)(-Math.expm1(-dt/.093f));
        if(Math.abs(x-hair)<.003f)hair=x;
        sway=.18f*(float)Math.tanh((x-hair)*2.6f);
        return true;
    }
}
