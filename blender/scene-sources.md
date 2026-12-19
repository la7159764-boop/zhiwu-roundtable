# 咨询室场景素材核查

核查范围为 [7sevenLeaf 主仓库](https://github.com/7sevenLeaf/zhiwu-roundtable) 和 [公开 fork 列表](https://github.com/7sevenLeaf/zhiwu-roundtable/forks) 中的两个仓库。用 `git ls-remote --heads` 列出 22 个分支头，按提交去重后得到 18 棵树。通过 GitHub 递归树和本地 `git ls-tree -r` 比较 Blender 文件、模型、场景贴图和前端组件。下表链接固定到核查时的提交。文件哈希均为 Git blob SHA 前缀。范围限于这些分支头，未追溯已删除文件或私有分支。

## 优先复用的内容

1. **保留咨询室的整套烘焙资源。** [源场景](consulting-office.blend)（`d07c4c59`）、[房间网格](../public/office/shell.glb)（`74328ce2`）、[曲木椅](../public/office/chair.glb)（`1cd247be`）、九张环境 WebP、六张材质 WebP 和房间代码（`7827a09f`）在 `7f9bbd26`、`4b41a43c`、`e17dfbbe` 中分别相同。可从 [建模脚本](consulting_office.py) 的 `pot`、`painting`、`books`、`desk_lamp` 复用绿植、挂画、书档和台灯。改动静态墙体或柜体后按[重建说明](office.md)重烘日夜光照和反射，保持几何 UV 与光照图配套。
2. **从工坊提取柜体与拱窗。** [工坊房间源码](https://github.com/la7159764-boop/zhiwu-roundtable/blob/3a06b07d04e7064aeae295ef1015541328ef37f3/src/components/seminar/room.ts)（`f3bb4613`）用弧线和挤出生成橡木窗拱，配青铜嵌边。双展柜用渐变模拟内部明暗。移植时按咨询室窗洞和柜深调整尺寸。独立的 [Rodin 模型包](../public/models/rodin-studio.glb)（`bbcd4cc9`）已有 Bentwood、Biplane、Robot、Camera、Rover，包内不含这套墙柜。可挑选单件，避免重复加载椅子。保留 [Scenario 来源与原始 SHA-256](../public/models/rodin-sources.json) 和 [CC BY 4.0 署名及修改说明](../public/licenses/seminar-models.txt)。
3. **沿用校园原图，改进窗外纵深。** [主线房间](https://github.com/7sevenLeaf/zhiwu-roundtable/blob/208bb4d6c297d3481ad89d087614fa9a407fd55d/src/components/seminar/room.ts)（`4cf077e4`）把凹入中庭、侧翼与近景铺地分片并衔接 UV，还提供通高玻璃、转轴门、吸音板和铭牌。[肖像分支房间](https://github.com/la7159764-boop/zhiwu-roundtable/blob/69ea29c15a224a1dfb4be1bfff574723ad50eb65/src/components/seminar/room.ts)（`b7478539`）保留 2∶1 窗景比例，折出两翼并按窗格点亮夜景，另有陶盆弧叶和地毯顶点接触影。优先验证斜视接缝和日夜亮度。主线的 `src/assets/seminar/` 五张图与 `e17dfbbe` 相同，包括 `hunnan.png`（`b8bbfd3c`）和 `seminar-room.webp`（`d870d076`）。

## 各分支核对

### 7sevenLeaf

| 分支 | 提交 | 可见素材与差异 |
| --- | --- | --- |
| `main` | [208bb4d6](https://github.com/7sevenLeaf/zhiwu-roundtable/tree/208bb4d6c297d3481ad89d087614fa9a407fd55d) | 主线程序化房间及五张研讨室图片，未见咨询室网格。 |
| `feature/campus-avatars` | [fef3443c](https://github.com/7sevenLeaf/zhiwu-roundtable/tree/fef3443c29e0776a483d4ab1c545a962a8bc059e) | 房间、图片和四份主角模型与主线相同，圆桌组件有差异。 |
| `feature/model` | [033ad651](https://github.com/7sevenLeaf/zhiwu-roundtable/tree/033ad6518aef2bce7afd9774c668ff53f74075a9) | 房间和图片与主线相同，四份人物模型哈希不同。 |
| `feat/live-interview-delivery` | [8c57394f](https://github.com/7sevenLeaf/zhiwu-roundtable/tree/8c57394faa105ee818780e8bb8048155a23c56e0) | 未见独立 GLB、Blender 场景或研讨室资源目录。 |
| `feat/mobile-app-shell` | [31395a8a](https://github.com/7sevenLeaf/zhiwu-roundtable/tree/31395a8a059e618037f317278a4f86b9d522f8a4) | 未见独立 GLB、Blender 场景或研讨室资源目录。 |
| `feat/offline-replay` | [0a175a45](https://github.com/7sevenLeaf/zhiwu-roundtable/tree/0a175a4526280596ee1b1c9624df47c341aebb77) | 未见独立 GLB、Blender 场景或研讨室资源目录。 |
| `prototype/frontend` | [3e65cf01](https://github.com/7sevenLeaf/zhiwu-roundtable/tree/3e65cf010eab66411a8b7c0854a81a92356308f6) | 未见独立 GLB、Blender 场景或研讨室资源目录。 |

### azimiao-coder

| 分支 | 提交 | 可见素材与差异 |
| --- | --- | --- |
| `main` | [1ea4096f](https://github.com/azimiao-coder/zhiwu-roundtable/tree/1ea4096fc747837cd645a792ed7e55cd00efb4dd) | 圆桌组件 971b972e 用圆形地面、锥台立柱和底盘，可参考低成本底座。 |
| `zhou-qianduan` | [8a2b4ca0](https://github.com/azimiao-coder/zhiwu-roundtable/tree/8a2b4ca0184d62ee380efede32c1f7c4886eb5ed) | 圆桌组件 a3d99df6 用哑光圆柱桌面与金属圆环包边，未见独立房间模型。 |
| `feat/live-interview-delivery` | [8c57394f](https://github.com/azimiao-coder/zhiwu-roundtable/tree/8c57394faa105ee818780e8bb8048155a23c56e0) | 与上游同名分支指向同一提交。 |
| `feat/mobile-app-shell` | [31395a8a](https://github.com/azimiao-coder/zhiwu-roundtable/tree/31395a8a059e618037f317278a4f86b9d522f8a4) | 与上游同名分支指向同一提交。 |
| `feat/offline-replay` | [0a175a45](https://github.com/azimiao-coder/zhiwu-roundtable/tree/0a175a4526280596ee1b1c9624df47c341aebb77) | 与上游同名分支指向同一提交。 |
| `prototype/frontend` | [3e65cf01](https://github.com/azimiao-coder/zhiwu-roundtable/tree/3e65cf010eab66411a8b7c0854a81a92356308f6) | 与上游同名分支指向同一提交。 |

### la7159764-boop

| 分支 | 提交 | 可见素材与差异 |
| --- | --- | --- |
| `main` | [5d24f561](https://github.com/la7159764-boop/zhiwu-roundtable/tree/5d24f5613836f1485ac54d1c79add17c8e2a18e9) | 房间、图片与上游主线相同，四份人物模型哈希不同。 |
| `feat/local-qwen-server-orchestrator` | [52556c80](https://github.com/la7159764-boop/zhiwu-roundtable/tree/52556c80dbe64c60ae09e3cdff2955b91d48c5be) | 房间、图片与本 fork 主线相同，圆桌组件不同。 |
| `fix/backend-audit-and-mentor-requirements` | [982d618f](https://github.com/la7159764-boop/zhiwu-roundtable/tree/982d618f78fa613ddf3b6e77784cd4850ae05c20) | 房间、图片与圆桌组件均与本 fork 主线相同。 |
| `codex/blender-portraits` | [69ea29c1](https://github.com/la7159764-boop/zhiwu-roundtable/tree/69ea29c15a224a1dfb4be1bfff574723ad50eb65) | 窗景、接触影和盆栽见上，另有独立肖像资产。 |
| `codex/rodin-studio` | [3a06b07d](https://github.com/la7159764-boop/zhiwu-roundtable/tree/3a06b07d04e7064aeae295ef1015541328ef37f3) | 工坊双展柜、拱窗及五件模型，见上。 |
| `codex/frontend-best` | [7f9bbd26](https://github.com/la7159764-boop/zhiwu-roundtable/tree/7f9bbd269f17e58dd5bf08d3a05bfdafeeb38487) | 与断点 03 共用咨询室资源，圆桌组件 72cc6d42 与断点 03 的 cb77e2f0 有差异。 |
| `codex/frontend-best-wip-20261219` | [883811d2](https://github.com/la7159764-boop/zhiwu-roundtable/tree/883811d2d6901cf2e21196a0abfd93725b348fb9) | 源场景、壳和椅子与断点 02 相同，九张环境图、六张材质图及房间组件不同。 |
| `codex/frontend-best-wip-20261219-02` | [4b41a43c](https://github.com/la7159764-boop/zhiwu-roundtable/tree/4b41a43c085e995c0737d05b61a8a1b64ce76052) | 咨询室环境与材质更新，保留原有几何。 |
| `codex/frontend-best-wip-20261219-03` | [e17dfbbe](https://github.com/la7159764-boop/zhiwu-roundtable/tree/e17dfbbe1982472c4b4f4a7aa34e56f29307284d) | 本次核对基线，沿用断点 02 的环境和表面贴图。 |
