# 智晤圆桌 · 校园咨询室

[平面图与动线](../deliverables/studio/plan.svg) · [代码来源](scene-sources.md)

## 布局依据

[蒙哥马利县学校咨询室设施说明第 118 页](https://www.montgomeryschoolsmd.org/siteassets/district/departments/facilities/construction/project/pdf/easternmsfeasibilitystudybrochure20250916.pdf#page=118)将小圆桌、四把椅子、收纳和可遮挡的窗户组合使用。[西安电子科技大学辅导站建设标准](https://xgc.xidian.edu.cn/info/1049/4749.htm)提到轻软靠枕、宽叶绿植、无声钟和资料柜。[海南师大学生走访海口四中的记录](https://jsjy.hainnu.edu.cn/2025/1205/c572a161717/page.htm)描述了柔光、窗台植物与角落阅读区。以下是为本项目定的尺寸和陈设。

## 放样与制作顺序

室内净空 6.60 × 6.80 × 3.17 米。北向为图纸约定，桌心为 Blender 坐标原点，X 向东，Y 向北，Z 向上。对应前端坐标 (X, Z, −Y)。完成地面标高 0，北墙 y=2.70，南墙 y=−4.10。入口靠西南，沿西侧接近圆桌，桌心半径 1.40 米以内只放会谈组。朝窗看时从左至右为藏书、采光、茶水，避免背后出现整面密集书墙。

|区位|中心或范围，单位米|制作清单|
|---|---|---|
|01 会谈|中心 (0,0)，四席位于两条对角线，半径 0.975|直径 1.48 的橡木桌、金属支脚、圈毯、四把软包椅，纸巾、杯具、笔记与笔|
|02 书柜|北墙西段 x=−3.15…−1.25，y=2.18…2.68|底柜、层板、灯、五金、书挡与立放及平放的精装书。每册分离封面、脊背、单张纸，保留纸边误差|
|03 采光|北墙窗洞 x=−1.06…1.43，z=0.68…2.78|深窗台、框扇、帘轨与褶皱帘、校园远景，窗下为护墙|
|04 茶水|北墙东段 x=1.65…3.15|抽屉、柜门、灯具、托盘、陶器与挂画|
|05 休息|东侧 x≈2.86，y≈0.05|双人软座、滚边、靠枕、小圆几、盆栽，墙上布置画框和壁灯|
|06 入口与资料|南墙 x=−2.65…−1.65 为门洞，西侧留出通行带|门套、锁具、开关、挂钟、封闭收纳与墙面装饰|

灯光预案为窗外斜射日光与天空散射，书架灯和台灯补暖色。主镜头由南向北交代空间，近景检查裁纸、织物、木纹与五金。独立保存离线场景与镜头，网页沿用实时人物和交互。

## 文件与镜头

打开 [studio.blend](studio.blend)，活动相机为 `room`。场景按部位分集合，隐藏 04 至 06.1 可单独查看室内背景。室内各物件和窗外近景叶片是几何体，远处校舍是项目原有校园照片投射到三面折景上。四个座位原点沿用前端的 0.975 米半径，椅架中心外移 40 毫米。圆桌上沿建模直径 1480 毫米，圆角后外接宽约 1477.5 毫米。

[核查清单](../deliverables/studio/inventory.json)按应用修改器后的三角面计数，包括曲线和文字。11 张使用中的图像已内嵌。窗景来自主线的 `hunnan.png`，折角背景借鉴肖像分支。原工作室的双翼机和相机按展品尺寸缩放并旋转，放在入口一侧。两件作品来自 Scenario 3D Collection，采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。木皮、灰泥、毛圈布和亚麻复用 Poly Haven 的 CC0 扫描，详见[来源与修改说明](../public/licenses/seminar-models.txt)。房间沿用了现有咨询室的配色、层架照明、黄铜嵌件及四席布局，按新尺寸重新生成了室内家具和围护结构。

|镜头|内容|分辨率|最大采样|
|---|---|---:|---:|
|[room](../deliverables/studio/room.webp)|主视图|2560 × 1600|56|
|[panorama](../deliverables/studio/panorama.webp)|等距柱状全景|4096 × 2048|26|
|[corner](../deliverables/studio/corner.webp)|休息角|1920 × 1200|42|
|[guide](../deliverables/studio/guide.webp)|手记跨页|1920 × 1200|40|
|[table](../deliverables/studio/table.webp)|笔记与杯具|1600 × 1000|36|
|[library](../deliverables/studio/library.webp)|书柜及书挡|1600 × 1000|36|
|[paper](../deliverables/studio/paper.webp)|精装书顶边|1600 × 1000|36|
|[detail](../deliverables/studio/detail.webp)|裁切纹理微距|1440 × 900|42|
|[entry](../deliverables/studio/entry.webp)|入口与旧工坊藏品|1600 × 1000|36|
|[tea](../deliverables/studio/tea.webp)|陶壶与灯具|1600 × 1000|36|

## 如何检查单张纸

在 [查看器](../deliverables/studio/index.html) 选择「逐页查看」，拖动「选纸」滑块。抽出部分以朱色标示，「合上」恢复原尺寸。示例取自第二层一册 ARCHIVE 的真实纸芯、书壳和烫字三角网格，导出精度 1 微米。可通过 WebGL 2 旋转并分解这一册。房间环视使用固定视点全景，其他镜头为预渲染静帧。浏览器未启用 WebGL 2 时可查看静帧和展开全景。

在 Blender 里搜索 `Library | ARCHIVE / leaves.001`，进入编辑模式并取消选择，把光标放在纸边按 L 即可选择一张连通的纸。每册用一份纸芯网格装入相互独立的闭合纸张，封板和文字另存。每张纸两面共用一个有厚度的实体。书柜 126 册，每册 112 至 232 张，共 22,368 张。三本线圈本各 76 张，摊开的校园手记 96 张，合计 22,692 张。手记只为可见跨页排印内容，合上的书没有逐页排版。

## 复现

在仓库根目录运行。测试环境为 Python 3.13、bpy 5.3.1、Pillow。直接打开已打包的 Blender 文件无需下载贴图。查看仓库版本可运行 `npm run dev:frontend`，访问 `/deliverables/studio/index.html`。在普通浏览器中直接双击本地文件时，请使用下述打包后的单文件版，避免跨文件纹理限制。

```powershell
$env:BLEND = "blender/studio.blend"
python blender/studio_check.py
python blender/studio_book.py
python blender/studio_pack.py
# 可选，需要 Node.js、Playwright 和 Edge
node scripts/studio-browser.cjs
```

单文件版写入 `artifacts/studio/Zhiwu-Studio.html`。需要从头重建模型时，在新进程执行以下命令。脚本会初始化空场景，生成文件位于 `artifacts/studio`。中文跨页默认取系统仿宋的字形轮廓，也可通过 `GUIDE_FONT` 指定具有这些中文字形的字体文件。缺少字体时会使用英文排版。

```powershell
python blender/material_sources.py
$env:BLEND = ""
$env:SHOTS = "room:800:6"
python blender/studio_render.py
$env:BLEND = "artifacts/studio/studio.blend"
python blender/studio_check.py
python blender/studio_book.py
```

重渲染下列镜头时，`BLEND` 可指向打包版或重新生成的文件。每段依次为相机名称、宽度和采样上限。可按需选取其中一段。打包脚本优先读取 `artifacts/studio/hq-*.png`，其余镜头使用已提交的 WebP。

```powershell
$env:TAG = "hq-"
$env:SHOTS = "room:2560:56,guide:1920:40,panorama:4096:26,corner:1920:42,table:1600:36,library:1600:36,paper:1600:36,detail:1440:42,entry:1600:36,tea:1600:36"
python blender/studio_render.py
python blender/studio_pack.py
```

现有多人会谈使用另一套有日夜烘焙的轻量场景。本场景的南墙更近，直接替换 `public/office/shell.glb` 会让开场相机穿墙。接入多人实时视图需要先调整飞入轨迹、限制视角、生成低模并重烘光照和反射。
