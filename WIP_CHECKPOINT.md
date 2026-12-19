# 未完成断点工作（WIP Checkpoint）

> 校园咨询室的 Blender 高模和独立查看器已完成。原多人会谈仍使用轻量烘焙场景。新布局的实时替换工作留在独立分支，未合并主线。

- **断点分支** [codex/frontend-best-wip-20261219-04](https://github.com/la7159764-boop/zhiwu-roundtable/tree/codex/frontend-best-wip-20261219-04)
- **上一轮** [e17dfbb · 人物高模、皮肤材质与回答动作](https://github.com/la7159764-boop/zhiwu-roundtable/blob/e17dfbbe1982472c4b4f4a7aa34e56f29307284d/WIP_CHECKPOINT.md)
- **保存日期** 2026-12-20。制作基于上游主线和两个公开 Fork 共 22 个分支头，见[逐分支核查表](blender/scene-sources.md)。

![圆桌及休息角](deliverables/studio/room.webp)

## 从这里打开

|用途|文件|
|---|---|
|继续建模|[可编辑场景，已内嵌贴图](blender/studio.blend)|
|看平面布局|[尺寸与入室动线](deliverables/studio/plan.svg)|
|检查细节|[手记跨页](deliverables/studio/guide.webp) · [藏书](deliverables/studio/library.webp) · [纸边微距](deliverables/studio/detail.webp) · [茶席](deliverables/studio/tea.webp)|
|环视与拆书|[独立查看器](deliverables/studio/index.html) · [全景展开图](deliverables/studio/panorama.webp)|
|重建与复测|[来源、制作步骤与镜头参数](blender/studio.md) · [几何统计](deliverables/studio/inventory.json) · [素材署名](deliverables/studio/CREDITS.md)|

运行 `npm run dev:frontend` 后访问 `/deliverables/studio/index.html`。也可以运行 `python blender/studio_pack.py`，双击 `artifacts/studio/Zhiwu-Studio.html` 离线查看。打包使用 Pillow，已有仓库内 WebP 时无需运行 Blender。按 H 隐藏界面，左右键切换镜头，点「逐页查看」拆解一册 184 张纸的书。

## 资产和验证

- 房间净尺寸 6.60 × 6.80 × 3.17 米，保留原项目四席锚点和桌面高度。书柜、帘布、茶席、休息角、入口陈列和桌上物件独立建模。室外远景使用校园图片，窗前树叶为三维几何。
- Blender 5.3.1 读回 2,321 个对象和 1,568,128 个三角面，11 张使用中的图像均已内嵌。10 个机位包含 9 张静帧和 1 张 4096 × 2048 全景。
- 126 册书共 22,368 张闭合纸张，另有三本线圈本和一本手记，共 22,692 张。纸张独立连通，同册共用一个网格对象。闭合边、正厚度和层间距检查通过。独立审核复核了藏书与手记的连通分量及非流形边。
- Node 测试 58 项通过，类型检查与 Vite 构建通过。Edge 桌面和手机尺寸模拟检查了离线载入、环视缩放、平面图、选纸与合上。手机尺寸使用浏览器模拟，未在物理手机上验证。

## 下一步

新房间南墙位于 Blender y=−4.10 米。原开场相机使用更长的纵深，直接替换会穿墙。若要作为多人会谈的默认环境，先改 `camera.ts` 和 `RoundtableScene.vue` 的飞入与相机边界，再另做低模、光照 UV、日夜烘焙与反射图。保留独立动态人物和转桌，复测移动场景体积、入座路径与切换镜头。
