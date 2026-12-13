<div align="center">

# 霜鳞堡 3.0｜银翼门楼

**Frostscale Keep — Silver-Wing Gatehouse**

一座以银龙为建筑语言的中世纪城堡，用 Blender 建模、three.js 渲染，打包成**单个离线 HTML 文件**即可漫游。

[在线体验](https://moonlight-wanderer-0406.github.io/frostscale-keep/) · [下载离线版](https://github.com/moonlight-wanderer-0406/frostscale-keep/releases) · [English](#english)

![峡湾全景](review/峡湾全景.png)

</div>

## 简介

场景中没有任何独立的整龙生物模型或整龙雕像——银龙只作为建筑语言存在：

- **远看轮廓**：门楼、主塔与翼形构件从承重结构中生长出来。
- **近看材质**：旧银色叠鳞屋瓦、门额龙首浮雕、庭院的翼肋铺地。
- **环境**：冬暮、石桥、城墙、向峡湾下降的岩岸，以及 Blender 导出的循环水面。

| 龙纹门楼 | 东墙回望 |
| :---: | :---: |
| ![龙纹门楼](review/龙纹门楼.png) | ![东墙回望](review/东墙观龙.png) |

## 快速开始

### 直接体验

- **在线**：打开 [GitHub Pages](https://moonlight-wanderer-0406.github.io/frostscale-keep/)。
- **离线**：从 [Releases](https://github.com/moonlight-wanderer-0406/frostscale-keep/releases) 下载 `index.html`，双击用 Chrome / Edge 打开即可，无需联网、服务器或 Blender。

> 需要支持 **WebGL 2** 的浏览器，有硬件加速时体验更佳。

### 操作

| 按键 | 功能 |
| --- | --- |
| `1`–`5` | 切换机位 |
| `R` | 复位 |
| `T` / 「导览」 | 从桥进门、经庭院走到东墙（约 24 秒），再按或任意输入结束 |
| `X` | 切换环绕 / 自由飞行 |
| `W` `A` `S` `D` / `Q` `E` | 自由飞行移动 / 升降（无碰撞） |
| 鼠标拖动 · 滚轮 · 触屏手势 | 旋转 · 缩放 |
| `空格` | 暂停环境动画 |
| `H` | 隐藏界面 |

## 从源码构建

本仓库使用 [Git LFS](https://git-lfs.com/) 存储 `.blend`、`.glb` 与图片，克隆前请先安装：

```bash
git lfs install
git clone https://github.com/moonlight-wanderer-0406/frostscale-keep.git
cd frostscale-keep
npm ci
npm run build        # 生成 dist/index.html（内嵌模型的单文件）
```

### 修改模型

```bash
# 1. 在 Blender 中编辑并保存 art/Frostscale.blend，然后导出 GLB
blender -b art/Frostscale.blend --python-exit-code 1 --python scripts/export_blend.py

# 2. 重新打包网页
npm run build
```

从生成脚本完整重建几何与材质（**会覆盖** `art/Frostscale.blend`，不保留手工编辑）：

```bash
blender -b --factory-startup --python-exit-code 1 --python scripts/make_scene.py
```

## 项目结构

```text
.
├── art/                 # Blender 工程与导出的 GLB 场景
├── reference/           # 概念图、设计说明与制作提示词
├── review/              # 实景截图、路线验证与 Blender 回读数据
├── scripts/
│   ├── make_scene.py    # 由脚本生成整座场景（castle / dragon / landscape / courtyard）
│   ├── export_blend.py  # .blend → .glb
│   ├── build.mjs        # 打包为单文件 HTML
│   └── verify*.py       # 浏览器与 Blender 验收脚本
└── src/                 # three.js 运行时、机位与导览逻辑
```

## 验收

`review/` 中保存了最终离线页面的实景截图、路径验证和 Blender 回读数据，详见 [验收说明](review/验收说明.md)。浏览器验证使用软件渲染时只证明功能正确，不代表实体显卡或手机上的帧率。

## 许可证

- 代码（`src/`、`scripts/` 及配置文件）：[MIT](LICENSE)
- 美术资源（`art/`、`reference/`、`review/` 及内嵌这些资源的构建产物）：[CC BY-NC 4.0](LICENSE-ASSETS.md)

---

## English

**Frostscale Keep** is a medieval castle whose architecture borrows the language of a silver dragon — wing-shaped gatehouse towers, overlapping silver scale roofs, a dragon-head relief above the gate and wing-rib paving in the courtyard. There is no standalone dragon creature in the scene.

The scene is modeled procedurally in **Blender** (Python scripts), rendered with **three.js**, and bundled by **esbuild** into a single self-contained `index.html` that runs offline in any WebGL 2 browser.

- **Play online**: [GitHub Pages](https://moonlight-wanderer-0406.github.io/frostscale-keep/)
- **Offline**: download `index.html` from [Releases](https://github.com/moonlight-wanderer-0406/frostscale-keep/releases)
- **Build**: install Git LFS, then `npm ci && npm run build`
- **Controls**: `1–5` cameras, `T` guided tour, `X` orbit / free-fly, `WASD` + `Q/E` to fly, `Space` pause, `H` hide UI, `R` reset

Code is MIT-licensed; art assets are CC BY-NC 4.0.
