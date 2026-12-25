package org.opentilt.wallpaper;
import android.service.wallpaper.WallpaperService;
import android.content.*;
import android.graphics.*;
import android.view.*;
import android.util.DisplayMetrics;
public final class DuskService extends WallpaperService {
    @Override public Engine onCreateEngine(){return new Dusk();}
    final class Dusk extends Engine implements SharedPreferences.OnSharedPreferenceChangeListener {
        Motion motion;
        Scene scene;
        SharedPreferences prefs;
        boolean visible,ready,destroyed,moving;
        float offset=.5f;
        int screenW,mode;
        @Override public void onCreate(SurfaceHolder holder){
            super.onCreate(holder);
            motion=new Motion(DuskService.this,this::render);
            scene=new Scene(DuskService.this);
            prefs=Scene.prefs(DuskService.this);
            prefs.registerOnSharedPreferenceChangeListener(this);
            mode=prefs.getInt("depth",1);moving=prefs.getBoolean("orbit",true);
            setTouchEventsEnabled(false);
        }
        @Override public void onSharedPreferenceChanged(SharedPreferences p,String k){
            mode=p.getInt("depth",1);moving=p.getBoolean("orbit",true);
            if(visible)sync();
        }
        @Override public void onVisibilityChanged(boolean v){
            super.onVisibilityChanged(v);visible=v;if(scene!=null)scene.active(v);sync();
        }
        @Override public void onSurfaceChanged(SurfaceHolder h,int format,int w,int ht){
            super.onSurfaceChanged(h,format,w,ht);
            DisplayMetrics d=new DisplayMetrics();motion.display.getRealMetrics(d);screenW=d.widthPixels;
            scene.attach(h.getSurface(),w,ht,screenW);ready=true;sync();if(!visible)render();
        }
        @Override public void onOffsetsChanged(float x,float y,float xs,float ys,int px,int py){
            offset=Math.max(0,Math.min(1,x));
            if(scene!=null)scene.position(offset);
        }
        @Override public void onSurfaceRedrawNeeded(SurfaceHolder h){super.onSurfaceRedrawNeeded(h);render();}
        @Override public void onSurfaceDestroyed(SurfaceHolder h){ready=false;sync();if(scene!=null)scene.detach();super.onSurfaceDestroyed(h);}
        @Override public void onDestroy(){
            destroyed=true;sync();if(scene!=null)scene.close();
            if(prefs!=null)prefs.unregisterOnSharedPreferenceChangeListener(this);
            super.onDestroy();
        }
        void sync(){
            if(motion==null)return;
            if(visible&&ready&&!destroyed){if(moving)motion.start();else motion.stop();render();}else motion.stop();
        }
        void render(){
            if(destroyed||!ready||scene==null)return;
            scene.update(motion.tilt.x,motion.tilt.y,mode,moving);
        }
    }
}
