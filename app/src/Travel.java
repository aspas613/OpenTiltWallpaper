package org.opentilt.wallpaper;

/** Critically damped camera axis integrated analytically on display timestamps. */
final class Travel {
    float value, velocity;
    void reset(){value=velocity=0;}
    boolean step(float goal,float seconds){
        final float rate=54;
        float delta=value-goal;
        float c=velocity+rate*delta;
        float decay=(float)Math.exp(-rate*seconds);
        value=goal+(delta+c*seconds)*decay;
        velocity=(velocity-rate*c*seconds)*decay;
        if(Math.abs(value-goal)+Math.abs(velocity)/rate<.00028f){
            value=goal;velocity=0;return false;
        }
        return true;
    }
}
