# 人像精细配准参考

这里保留了 3.2 基础流程和后来确认的 3.3 B2 人像优化代码，供研究固定构图中的五官、肩膀和遮挡。普通换图请使用根目录的 prepare.py。默认 Android 着色器将 portrait 常量设为 0，以免旧构图的发梢、嘴角和颈部区域作用于其他主体。

- register.py 和 residual.py 用水平轨迹、边界约束和残余光流校正左右运动。
- elevation.py 和 refine_pitch.py 建立较粗的俯仰场。build_surface.py 生成两侧共享正面的连续曲面，align_b.py 与 smooth_b.py 做局部配准与平滑。
- perspective.py 调整投影，register_ink.py 以双向光流微调脸部线条。measure.py 比较映射残差，输出单位是原画像素。
- points.txt 每行由六组平视坐标组成，顺序是 h0 到 h5。elevations.txt 的第一列是从 1 起算的水平点编号，后面依次为三组俯视和三组仰视坐标。两份数值文件仅用来展示点位分组和编号关系，未包含原图。

如要移植这一分支，在独立目录复制本目录的脚本和两份坐标表。先按自己的素材重新标点，保留编号语义或同步修改脚本中的编号范围。调整脸部裁切框、手腕和肩颈遮罩。将自己生成的 pair、mid、wide、pitch、high、low 六张拼图放到该目录的 app/assets 下。在 Linux 环境运行 `bash run.sh`，将覆盖该目录中的映射和中间结果。原构图的素材未分发，直接使用示例热气球或任意新图搭配旧坐标不会得到有意义的结果。

验证后才将 match.bin 与 elev.bin 一起替换到主项目，保留同批素材的 edge.bin。若启用专用遮罩，需要在 window.vert 和 window.frag 两处把 portrait 改成 1，并重设所有以原画像素表示的区域。最后重复斜向和极限角度的人工检查。
