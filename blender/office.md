# 咨询室与预渲染光照

[日夜环视实录](../deliverables/office/orbit.mp4) · [左侧](../deliverables/office/left.jpg) · [右侧](../deliverables/office/right.jpg) · [手机预览](../deliverables/office/mobile.jpg)

[咨询室源场景](consulting-office.blend)包含木饰面、两侧档案柜、证书与挂画、台灯、百叶窗、绿植、等候座椅和灯具。原来的桌椅、人物与设备仍按会议动态组合。校园窗景单独放在玻璃后方，便于移动相机时产生视差。

## 旋转时如何保持光影连续

- 用 Cycles 将墙面、柜体、地面和装饰品的直接光、漫反射回弹、发光与遮挡烘焙到同一张 UV 贴图。日间与夜间各生成一套。室内模型合并成一个 21,658 三角面的网格，摄像机改变位置时仍能看到正确的遮挡关系。
- 桌心用一张 360° 全景提供环境反射。沿桌沿半径 0.69 米、离地 0.79 米的位置，每隔 22.5° 离线渲染一张完整的经纬全景。每种主题的 16 张全景打包到一张 1024 × 512 图集。
- 桌面的世界坐标决定相邻两个采样位置。视线反射方向决定每张全景内的取样坐标。两份结果按角度混合，第 16 个位置与第 1 个位置首尾相接。旋转不会逐帧加载图片。
- 静态光影已经算好，桌面反射是预计算光场的近似。人物、手势、杯子和电脑等会变化的物件仍由 WebGL 绘制，静态全景里没有动态人物的实时倒影。手机不运行光追，也不开实时阴影贴图。

## 开销与复测

手机按当前主题加载 1536 × 1536 的光照图，桌面为 3072 × 3072。在 Chrome 390 × 844 触屏模拟中，四人圆桌的首套日间环境资源合计 823,942 字节，含椅子、房间、校园图、日间光照与两张反射资源。转桌和左右环视新增 0 个环境请求，首次切到夜间另取 199,300 字节。数字为编码后的资源体积，不含人物、应用脚本或解码后的显存。实体手机的帧率和功耗尚未实测。

在仓库根目录用 Blender 5.3、Python 和 ImageMagick 重建。原始渲染输出写到 Git 忽略的 `artifacts/office`，发布资源写到 `public/office`。第一步会从脚本重建源场景，手工修改请先另存。第二步需要支持 OptiX 的 GPU 或使用 CPU 渲染。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/consulting_office.py
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/office_views.py
python blender/office_pack.py
Copy-Item artifacts/office/office.blend blender/consulting-office.blend
node --test scripts/office.test.mjs
npm run build
```
