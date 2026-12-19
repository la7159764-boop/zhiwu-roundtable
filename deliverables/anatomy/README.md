# 四人全身重建与 Blender 材质预览

[打开 40 秒双视口视频](material-preview.mp4) · [网页日景](day.jpg) · [夜景](night.jpg) · [四人近景](actors.jpg) · [手机模拟](mobile.jpg) · [复测数据](audit.json)

视频来自 Blender 5.3 的两个 Material Preview 视口，左侧为完整站姿，右侧为头肩特写。两侧显示同一个角色。全身视口每段绕行一周，面部视口在两侧约 45° 之间转动。每段包含眨眼、微笑、开口和收唇。视频按 24 fps 逐帧采集，1920 × 1080，共 960 帧，无音轨。没有把布料模拟速度或视口刷新速度当作实时帧率。

| 起点 | Blender 文件 | 身高设定 | 两眼骨中心间距 | 桌面三角面 | 手机三角面 |
|---|---|---:|---:|---:|---:|
| 00:00 | [女学生](../../blender/fullbody/student-f.blend) | 164 cm | 60.5 mm | 122,856 | 44,396 |
| 00:10 | [男学生](../../blender/fullbody/student-m.blend) | 176 cm | 63.2 mm | 146,118 | 49,154 |
| 00:20 | [女导师](../../blender/fullbody/teacher-f.blend) | 167 cm | 61.4 mm | 163,788 | 54,236 |
| 00:30 | [男导师](../../blender/fullbody/teacher-m.blend) | 179 cm | 65.3 mm | 240,914 | 76,782 |

四个文件均内嵌贴图。打开后可用 Z 菜单选择材质预览。切换叠加层可查看骨架，在对象数据属性中选中 Dermis 可调节相对形态键。Garment 有独立蒙皮、布料模拟和 1.8 mm 厚度。完整皮肤先参与碰撞，后面的 Under clothing 修改器遮住衣服里面的面。调整服装时可单独关闭这个遮罩。身体碰撞外距 3 mm，服装碰撞与自碰撞间距均为 3 mm。已逐个打开四份文件试算前五帧并核对顶点有限值，整段动态接触仍需按具体动作复核。

## 骨架和形变

- [243 根骨骼](../../blender/anatomy.py)包括变形骨、面部和辅助控制。由 MPFB 默认骨架扩展而来。胸腰段与颈段按 24 个可动椎体分段，增加肋骨、腕骨、跗骨和跖骨。网页用逆运动学定位脚踝和膝盖，独立控制肩带、前臂旋转、手腕与手指。骨架数量和医学关节总数的定义不同。
- [428 条连接记录](../../blender/articulations.json)逐条标出连接部位、从属控制和运动方式。左右小关节、肋骨连接、颅面连接、牙槽连接分别记数。固定连接继承所属骨的变换，复合关节可共用同一控制。这是动画映射表，不代表 428 个独立自由度或经医学鉴定的完整关节清单。
- 面部使用同一张皮肤图和连续口周几何，独立眼球、眉睫、牙齿、舌头。六个面部形态键控制眨眼、张口、微笑、噘唇、抬眉和横向展唇。另有左右肩、上臂、前臂、大腿、小腿共十个肌群表面形态键。模型用于角色动画，不包含逐块肌肉的解剖实体、肌腱和组织力学。
- 网页采用独立服装网格、预留间距、蒙皮和形态键。Blender Cloth 求解器仅在 Blender 中运行。数值为模型设定与文件测量结果，不能用来判断真实个人的身体状况。高模预览下拉框中的历史 PR #5 仍指向旧版，和本次四个可编辑的源文件分开保留。

## 参考资料与来源

[关节的分类与统计口径](https://my.clevelandclinic.org/health/body/25137-joints) · [关节结构分类](https://openstax.org/books/anatomy-and-physiology-2e/pages/9-1-classification-of-joints) · [脊柱](https://www.ncbi.nlm.nih.gov/books/NBK525969/) · [肋骨](https://teachmeanatomy.info/thorax/bones/ribcage/) · [颅骨](https://teachmeanatomy.info/head/osteology/skull/) · [肩部肌群](https://www.ncbi.nlm.nih.gov/books/NBK534836/) · [手部](https://www.ncbi.nlm.nih.gov/books/NBK279362/) · [足踝](https://www.ncbi.nlm.nih.gov/books/NBK624283/) · [眼睑](https://www.ncbi.nlm.nih.gov/sites/books/NBK482304/?report=reader) · [口轮匝肌](https://www.ncbi.nlm.nih.gov/books/NBK545169/) · [Blender 布料碰撞](https://docs.blender.org/manual/en/5.3/physics/cloth/settings/collisions.html)

基网、权重、服装、形态键来自 [MPFB 数据](https://github.com/makehumancommunity/mpfb2/tree/232321450cb8f1090efb30dd70465c6749dc94d6/src/mpfb/data) 和 [MakeHuman 资源库](https://static.makehumancommunity.org/assets/assetpacks.html)。[来源清单](../../public/licenses/seminar-models.txt)列明了系统资产、MRT 西装及 Mika Suominen 面部形态键。历史对照使用[胡的 PR #5 原始坐姿模型](../campus/original-pr5.mp4)。

## 从仓库根目录复现

已有源文件可以直接打开。以下前四条命令用于重新下载素材并覆盖生成的角色与连接表，运行前保存自己对模型的编辑。使用 Blender 5.3、Python、FFmpeg 和 Node。

```sh
python -m pip install requests Pillow
python blender/human_sources.py
python blender/joint_map.py
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/anatomy.py --
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/check_anatomy.py
blender --factory-startup --disable-autoexec --window-geometry 40 40 1920 1080 --python-exit-code 1 --python blender/material_preview.py --
ffmpeg -framerate 24 -i artifacts/material-movie/%04d.png -frames:v 960 -vcodec libx264 -preset veryfast -crf 16 -pix_fmt yuv420p -movflags +faststart -an material-preview.mp4
npm ci
node --test --test-concurrency=1 scripts/*.test.mjs
npm run build
```

请在新开的 Blender 进程中运行录制脚本，它会依次载入文件并在完成时退出。只试拍四个角度可在最后的 `--` 后附加 `--sample`。录制时保持窗口可见。脚本在当前录制进程中将视口标题栏切换成紧凑版，保留 Blender 原生着色模式选择器和右侧修改器面板。
