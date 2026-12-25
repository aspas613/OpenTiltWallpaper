package org.opentilt.wallpaper;
import android.content.*;
import android.hardware.*;
import android.view.*;
final class Motion implements SensorEventListener {
    final Tilt tilt=new Tilt();
    final SensorManager sm;
    final Display display;
    final Runnable invalidate;
    final float[] matrix=new float[9];

    float strength=3.1f;
    boolean running,vector,filtered;
    Motion(Context c,Runnable callback){
        sm=(SensorManager)c.getSystemService(Context.SENSOR_SERVICE);
        display=((WindowManager)c.getSystemService(Context.WINDOW_SERVICE)).getDefaultDisplay();
        invalidate=callback;

    }
    void sensitivity(int k){ strength=k==0?1.7f:k==2?5.2f:3.1f; }
    boolean start(){
        if(running)return true;

        tilt.reset();filtered=false;
        for(int type:new int[]{Sensor.TYPE_GAME_ROTATION_VECTOR,Sensor.TYPE_ROTATION_VECTOR,Sensor.TYPE_GRAVITY,Sensor.TYPE_ACCELEROMETER}){
            Sensor s=sm.getDefaultSensor(type);
            if(s!=null && sm.registerListener(this,s,type==Sensor.TYPE_ACCELEROMETER?10000:6250)){
                vector=type==Sensor.TYPE_GAME_ROTATION_VECTOR||type==Sensor.TYPE_ROTATION_VECTOR;
                running=true;break;
            }
        }
        return running;
    }
    void stop(){if(running)sm.unregisterListener(this);running=false;}
    @Override public void onSensorChanged(SensorEvent e){
        if(!running)return;
        if(vector)SensorManager.getRotationMatrixFromVector(matrix,e.values);
        else {
            float[] v=e.values;
            float len=(float)Math.sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2]);
            if(len<6||len>13)return;
            float alpha=filtered&&e.sensor.getType()==Sensor.TYPE_ACCELEROMETER?.23f:1f;
            for(int j=0;j<3;j++)matrix[j]+=alpha*(v[j]/len-matrix[j]);
            filtered=true;
        }
        if(tilt.update(matrix,vector,display.getRotation(),e.timestamp,strength))invalidate.run();
    }
    @Override public void onAccuracyChanged(Sensor s,int a){}
}
