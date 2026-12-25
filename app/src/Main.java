package org.opentilt.wallpaper;
import android.app.*;
import android.content.*;
import android.os.*;
import android.widget.*;
import android.view.*;
import android.graphics.*;
import android.graphics.drawable.*;

public final class Main extends Activity {
    FrameLayout root;
    LinearLayout panel;
    View stage;
    Motion motion;
    Scene scene;
    SharedPreferences preferences;
    int mode;
    boolean sensor=true,moving=true;
    TextView subject;
    TextView hint;
    final TextView[] levels=new TextView[3];
    int dp(float v){return Math.round(v*getResources().getDisplayMetrics().density);}
    GradientDrawable pill(int color,float radius){
        GradientDrawable d=new GradientDrawable();d.setCornerRadius(dp(radius));d.setColor(color);return d;
    }
    TextView text(String t,int size,int color,boolean bold){
        TextView v=new TextView(this);v.setText(t);v.setTextSize(size);v.setTextColor(color);
        v.setIncludeFontPadding(false);v.setGravity(Gravity.CENTER_VERTICAL);
        if(bold)v.setTypeface(Typeface.DEFAULT_BOLD);
        return v;
    }
    void add(View v,int h,int gap){
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,h<=0?h:dp(h));
        lp.topMargin=dp(gap);panel.addView(v,lp);
    }
    boolean dragging;
    float startX,startY,origin,originY,manualX,manualY;
    android.animation.ValueAnimator settle;
    void previewAt(float v,float y){
        manualY=Scene.limit(y);
        manualX=Scene.limit(v);scene.update(manualX,manualY,mode,true,true);
    }
    void releasePreview(){
        final float fromX=manualX,fromY=manualY;
        settle=android.animation.ValueAnimator.ofFloat(1,0);
        settle.setDuration(320);
        settle.addUpdateListener(a->{float k=(Float)a.getAnimatedValue();previewAt(k*fromX,k*fromY);});
        settle.addListener(new android.animation.AnimatorListenerAdapter(){
            @Override public void onAnimationEnd(android.animation.Animator a){
                dragging=false;motion.tilt.reset();refresh();
            }
        });
        settle.start();
    }
    boolean gesture(View v, MotionEvent e){
        switch(e.getActionMasked()){
            case MotionEvent.ACTION_DOWN:
                boolean returning=settle!=null&&settle.isRunning();
                float amp=mode==0?.62f:mode==2?1.38f:1.02f;
                origin=returning?manualX:moving?Scene.limit(motion.tilt.x*amp):0;
                originY=returning?manualY:moving?Scene.limit(motion.tilt.y*amp):0;
                if(returning){settle.cancel();dragging=true;previewAt(origin,originY);}
                startX=e.getX();startY=e.getY();
                return true;
            case MotionEvent.ACTION_MOVE:
                float distance=e.getX()-startX,dy=e.getY()-startY;
                if(!dragging&&Math.hypot(distance,dy)>ViewConfiguration.get(this).getScaledTouchSlop())dragging=true;
                if(dragging)previewAt(origin+2.45f*distance/Math.max(1,v.getWidth()),originY+3.25f*dy/Math.max(1,v.getHeight()));
                return true;
            case MotionEvent.ACTION_CANCEL:
            case MotionEvent.ACTION_UP:
                if(dragging)releasePreview();
                else if(e.getActionMasked()==MotionEvent.ACTION_UP)v.performClick();
                return true;
        }
        return true;
    }
    void refresh(){
        if(!dragging&&scene!=null&&motion!=null)scene.update(motion.tilt.x,motion.tilt.y,mode,moving);
    }
    void choose(int n){
        mode=n;preferences.edit().putInt("depth",n).apply();
        for(int i=0;i<3;i++){
            levels[i].setSelected(i==n);
            levels[i].setBackground(pill(i==n?0xfff9efe2:0x00ffffff,16));
            levels[i].setTextColor(i==n?0xff212635:0xfff8f6f2);
        }
        refresh();
    }
    void showMotion(boolean value){
        moving=value;
        subject.setText(value?"立体视角  ·  开":"立体视角  ·  关");
        subject.setBackground(pill(value?0xffffdfae:0x55323845,18));
        subject.setTextColor(value?0xff25202a:0xffede9e6);
        subject.setSelected(value);
        refresh();
    }
    void apply(){
        try{
            startActivity(new Intent(WallpaperManager.ACTION_CHANGE_LIVE_WALLPAPER)
                .putExtra(WallpaperManager.EXTRA_LIVE_WALLPAPER_COMPONENT,new ComponentName(this,DuskService.class)));
        }catch(ActivityNotFoundException|SecurityException e){
            try{
                startActivity(new Intent(WallpaperManager.ACTION_LIVE_WALLPAPER_CHOOSER));
                Toast.makeText(this,"请选择「OpenTilt」",Toast.LENGTH_LONG).show();
            }catch(ActivityNotFoundException|SecurityException ignored){
                Toast.makeText(this,"请在手机的动态壁纸中选择「OpenTilt」",Toast.LENGTH_LONG).show();
            }
        }
    }
    @Override protected void onCreate(Bundle b){
        super.onCreate(b);
        getWindow().setStatusBarColor(Color.TRANSPARENT);
        getWindow().setNavigationBarColor(Color.TRANSPARENT);
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN |
             View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_LAYOUT_STABLE);
        root=new FrameLayout(this);
        scene=new Scene(this);preferences=Scene.prefs(this);
        SurfaceView view=new SurfaceView(this);
        stage=view;
        motion=new Motion(this,this::refresh);
        view.getHolder().addCallback(new SurfaceHolder.Callback(){
            public void surfaceCreated(SurfaceHolder h){}
            public void surfaceChanged(SurfaceHolder h,int f,int w,int height){
                scene.attach(h.getSurface(),w,height,w);refresh();
            }
            public void surfaceDestroyed(SurfaceHolder h){scene.detach();}
        });
        stage.setContentDescription("轻点隐藏或显示设置");
        root.addView(stage,new FrameLayout.LayoutParams(-1,-1));
        panel=new LinearLayout(this);panel.setOrientation(LinearLayout.VERTICAL);
        panel.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
            new int[]{0x00111620,0xbd0d121e,0xf30c101a,0xff0c101a}));
        root.addView(panel,new FrameLayout.LayoutParams(-1,-2,Gravity.BOTTOM));
        int side=dp(24);
        panel.setPadding(side,dp(86),side,dp(30));
        root.setOnApplyWindowInsetsListener((v,in)->{
            panel.setPadding(side,dp(86),side,dp(24)+in.getSystemWindowInsetBottom());return in;
        });
        LinearLayout header=new LinearLayout(this);header.setGravity(Gravity.CENTER_VERTICAL);
        TextView title=text("OpenTilt",23,Color.WHITE,true);
        title.setSingleLine(true);title.setAutoSizeTextTypeUniformWithConfiguration(13,23,1,android.util.TypedValue.COMPLEX_UNIT_SP);title.setLetterSpacing(.03f);title.setShadowLayer(10,0,2,0x99000000);
        header.addView(title,new LinearLayout.LayoutParams(0,-2,1));
        subject=text("",14,0xff25202a,true);subject.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams sub=new LinearLayout.LayoutParams(dp(112),dp(36));sub.rightMargin=dp(8);
        header.addView(subject,sub);
        showMotion(preferences.getBoolean("orbit",true));
        subject.setOnClickListener(v->{showMotion(!moving);preferences.edit().putBoolean("orbit",moving).apply();});
        TextView reset=text("回正",14,0xffffe4b8,true);
        reset.setGravity(Gravity.CENTER);reset.setBackground(pill(0x48ffffff,18));
        reset.setOnClickListener(v->{motion.tilt.reset();refresh();});
        header.addView(reset,new LinearLayout.LayoutParams(dp(56),dp(36)));
        add(header,44,0);
        hint=text("上下、左右或斜向拖动，轻点隐藏设置。",13,0xffede9e6,false);
        add(hint,-2,6);
        LinearLayout segments=new LinearLayout(this);
        segments.setPadding(dp(4),dp(4),dp(4),dp(4));segments.setBackground(pill(0x30ffffff,20));
        for(int i=0;i<3;i++){
            final int k=i;
            levels[i]=text(new String[]{"轻柔","标准","强烈"}[i],15,Color.WHITE,true);
            levels[i].setGravity(Gravity.CENTER);
            levels[i].setOnClickListener(v->choose(k));
            segments.addView(levels[i],new LinearLayout.LayoutParams(0,-1,1));
        }
        add(segments,50,21);
        TextView set=text("设为动态壁纸",17,0xff25202a,true);
        set.setGravity(Gravity.CENTER);set.setBackground(pill(0xffffd299,20));
        set.setOnClickListener(v->apply());add(set,54,14);
        stage.setOnTouchListener(this::gesture);
        stage.setOnClickListener(v->panel.setVisibility(panel.getVisibility()==View.VISIBLE?View.GONE:View.VISIBLE));
        choose(preferences.getInt("depth",1));
        setContentView(root);
    }
    @Override protected void onResume(){
        super.onResume();scene.active(true);sensor=motion.start();
        if(!sensor)hint.setText("未检测到方向传感器，可上下左右拖动预览。");
        refresh();
    }
    @Override protected void onDestroy(){scene.close();super.onDestroy();}
    @Override protected void onPause(){if(settle!=null)settle.cancel();dragging=false;motion.stop();scene.active(false);super.onPause();}
}
