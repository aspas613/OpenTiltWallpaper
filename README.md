# OpenTiltWallpaper

让 Android 动态壁纸随手机倾斜改变视角。先用彩色热气球跑通流程，再换成自己的照片或手绘分层图。示例通过代码生成，无需模型权重、云端账号或额外素材包。

**[换图与人像制作指南](GUIDE.md) · [离线标注工具](landmarks.html) · [人像优化参考](reference/portrait/README.md) · [MIT](LICENSE)**

| 手头的素材 | 命令 | 能做到什么 |
| --- | --- | --- |
| 没有素材 | `python prepare.py demo` | 生成热气球的 12 个视图、对应点、天空和完整壁纸资源 |
| 一张照片 | `python prepare.py photo input/photo.jpg` | 整张图随倾斜平移，有裁切 |
| 补全背景和透明主体 | `python prepare.py layers input/background.png input/h2.png` | 前后景产生相对位移，主体保持原貌 |
| 背景、12 张主体图和对应点 | `python prepare.py multi input` | 左右、俯仰、斜向连续变换，可停在中间角度 |

照片里看不到的侧脸需要另外绘制、拍摄或渲染。项目不含自动抠图或生成其他视角的模型。换图发生在构建阶段，每换一组素材要重新打包。

## 先跑通一个例子

推荐 Linux x86-64 或 WSL2，Python 3.12、JDK 21、zip 与 Android SDK。准备 Android SDK Platform 36 和 Build-Tools 35.0.0。下载并解压仓库后，在含有本文件的目录运行以下命令。若 SDK 装在别处，请修改第一行。

```bash
export ANDROID_HOME="$HOME/Android/Sdk"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python prepare.py demo
bash build.sh
```

安装 `build/OpenTilt-debug.apk`，打开 **OpenTilt**。先向左右拖，再画一个圆，松手观察回正。轻点预览区可以隐藏设置。选好轻柔、标准或强烈，点「设为动态壁纸」，在系统界面确认。可选用 `adb install -r build/OpenTilt-debug.apk` 安装。

- 手机需要 Android 8.0 以上、OpenGL ES 3.0 和系统动态壁纸支持。无方向传感器时可在应用内拖动预览。
- 手机是否能单独设为锁屏由系统决定。系统时钟和通知仍由系统绘制。
- 如果使用自定义 SDK 路径，设定 `BUILD_TOOLS` 指向工具目录，`ANDROID_JAR` 指向 android.jar。
- 脚本会在本地生成调试密钥，重复构建可覆盖安装。删除 build 目录会同时删除该密钥。正式分发时请用自己的发布密钥签署 `build/unsigned.apk`，并更换包名。不同签名的同名安装包不能互相覆盖。

## 不装手机也能看

Linux 环境需要支持 ES 3 的 Mesa EGL 和 GLES 动态库。执行以下命令可离屏编译实际着色器，从 APK 读取纹理并检查示例。

```bash
python -m pip install PyOpenGL
python renderer.py build/OpenTilt-debug.apk
python smoke.py build/OpenTilt-debug.apk
```

查看 `build/preview/grid.png`。中间是正面，四角是对角线极限。未打包时可以省略 APK 路径，直接读取 app/assets。smoke.py 对热气球示例做静止、变化与跨界检查，阈值不适用于纯色或低对比度照片。

可选的 `bash robo/run.sh` 运行 8 项 Android 单元测试，覆盖设置、手势、回正、传感器、资源尺寸和壁纸服务。离线运行需在 `robo/lib` 准备 Robolectric 4.16.1、JUnit 4.13.2、API 36 的 android-all、AndroidX Test monitor 与 espresso-idling-resource 的 classes.jar 及传递依赖。源码包不分发这些依赖。实机耗电、刷新率和厂商锁屏兼容性需要单独验证。

## 它如何工作

1. `prepare.py` 根据同名点拟合随视角变化的轨迹，离线计算从目标位置反查两张原画的坐标。存储的是采样坐标偏移和轮廓距离。
2. `app/assets/window.vert` 按当前倾角查询水平和俯仰映射，先对齐几何。片元着色器 `window.frag` 再融合颜色与边缘。相机可以连续移动，无需保存每个角度的图片。
3. `app/src/Tilt.java` 校准零点并抑制抖动，`Travel.java` 用时间差平滑相机。`Scene.java` 负责 GPU 纹理、渲染和显示帧回调，`DuskService.java` 接入系统动态壁纸。实际帧率受 GPU、系统和屏幕影响。
4. `reference/portrait` 保存针对人像的精细配准流程。默认配置关闭原构图专用的嘴唇、下颌和发梢区域，避免错套在新图上。

## 隐私、贡献与授权

应用无需联网权限。脚本会将处理后的图片和映射打入 APK，拿到 APK 的人有机会提取素材。请只分发有权公开的作品。建议将私人输入放入已忽略的 input 目录，提交前检查暂存区，别把密钥、原片或录屏提交进来。

欢迎提交改进。报告接缝时请附复现模式、手机型号、系统版本、倾斜方向和大致位置。优先用热气球演示，或只提供可公开的局部截图。

本仓库代码、说明与程序化示例采用 [MIT 许可证](LICENSE)。允许修改、商用和再分发，复制软件或其重要部分时须保留版权与许可声明。另行导入的照片、字体、第三方工具和依赖各自遵循其授权。
