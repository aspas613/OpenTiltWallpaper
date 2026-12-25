package org.opentilt.wallpaper;
import org.junit.*;
import static org.junit.Assert.*;
import org.junit.runner.RunWith;
import org.robolectric.*;
import org.robolectric.annotation.*;
import android.graphics.*;
import java.io.*;
@RunWith(RobolectricTestRunner.class)
@Config(sdk=36,qualifiers="zh-rCN-w360dp-h800dp-port-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
public class Verify {
    @Test public void livePreferences(){
        DuskService svc=Robolectric.buildService(DuskService.class).create().get();
        DuskService.Dusk e=(DuskService.Dusk)svc.onCreateEngine();
        android.content.SharedPreferences p=Scene.prefs(svc);
        p.edit().putBoolean("orbit",false).putInt("depth",2).commit();
        e.onSharedPreferenceChanged(p,"orbit");
        assertFalse(e.moving);assertEquals(2,e.mode);
        p.edit().putBoolean("orbit",true).putInt("depth",1).commit();
        e.onSharedPreferenceChanged(p,"orbit");
        assertTrue(e.moving);assertEquals(1,e.mode);
    }
    @Test public void sensorHold(){
        Tilt t=new Tilt();float[] a={1,0,0,0,1,0,0,0,1};
        assertTrue(t.update(a,true,0,1_000_000_000L,3.1f));
        a[2]=.23f;a[5]=.08f;
        assertTrue(t.update(a,true,0,1_016_000_000L,3.1f));
        assertTrue(t.sway>0);assertTrue(t.x>0&&t.x<.4&&t.y<0);
        for(int i=2;i<26;i++){float prev=t.x;t.update(a,true,0,1_000_000_000L+i*16_000_000L,3.1f);assertTrue(t.x>=prev);}
        assertEquals(Math.tanh(.23*3.1),t.x,.0001);
        for(int i=26;i<50;i++)t.update(a,true,0,1_000_000_000L+i*16_000_000L,3.1f);
        assertEquals(0,t.sway,.0001);
        for(int i=50;i<200;i++)assertFalse(t.update(a,true,0,1_000_000_000L+i*16_000_000L,3.1f));
        t.reset();assertTrue(t.update(a,true,0,6_000_000_000L,3.1f));
        assertEquals(0,t.x,0);
    }
    @Test public void settings()throws Exception{
        Main m=Robolectric.buildActivity(Main.class).setup().get();
        assertTrue(m.moving);m.subject.performClick();assertFalse(m.moving);
        assertFalse(Scene.prefs(m).getBoolean("orbit",true));m.subject.performClick();assertTrue(m.moving);
        m.choose(2);assertEquals(2,Scene.prefs(m).getInt("depth",0));
        m.stage.performClick();assertEquals(android.view.View.GONE,m.panel.getVisibility());
        m.stage.performClick();assertEquals(android.view.View.VISIBLE,m.panel.getVisibility());
        m.choose(1);
        android.view.View v=m.root;
        v.measure(1073741824+720,1073741824+1600);v.layout(0,0,720,1600);

        m.apply();
        android.content.Intent intent=Shadows.shadowOf(m).getNextStartedActivity();
        assertEquals(android.app.WallpaperManager.ACTION_CHANGE_LIVE_WALLPAPER,intent.getAction());
        assertEquals(new android.content.ComponentName(m,DuskService.class),intent.getParcelableExtra(android.app.WallpaperManager.EXTRA_LIVE_WALLPAPER_COMPONENT));
        m.scene.close();
    }
    @Test public void strandsReturnToRest(){
        Spring s=new Spring();
        assertTrue(s.step(1,.016f));assertTrue(s.bend>.5);
        boolean reversed=false;
        for(int i=0;i<180;i++){
            s.step(1,.016f);reversed|=s.bend<0;
            assertTrue(Math.abs(s.bend)<=1.301&&Math.abs(s.tail)<=.621);
        }
        assertTrue(reversed);assertFalse(s.step(1,.016f));assertEquals(0,s.tail,0);
        assertTrue(s.step(-1,.016f));s.reset();assertFalse(s.step(0,.016f));
    }
    @Test public void sourceDrawings() throws Exception{
        android.content.res.AssetManager a=RuntimeEnvironment.getApplication().getAssets();
        for(String name:new String[]{"pair.png","mid.png","wide.png","pitch.png","high.png","low.png"})try(InputStream m=a.open(name)){
            Bitmap b=BitmapFactory.decodeStream(m);assertEquals(1254,b.getWidth());assertEquals(1254,b.getHeight());
            b.recycle();
        }
        try(InputStream m=a.open("match.bin")){assertEquals(144*288*8*30,m.available());}
        try(InputStream m=a.open("edge.bin")){assertEquals(1254*1254*6,m.available());}
        try(InputStream m=a.open("elev.bin")){assertEquals(96*192*160*8,m.available());}
        assertFalse(java.util.Arrays.asList(a.list("")).contains("muse.bin"));
    }
    @Test public void displayTiming(){
        Travel a=new Travel(),b=new Travel();
        for(int i=0;i<45;i++){
            float prev=a.value;
            a.step(1,1f/60);
            b.step(1,1f/120);b.step(1,1f/120);
            assertTrue(a.value>=prev&&a.value<=1f);assertEquals(a.value,b.value,.00035f);
        }
        assertFalse(a.step(1,.016f));
        assertTrue(a.step(-1,.016f));
        assertTrue(a.value>0);a.reset();assertEquals(0,a.value,0);
    }
    @Test public void verticalAndDiagonal(){
        Main m=Robolectric.buildActivity(Main.class).setup().get();
        m.stage.layout(0,0,720,1600);
        m.gesture(m.stage,android.view.MotionEvent.obtain(0,0,0,360f,800f,0));
        m.gesture(m.stage,android.view.MotionEvent.obtain(0,15,2,360f,220f,0));
        assertTrue(m.dragging);assertEquals(-1,m.manualY,.001f);assertEquals(0,m.manualX,.001f);
        m.gesture(m.stage,android.view.MotionEvent.obtain(0,36,2,190f,1430f,0));
        assertEquals(1,m.manualY,.001f);assertTrue(m.manualX<-.45f);
        m.gesture(m.stage,android.view.MotionEvent.obtain(0,80,1,190f,1430f,0));
        m.settle.end();assertFalse(m.dragging);assertEquals(0,m.manualY,.001f);assertEquals(0,m.manualX,.001f);
        m.scene.close();
    }
    @Test public void drag() throws Exception{
        Main m=Robolectric.buildActivity(Main.class).setup().get();
        m.stage.layout(0,0,720,1600);
        m.gesture(m.stage,android.view.MotionEvent.obtain(0,0,0,360f,580f,0));
        m.gesture(m.stage,android.view.MotionEvent.obtain(0,30,2,700f,580f,0));
        assertTrue(m.dragging);assertEquals(1,m.manualX,.001f);
        m.gesture(m.stage,android.view.MotionEvent.obtain(0,60,2,20f,580f,0));
        assertEquals(-1,m.manualX,.001f);
        m.gesture(m.stage,android.view.MotionEvent.obtain(0,90,1,20f,580f,0));
        m.settle.end();assertFalse(m.dragging);
        m.scene.close();
    }
}
