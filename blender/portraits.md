# 智晤圆桌人物资产

`portraits/` 目录内有 14 位学生和 23 位导师的独立 Blender 工程。每个文件含座位骨架、顶点着色网格、正交肖像相机、渐变背景和摄影棚灯光。打开文件后可在材质预览中查看服饰和五官，按 F12 渲染头像。

网页按角色键从 `public/portraits/` 加载同名的 640 × 640 WebP 和 Draco 压缩 GLB。每人有一个网格、一个材质和 16 根骨骼。实际绘制使用原网格，光标拾取使用跟随骨骼的包围盒。进场时只请求已入席的模型。解码失败时保留原有校园模型作为后备，无 WebGL 时使用同一人物的平面画像。

## 重建

在仓库根目录使用 Blender 5.3。脚本从既有的 `blender/white-person.blend` 读取骨架，使用 `portraits.py` 中的角色参数生成全身坐姿、发型、衣饰和五官。角色外观是为虚拟人设设计的风格化造型。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 --python blender/portraits.py -- stu-research-eng T01_positioning
```

省略末尾的角色键可重建全部人物。重建会覆盖选中人物的 .blend、.glb 和 .webp，请先保存手工修改。网页模型导出时骨架处于中性朝向，头像渲染时才转向肖像相机。保存的 .blend 使用相对渲染路径。

新增角色时同步更新 `src/services/avatars.ts` 中的映射。旧别名沿用对应人物，未知 ID 按角色类型稳定匹配现有造型。用 `node --test scripts/portraits.test.mjs` 校验源文件、实际解码后的面数、颜色、骨骼和头像映射。
