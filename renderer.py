import os
os.environ['PYOPENGL_PLATFORM']='egl'
os.environ['EGL_PLATFORM']='surfaceless'
from OpenGL.EGL import *
from OpenGL.GLES3 import *
from ctypes import c_void_p
import numpy as np,struct,sys,io
from PIL import Image
from zipfile import ZipFile
from pathlib import Path
load=(lambda n:apk.read("assets/"+n)) if len(sys.argv)>1 else (lambda n:Path("app/assets/"+n).read_bytes())
if len(sys.argv)>1:apk=ZipFile(sys.argv[1])
d=eglGetDisplay(EGL_DEFAULT_DISPLAY)
assert eglInitialize(d,None,None)
arr=lambda *x:(EGLint*(len(x)+1))(*x,EGL_NONE)
cfgs=(EGLConfig*1)();num=EGLint()
assert eglChooseConfig(d,arr(EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,64,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_DEPTH_SIZE,24),cfgs,1,num)
W,H=720,1600
ctx=eglCreateContext(d,cfgs[0],EGL_NO_CONTEXT,arr(EGL_CONTEXT_CLIENT_VERSION,3))
win=eglCreatePbufferSurface(d,cfgs[0],arr(EGL_WIDTH,W,EGL_HEIGHT,H))
assert eglMakeCurrent(d,win,win,ctx)
def program(name):
 p=glCreateProgram()
 for suffix,kind in [('vert',GL_VERTEX_SHADER),('frag',GL_FRAGMENT_SHADER)]:
  s=glCreateShader(kind);glShaderSource(s,load(name+'.'+suffix).decode());glCompileShader(s)
  assert glGetShaderiv(s,GL_COMPILE_STATUS),glGetShaderInfoLog(s)
  glAttachShader(p,s)
 glLinkProgram(p);assert glGetProgramiv(p,GL_LINK_STATUS),glGetProgramInfoLog(p)
 return p
def texture(name):
 t=glGenTextures(1);glBindTexture(GL_TEXTURE_2D,t)
 im=Image.open(io.BytesIO(load(name))).convert('RGBA')
 glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,*im.size,0,GL_RGBA,GL_UNSIGNED_BYTE,im.tobytes())
 for k in [GL_TEXTURE_WRAP_S,GL_TEXTURE_WRAP_T]:glTexParameteri(GL_TEXTURE_2D,k,GL_CLAMP_TO_EDGE)
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR)
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR)

 return t
p=program('window');glUseProgram(p)
glActiveTexture(GL_TEXTURE0);sky=texture('avenue.png')
def layer(internal,channels,data):
 t=glGenTextures(1);glBindTexture(GL_TEXTURE_2D_ARRAY,t)
 glTexImage3D(GL_TEXTURE_2D_ARRAY,0,internal,1254,1254,6,0,channels,GL_UNSIGNED_BYTE,data)
 for k in [GL_TEXTURE_WRAP_S,GL_TEXTURE_WRAP_T]:glTexParameteri(GL_TEXTURE_2D_ARRAY,k,GL_CLAMP_TO_EDGE)
 for k in [GL_TEXTURE_MIN_FILTER,GL_TEXTURE_MAG_FILTER]:glTexParameteri(GL_TEXTURE_2D_ARRAY,k,GL_LINEAR)
 return t
glActiveTexture(GL_TEXTURE1)
data=bytearray(b''.join(Image.open(io.BytesIO(load(n+'.png'))).convert('RGBA').tobytes() for n in ['pair','mid','wide','pitch','high','low']))
data[3::4]=load('edge.bin')
pic=layer(GL_RGBA8,GL_RGBA,bytes(data))
del data
glActiveTexture(GL_TEXTURE2)
field=glGenTextures(1);glBindTexture(GL_TEXTURE_3D,field)
glTexParameteri(GL_TEXTURE_3D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_3D,GL_TEXTURE_MAG_FILTER,GL_LINEAR)
for k in [GL_TEXTURE_WRAP_S,GL_TEXTURE_WRAP_T,GL_TEXTURE_WRAP_R]:glTexParameteri(GL_TEXTURE_3D,k,GL_CLAMP_TO_EDGE)
glTexImage3D(GL_TEXTURE_3D,0,GL_RGBA16F,144,288,30,0,GL_RGBA,GL_HALF_FLOAT,load('match.bin'))
glActiveTexture(GL_TEXTURE3)
field=glGenTextures(1);glBindTexture(GL_TEXTURE_3D,field)
glTexParameteri(GL_TEXTURE_3D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_3D,GL_TEXTURE_MAG_FILTER,GL_LINEAR)
for k in [GL_TEXTURE_WRAP_S,GL_TEXTURE_WRAP_T,GL_TEXTURE_WRAP_R]:glTexParameteri(GL_TEXTURE_3D,k,GL_CLAMP_TO_EDGE)
glTexImage3D(GL_TEXTURE_3D,0,GL_RGBA16F,96,192,160,0,GL_RGBA,GL_HALF_FLOAT,load('elev.bin'))
for i,k in enumerate(['city','drawings','matchMap','elevation']):glUniform1i(glGetUniformLocation(p,k),i)
glViewport(0,0,W,H)
def render(x,y=0,bend=0,tip=0):
 glUniform4f(glGetUniformLocation(p,'pose'),x,y,bend,tip)
 glUniform4f(glGetUniformLocation(p,'frame'),W/H,1,0,0)
 glDrawArraysInstanced(GL_TRIANGLE_STRIP,0,354,352)
 pixels=np.empty((H,W,4),np.uint8)
 glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,pixels)
 assert glGetError()==0 and pixels[:,:,3].min()==255
 return pixels[::-1,:,:3].copy()
if __name__=='__main__':
    folder = Path('build/preview')
    folder.mkdir(exist_ok=True, parents=True)
    sheet = Image.new('RGB', (3*216, 3*480))
    for j, y in enumerate((-1, 0, 1)):
        for i, x in enumerate((-1, 0, 1)):
            image = Image.fromarray(render(x, y))
            image.save(folder/f'{j}-{i}.png')
            sheet.paste(image.resize((216, 480), Image.Resampling.LANCZOS), (216*i, 480*j))
    sheet.save(folder/'grid.png')
    print('See build/preview/grid.png')
