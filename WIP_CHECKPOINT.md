# 未完成断点工作（WIP Checkpoint）

> 咨询室材质和首帧修复已通过本轮检查，仍待实体设备验收。不要直接覆盖主线。

## 基本信息

- **断点分支** [codex/frontend-best-wip-20261219-02](https://github.com/la7159764-boop/zhiwu-roundtable/tree/codex/frontend-best-wip-20261219-02)
- **基线** [codex/frontend-best-wip-20261219 · 883811d](https://github.com/la7159764-boop/zhiwu-roundtable/tree/883811d2d6901cf2e21196a0abfd93725b348fb9)，[上一份断点说明](https://github.com/la7159764-boop/zhiwu-roundtable/blob/883811d2d6901cf2e21196a0abfd93725b348fb9/WIP_CHECKPOINT.md)
- **保存日期** 北京时间 2026-12-19。本次保存对应上一轮断点待办的完成节点。未改动原断点、`codex/frontend-best` 或主线。
- **资产范围** 使用本分支的四套带骨骼师生、曲木椅和咨询室，保留桌面及移动端模型分档。未混入另一仓库早期的白人偶和旧教室模型。

## 本轮完成

1. 修复座椅材质收窄。人物织物按场景持有和释放，首屏等待桌面、地毯、衣料和人物就绪，绘制完成才撤下加载层。隐藏标签时同步隐藏引导线。
2. 改用真实高度图。Three.js r187 的凹凸采样读 R，粗糙度读 G。原包把法线分量当成高度。现在橡木使用 16 位位移 PNG，圈绒使用位移 JPG。重做六张表面图，调整人物亮部、杯口和杯垫。
3. 主题切换时整套提交光照和反射。过期结果和失败批次会释放，保留最近一次完整环境。手机缺少非必要贴图时可继续 3D 显示。房间加载失败或 WebGL 上下文丢失时释放渲染资源并切换到平面画像。
4. 补齐 [八套 Poly Haven 材质及授权](public/licenses/seminar-models.txt)、[重建与复测步骤](blender/office.md)。下载脚本校验 13 张源图，两个 WebP 打包脚本统一使用 Pillow。Blender 优先尝试 OptiX、CUDA，未找到适用设备时回退到 CPU。
5. 更新 [日间](deliverables/office/day.jpg)、[夜间](deliverables/office/night.jpg)、[左侧](deliverables/office/left.jpg)、[右侧](deliverables/office/right.jpg)、[手机日间](deliverables/office/mobile.jpg)、[手机夜间](deliverables/office/mobile-night.jpg) 和 [环视视频](deliverables/office/orbit.mp4)。独立预览使用正式圆桌组件与固定四人，未显示应用导航和角色标签。

## 验证结果

| 检查 | 本轮结果 |
| --- | --- |
| Node 24.24.0，`node --test scripts/*.test.mjs` | 53 项通过，0 失败。包含通道、贴图尺寸、预算、切换竞争、部分失败、重试和释放检查 |
| `npm run build` | vue-tsc 和 Vite 均通过。仍有两个压缩后大于 500 kB 的脚本分块提示 |
| Blender 5.3.1 Python 模块，CPU | 在隔离目录重建日夜 3072² 光照和 Draco 房间。23,112 个三角面、36,125 个顶点。重建的 shell.glb 与基线逐字节相同。确认仓库源场景内嵌 8 张图，并从该场景重新渲染 2 张中心和 32 张桌沿全景 |
| Edge，`node scripts/office-browser.cjs --frames` | 桌面、触屏模拟、视频均通过。首套 10 个环境和表面资源，环视无新增请求，首次切夜间新增 3 个。模拟丢失上下文后显示平面画像，无残余 WebGL 画布 |
| 生产版 `/#/setup` | 桌面日间、手机夜间均显示 3D。拦截四张表面贴图并返回 404 时仍显示 3D。拦截 shell.glb 并返回 404 时切换到 2D |
| 移动端单套体积 | 日间 901,214 B，夜间 854,460 B。含四张表面图，不含人物、解码器、应用脚本和显存。均小于 1 MiB |
| FFmpeg | H.264，960 × 720，24 fps，192 帧完整解码，时长 8 秒。视频按输入位置逐帧采集，编码帧率不能用作性能指标 |

## 继续工作

- 先运行 `npm ci`、`node --test scripts/*.test.mjs`、`npm run build`。浏览器检查和重新烘焙详见 [office.md](blender/office.md)。源图、渲染中间文件、采集帧、依赖及 dist 均不入库。
- **优先真机验收**。在 iOS Safari 和 Android WebView 上测试冷启动、反复切换日夜、横竖屏、后台恢复与六人环视，记录帧时间、内存、功耗及是否掉出 3D。当前桌面浏览器模拟无法覆盖这些指标。
- **显存压力**。一次 CPU 烘焙与无头浏览器并行测试出现 GL_OUT_OF_MEMORY。已将桌面水杯透射缓冲区宽高各减半，加入上下文丢失降级。最后一轮分开复测通过。尚未证明高负载下不会再次出现显存不足。降级后本次挂载保留平面画像，重新加载页面可重试 3D。
- **体积与性能**。Vite 提示入口和圆桌脚本分块约 748 kB、744 kB。后续可先在低端机测解析和首帧耗时，再决定拆分策略。此轮未变动后端和业务流程，未进行真实在线访谈联调。
