# 智晤圆桌人物资产

`portraits/` 目录内有 14 位学生和 23 位导师的独立 Blender 工程。每个文件含座位骨架、顶点着色网格、正交肖像相机、渐变背景和摄影棚灯光。打开文件后可在材质预览中查看服饰和五官，按 F12 渲染头像。

角色卡片从 `public/portraits/` 加载同名的 640 × 640 WebP。桌面端只请求已入席人物的 Draco 压缩 GLB。每人有一个网格、一个材质和 16 根骨骼。实际绘制使用原网格，光标拾取使用跟随骨骼的包围盒。解码失败时保留原有校园模型作为后备，无 WebGL 时使用同一人物的平面画像。

## 房间和圆桌

手机和桌面共用 Three.js 房间。圆桌、椅子、人物、桌面道具和发言指示位于同一个旋转组。发言变化时，只旋转这个组，沿最短方向把发言人送到观察者对面。房间、窗景、灯光和相机都独立于桌子。用户仍可以手动环视。减少动态效果模式下圆桌直接对位。

小屏和触控设备按需加载 `public/portraits/mobile/` 中的轻量 3D 模型。每人约 2.4 万个三角面，共用高精度版本的骨架。Blender 在导出时将局部环境遮蔽烘焙到顶点颜色。房间灯光仍在渲染时生效。只有 WebGL 不可用或基础骨架加载失败时才启用平面后备视图。

调整人物源文件后，在仓库根目录运行以下命令更新手机网格。末尾可加 `-- stu-research-eng teacher-research` 只处理指定人物。

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --python-exit-code 1 -P blender/mobile_meshes.py
```

`node --test scripts/mobile-stage.test.mjs` 检查 2 至 6 人换席时物体相对位置、跨首尾旋转、连续切换与手动环视后的对位。

## 重建

在仓库根目录使用 Blender 5.3。脚本从既有的 `blender/white-person.blend` 读取骨架，使用 `portraits.py` 中的角色参数生成全身坐姿、发型、衣饰和五官。角色外观是为虚拟人设设计的风格化造型。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 --python blender/portraits.py -- stu-research-eng T01_positioning
```

省略末尾的角色键可重建全部人物。重建会覆盖选中人物的 .blend、.glb 和 .webp，请先保存手工修改。网页模型导出时骨架处于中性朝向，头像渲染时才转向肖像相机。保存的 .blend 使用相对渲染路径。

新增角色时同步更新 `src/services/avatars.ts` 中的映射。旧别名沿用对应人物，未知 ID 按角色类型稳定匹配现有造型。用 `node --test scripts/portraits.test.mjs` 校验源文件、实际解码后的面数、颜色、骨骼和头像映射。
