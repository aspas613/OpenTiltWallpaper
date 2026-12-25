package org.opentilt.wallpaper;

import android.content.*;
import android.content.res.AssetManager;
import android.graphics.*;
import android.opengl.*;
import android.os.*;
import android.view.Surface;
import android.view.Choreographer;
import java.io.*;
import java.nio.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.CountDownLatch;
import static android.opengl.GLES30.*;
import static android.opengl.EGL14.*;

final class Scene {
    static SharedPreferences prefs(Context c) {return c.getSharedPreferences("dusk",0);}
    final HandlerThread thread=new HandlerThread("OpenTilt GL");
    final Handler queue;
    final AssetManager assets;
    private EGLDisplay display;
    private EGLSurface window;
    private EGLContext context;
    private int painter;
    private int pose,frame;
    private int w,h,vw;
    private float offset=.5f;
    private Surface target;
    private volatile boolean closed;
    private boolean visible=true;
    private int mode=1;
    private float aim,vertical;
    private final Spring drift=new Spring();
    private long last;
    private final Travel pan=new Travel(), pitch=new Travel();
    private Choreographer clock;
    private boolean posted, fast;
    private final float peakHz;
    private static float panelRate(Context c){
        android.view.Display d=((android.view.WindowManager)c.getSystemService(Context.WINDOW_SERVICE)).getDefaultDisplay();
        android.view.Display.Mode current=d.getMode();
        float hz=current.getRefreshRate();
        for(android.view.Display.Mode m:d.getSupportedModes()){
            if(current.getPhysicalWidth()==m.getPhysicalWidth()&&current.getPhysicalHeight()==m.getPhysicalHeight())
                hz=Math.max(hz,m.getRefreshRate());
        }
        return Math.min(144,Math.max(60,hz));
    }
    private final Choreographer.FrameCallback redraw=this::draw;
    Scene(Context c){
        peakHz=panelRate(c);
        assets=c.getApplicationContext().getAssets();
        thread.start();queue=new Handler(thread.getLooper());
    }
    void attach(Surface s,int width,int height,int screenWidth){
        if(closed)return;
        queue.post(()->{
            if(s!=target){cancel();release();}
            target=s;
            w=width; h=height;
            vw=screenWidth>0&&w>screenWidth*1.12f?screenWidth:w;
            redrawSoon();
        });
    }
    static float limit(float a){return Math.max(-1f,Math.min(a,1f));}
    void position(float x){queue.post(()->{offset=x;if(visible)redrawSoon();});}
    void active(boolean a){queue.post(()->{
        visible=a;
        if(a)redrawSoon();else{cancel();}
    });}
    void update(float x,float y,int level,boolean move){
        update(x,y,level,move,false);
    }
    private boolean manual;
    void update(float x,float y,int level,boolean move,boolean manualView){
        if(closed)return;
        queue.post(()->{
            manual=manualView;aim=move?x:0;vertical=move?y:0;mode=level;
            if(!move){drift.reset();pan.reset();pitch.reset();}
            if(visible)redrawSoon();
        });
    }
    private void redrawSoon(){
        if(posted||target==null||closed)return;
        if(clock==null)clock=Choreographer.getInstance();
        posted=true;
        clock.postFrameCallback(redraw);
    }
    private void rate(boolean high){
        if(high==fast||Build.VERSION.SDK_INT<30||target==null||!target.isValid())return;
        try{
            target.setFrameRate(high?peakHz:0f,Surface.FRAME_RATE_COMPATIBILITY_DEFAULT);
            fast=high;
        }catch(RuntimeException unsupported){fast=false;}
    }
    private void cancel(){
        if(posted)clock.removeFrameCallback(redraw);
        posted=false;rate(false);pan.reset();pitch.reset();drift.reset();last=0;
    }
    // Wait for the GL thread to stop using a surface before its owner releases it.
    void detach(){
        if(closed)return;
        CountDownLatch done=new CountDownLatch(1);
        queue.post(()->{
            try{cancel();target=null;release();}finally{done.countDown();}
        });
        try{done.await();}catch(InterruptedException ex){Thread.currentThread().interrupt();}
    }
    void close(){if(!closed){detach();closed=true;thread.quitSafely();}}
    private static void check(boolean ok,String msg){
        if(!ok)throw new IllegalStateException(msg+" ("+Integer.toHexString(eglGetError())+")");
    }
    private void init() throws IOException{
        display=eglGetDisplay(EGL_DEFAULT_DISPLAY);
        check(display!=EGL_NO_DISPLAY&&eglInitialize(display,new int[2],0,new int[2],0),"display");
        EGLConfig[] cfg=new EGLConfig[1];int[] num=new int[1];
        int[] query={EGL_SURFACE_TYPE,EGL_WINDOW_BIT,EGL_RENDERABLE_TYPE,0x40,
                EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_NONE};
        check(eglChooseConfig(display,query,0,cfg,0,1,num,0)&&num[0]>0,"EGL config");
        context=eglCreateContext(display,cfg[0],EGL_NO_CONTEXT,new int[]{EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE},0);
        check(context!=EGL_NO_CONTEXT,"ES 3");
        window=eglCreateWindowSurface(display,cfg[0],target,new int[]{EGL_NONE},0);
        check(window!=EGL_NO_SURFACE&&eglMakeCurrent(display,window,window,context),"window");
        painter=program("window");
        glUseProgram(painter);
        frame=glGetUniformLocation(painter,"frame");
        pose=glGetUniformLocation(painter,"pose");
        glActiveTexture(GL_TEXTURE0);
        texture("avenue.png");
        glActiveTexture(GL_TEXTURE1);
        int[] pages=new int[1];
        glGenTextures(1,pages,0);
        glBindTexture(GL_TEXTURE_2D_ARRAY,pages[0]);
        setFilter(GL_TEXTURE_2D_ARRAY);
        glTexStorage3D(GL_TEXTURE_2D_ARRAY,1,GL_RGBA8,1254,1254,6);
        // Store the signed edge distance in the unused alpha channel. One texture
        // fetch now retrieves both the ink and its outline.
        final int count=1254*1254;
        ByteBuffer pixels=ByteBuffer.allocateDirect(count*4);
        byte[] rgba=new byte[count*4],edge=new byte[count];
        try(DataInputStream masks=new DataInputStream(assets.open("edge.bin"))){
        int layer=0;
        for(String name:new String[]{"pair.png","mid.png","wide.png","pitch.png","high.png","low.png"}){
            try(InputStream in=assets.open(name)){
                Bitmap b=BitmapFactory.decodeStream(in);
                check(b!=null&&b.getWidth()==1254&&b.getHeight()==1254&&b.getConfig()==Bitmap.Config.ARGB_8888,name);
                pixels.clear();b.copyPixelsToBuffer(pixels);pixels.rewind();b.recycle();
                masks.readFully(edge);
                pixels.get(rgba);
                for(int j=0;j<count;j++)rgba[4*j+3]=edge[j];
                pixels.rewind();pixels.put(rgba);pixels.rewind();
                glTexSubImage3D(GL_TEXTURE_2D_ARRAY,0,0,0,layer++,1254,1254,1,GL_RGBA,GL_UNSIGNED_BYTE,pixels);
            }
        }
        }
        glPixelStorei(GL_UNPACK_ALIGNMENT,1);
        glActiveTexture(GL_TEXTURE2);
        int[] handles=new int[2];
        glGenTextures(2,handles,0);
        glBindTexture(GL_TEXTURE_3D,handles[0]);
        setFilter(GL_TEXTURE_3D);
        glTexParameteri(GL_TEXTURE_3D,GL_TEXTURE_WRAP_R,GL_CLAMP_TO_EDGE);
        glTexImage3D(GL_TEXTURE_3D,0,GL_RGBA16F,144,288,30,0,GL_RGBA,GL_HALF_FLOAT,
            block("match.bin",144*288*30*8));
        glActiveTexture(GL_TEXTURE3);
        glBindTexture(GL_TEXTURE_3D,handles[1]);
        setFilter(GL_TEXTURE_3D);
        glTexParameteri(GL_TEXTURE_3D,GL_TEXTURE_WRAP_R,GL_CLAMP_TO_EDGE);
        // Stream one ten-layer yaw sample at a time to limit peak startup memory.
        glTexStorage3D(GL_TEXTURE_3D,1,GL_RGBA16F,96,192,160);
        try(DataInputStream in=new DataInputStream(assets.open("elev.bin"))){
            byte[] slab=new byte[96*192*10*8];
            ByteBuffer buf=ByteBuffer.allocateDirect(slab.length).order(ByteOrder.LITTLE_ENDIAN);
            for(int i=0;i<16;i++){
                in.readFully(slab);buf.clear();buf.put(slab);buf.rewind();
                glTexSubImage3D(GL_TEXTURE_3D,0,0,0,i*10,96,192,10,GL_RGBA,GL_HALF_FLOAT,buf);
            }
        }
        String[] names={"city","drawings","matchMap","elevation"};
        for(int ix=0;ix<names.length;ix++)glUniform1i(glGetUniformLocation(painter,names[ix]),ix);
        glDisable(GL_DEPTH_TEST);
        check(glGetError()==GL_NO_ERROR,"image resources");
    }
    static void setFilter(int target){
        glTexParameteri(target,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
        glTexParameteri(target,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
        glTexParameteri(target,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
        glTexParameteri(target,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    }
    ByteBuffer block(String name,int len)throws IOException{
        ByteBuffer buf=ByteBuffer.allocateDirect(len).order(ByteOrder.LITTLE_ENDIAN);
        try(InputStream in=assets.open(name)){
            byte[] tmp=new byte[32768];int i;
            while((i=in.read(tmp))!=-1)buf.put(tmp,0,i);
        }
        check(buf.position()==len,name);
        buf.rewind();return buf;
    }
    private byte[] read(String name)throws IOException{
        try(InputStream file=assets.open(name);ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] block=new byte[32768];int n;
            while((n=file.read(block))!=-1)out.write(block,0,n);
            return out.toByteArray();
        }
    }
    private int shader(int kind,String file)throws IOException{
        int id=glCreateShader(kind);
        glShaderSource(id,new String(read(file),StandardCharsets.UTF_8));
        glCompileShader(id);int[] status=new int[1];
        glGetShaderiv(id,GL_COMPILE_STATUS,status,0);
        if(status[0]==0)throw new IllegalStateException(glGetShaderInfoLog(id));
        return id;
    }
    private int program(String name)throws IOException{
        int program=glCreateProgram();
        int vs=shader(GL_VERTEX_SHADER,name+".vert"),fs=shader(GL_FRAGMENT_SHADER,name+".frag");
        glAttachShader(program,vs);glAttachShader(program,fs);glLinkProgram(program);
        glDeleteShader(vs);glDeleteShader(fs);
        int[] status=new int[1];glGetProgramiv(program,GL_LINK_STATUS,status,0);
        if(status[0]==0)throw new IllegalStateException(glGetProgramInfoLog(program));
        return program;
    }
    private int texture(String path)throws IOException{
        int[] id=new int[1];glGenTextures(1,id,0);glBindTexture(GL_TEXTURE_2D,id[0]);
        try(InputStream in=assets.open(path)){
            Bitmap b=BitmapFactory.decodeStream(in);
            GLUtils.texImage2D(GL_TEXTURE_2D,0,b,0);b.recycle();
        }
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
        return id[0];
    }
    private void draw(long now){
        posted=false;
        if(target==null||!target.isValid()||vw<=0||h<=0||closed)return;
        try{
            if(window==null)init();
            float dt=last==0?.016f:Math.min(.05f,(now-last)*1e-9f);last=now;
            float amp=manual?1f:mode==0?.62f:mode==2?1.38f:1.02f;
            boolean settling=pan.step(limit(aim*amp),dt);
            settling|=pitch.step(limit(vertical*amp),dt);
            float tx=pan.value,ty=pitch.value;
            settling|=drift.step(tx,dt);
            rate(visible&&settling);
            float aspect=(float)vw/h;
            glViewport(0,0,w,h);
            glUseProgram(painter);
            glUniform4f(frame,aspect,(float)w/vw,(float)(w-vw)*offset/w,0);
            glUniform4f(pose,limit(tx),limit(ty),drift.bend,drift.tail);
            glDrawArraysInstanced(GL_TRIANGLE_STRIP,0,354,352);
            check(eglSwapBuffers(display,window),"swap");
            if(visible&&settling)redrawSoon();else last=0;
        }catch(RuntimeException|IOException e){
            android.util.Log.e("OpenTilt","Renderer",e);cancel();release();
        }
    }
    private void release(){
        if(display!=null&&display!=EGL_NO_DISPLAY){
            eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);
            if(window!=null&&window!=EGL_NO_SURFACE)eglDestroySurface(display,window);
            if(context!=null&&context!=EGL_NO_CONTEXT)eglDestroyContext(display,context);
            eglTerminate(display);eglReleaseThread();
        }
        display=null;window=null;context=null;last=0;
    }
}
