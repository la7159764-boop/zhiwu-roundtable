# 未完成断点工作（WIP Checkpoint）

> **状态：未完成断点工作 — 仅用于完整保存 Codex 中途进度，请勿当作已验收版本合并或覆盖主线。**

## 基本信息

- **断点分支**：`codex/frontend-best-wip-20261219`
- **基线分支 / 提交**：`codex/frontend-best`（`b094c3c`，远端保持未改动）
- **来源工作树**：`C:/Users/Lenovo/.codex/worktrees/frontend-best/数据`（本地原样保留，未切换分支、未清理改动）
- **中断时间与原因**：北京时间 2026-12-19 17:44:01，Codex 触及使用上限（`usage_limit_exceeded`，提示 21:55 后重试）

## 已完成并完整打包的内容（共 24 个变更文件）

### 已修改（15 个跟踪文件）
- `blender/consulting-office.blend`（6,285,540 字节，已执行 `pack_all()` 内嵌 8 张贴图）
- `blender/consulting_office.py`（接入材质管线、折叶绿植、壁灯/浮雕/边几/挂钟/桌面摆件等细节）
- `public/office/day.webp`、`day-small.webp`、`day-views.webp`、`day-probe.webp`
- `public/office/night.webp`、`night-small.webp`、`night-views.webp`、`night-probe.webp`
- `public/office/shell.glb`（Draco 编码 23,112 面 / 36,125 顶点）
- `src/components/RoundtableScene.vue`（桌面橡木贴图切换为本地 `public/surfaces/oak-*.webp`、金属/玻璃杯质感调整）
- `src/components/seminar/campusSkins.ts`（座椅粗糙度与环境光强度调整、释放织物纹理）
- `src/components/seminar/face.ts`（织物纹理细节、粗糙度与边缘光/皮肤散射近似）
- `src/components/seminar/room.ts`（地毯切换为 `public/surfaces/rug.webp`、窗玻璃反射层）

### 新增（9 个原未跟踪文件）
- `blender/material_sources.py`（按 MD5 下载 Poly Haven CC0 贴图）
- `blender/office_materials.py`（Cycles 材质配方与动态物体色板）
- `blender/pack_surfaces.py`（用 ImageMagick 将材质图打包为 WebP）
- `public/surfaces/cloth.webp`
- `public/surfaces/oak-1024.webp`
- `public/surfaces/oak-512.webp`
- `public/surfaces/oak-detail-1024.webp`
- `public/surfaces/oak-detail-512.webp`
- `public/surfaces/rug.webp`

## 这次核对过的检查结果

- `node --test scripts/*.test.mjs`（9 个测试文件、共 51 项前端测试）：**51 通过 / 0 失败**（其中 `scripts/office.test.mjs` 的 3 项咨询室合批与单套移动包体 < 1 MiB 校验全部通过）。
- `npx vue-tsc --noEmit`：**失败（退出码 2）**，存在 2 处类型错误，见下方断口 1。
- 另一个 Codex 工作树 `portraits37`（`codex/blender-portraits`）：工作区干净，无未提交改动。

## 未完成断口与待办

1. **类型检查与生产构建未通过**：`src/components/seminar/campusSkins.ts` 第 76–77 行直接访问 `seat.material.roughness` 和 `seat.material.envMapIntensity`，报错 `Property 'roughness' / 'envMapIntensity' does not exist on type 'Material<MaterialEventMap>'`。修复类型收窄前 `npm run build` 无法通过，`dist/` 仍为上一轮 16:54:25 构建结果。
2. **未做本轮视觉实拍与录屏更新**：尚未启动浏览器核对新材质在桌面/手机、日/夜下的实际画面；`deliverables/office/` 中的截图与 `orbit.mp4` 仍为上一轮 `b094c3c` 产物。
3. **未补充授权署名与重建文档**：`public/licenses/seminar-models.txt` 尚未登记新增的 Poly Haven CC0 贴图来源（`oak_veneer_02`、`wool_boucle`、`walnut_veneer_02`、`rough_linen`、`poly_wool_herringbone`、`plastered_wall`、`floor_tiles_02`、`cotton_jersey`）；`blender/office.md` 与 `README.md` 尚未写入 `material_sources.py` 与 `pack_surfaces.py` 重建步骤。
4. **贴图通道细节待复核**：`src/components/RoundtableScene.vue` 同时把 `oak-detail-*.webp` 赋给 `bumpMap` 和 `roughnessMap`，而 `blender/pack_surfaces.py` 将 normal G、roughness（arm G）、AO（arm R）分别编码在 R、G、B 通道；Three.js 中 `bumpMap` 与 `roughnessMap` 默认均读取 G 通道，建议恢复后核对橡木凹凸表现。
5. **被 `.gitignore` 忽略的中间产物未入库**：`artifacts/materials/`（约 10.97 MB，Poly Haven 1K 原始贴图，可通过 `blender/material_sources.py` 重新下载）和 `artifacts/office/`（约 23.08 MB 临时渲染与日志）保持忽略未提交；`blender/consulting-office.blend` 已内嵌 8 张贴图。
