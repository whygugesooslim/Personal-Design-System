# 个人前端审美基准库 · 0.15.0

<!-- pds:source -->
**[在线预览 ↗](https://whygugesooslim.github.io/Personal-Design-System/)** · [正式版 0.15.0](https://github.com/whygugesooslim/Personal-Design-System/releases/tag/v0.15.0) · [Mac 迁移包](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v0.15.0/pds-0.15.0-mac.zip) · [Windows 迁移包](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v0.15.0/pds-0.15.0-windows.zip)

<!-- /pds:source -->
**简体中文** · [English](README.en.md) · [MIT 许可](LICENSE)

让不同的 AI Agent 在新项目里沿用同一套中文排版、控件比例和交互反馈。可只参考设计，也可按需复制组件，移走原库后仍能独立运行。

<!-- pds:source -->
<table>
  <tr>
    <td width="50%">
      <img src="整页样板/01_阅读与整理/查阅.jpg" alt="间页 — 中文阅读与整理样板" />
      <br />
      <sub><strong>间页 · 阅读与整理</strong> — 可调宽目录、受控正文行长、自然原色摄影</sub>
    </td>
    <td width="50%">
      <img src="整页样板/02_维修工单/桌面.jpg" alt="工务 — 维修工单工作台样板" />
      <br />
      <sub><strong>工务 · 高密度工作台</strong> — 三栏协同、自适应表格列、17 项交互动效</sub>
    </td>
  </tr>
</table>
<!-- /pds:source -->

---

## 为什么建立这个基准库

换一次模型，没必要再解释一遍按钮的阴影、搜索框的边界和侧栏的比例。这里把作者反复确认的决定做成可检索的材料，把实际出过的错做成带编号的检查。阅读页优先控制行长，工单页对齐字段，动效库按剩余宽度排列卡片。页面结构由任务决定。

```mermaid
flowchart LR
  A["自然语言任务"] --> B["pds.py brief<br/>匹配规则 · 推荐材料 · 复查重点"]
  B --> C["pds.py init<br/>按需复制到独立项目"]
  C --> D["pds.py render / build<br/>同源组件与主题编译"]
  D --> E["pds.py check + checkGeometry()<br/>静态入口与浏览器几何自检"]
  E --> F["脱离原库独立运行的前端"]
```

<!-- pds:source -->
---

## 整页样板与交互实录

三套结构截然不同的真实样板，验证同一套个人审美如何在不同密度的桌面与宽屏产品中自然落地。

### 01 · 间页 — 中文阅读与整理

面向连续阅读与随笔整理的静谧界面。左侧目录默认占视口 `20vw`、可直接拖边调宽；正文随余量自动排布，同时支持切换到专注模式将目录收入抽屉，照片在陶土与中性灰主题切换时始终保留自然原色。

<table>
  <tr>
    <td width="50%">
      <img src="整页样板/01_阅读与整理/查阅.jpg" alt="间页查阅模式" />
      <br />
      <sub><strong>查阅模式</strong> — 常驻可调宽左栏、白底搜索框、长标题悬停滚动</sub>
    </td>
    <td width="50%">
      <img src="整页样板/01_阅读与整理/专注.jpg" alt="间页专注模式" />
      <br />
      <sub><strong>专注模式</strong> — 目录收入抽屉，标题与正文并排展开</sub>
    </td>
  </tr>
</table>

查看 [宽屏效果](整页样板/01_阅读与整理/宽屏.jpg) · [设计记录](整页样板/01_阅读与整理/DESIGN.md)

### 02 · 工务 — 高密度维修工单工作台

面向园区值班的高信息密度工作台。左栏常用视图、中间可勾选表格、右侧工单详情与园区定位并排协作；随着视口从笔记本内屏扩展到宽屏，位置、专业、更新时间等列自动展开。全页共落地 **17 项动效**，清晰区分悬停、当前行与批量勾选状态。

![工务桌面工作台](整页样板/02_维修工单/桌面.jpg)

#### 按状态筛选与即时计数

切换队列时，标签指示条平滑滑动，列表与计数同帧更新，避免高频筛选时短暂闪现错误数字：

![切换工单状态演示](整页样板/展示/orders.gif)

查看 [宽屏效果](整页样板/02_维修工单/宽屏.jpg) · [设计记录](整页样板/02_维修工单/DESIGN.md) · [下载操作录屏（WebM）](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v0.15.0/work-orders.webm)

### 03 · 动效库 — 按操作检索与并排比较

收录全部 **73 项动效与交互素材**的交互式演示台。支持按实际业务操作检索（例如搜索“下一篇”或“切换工单状态”），并排试用多个候选动效，直接对照整页样板中的真实落点，并一键复制取用结构。

<table>
  <tr>
    <td width="50%">
      <img src="整页样板/03_动效素材库/桌面.jpg" alt="动效库全部目录" />
      <br />
      <sub><strong>交互目录</strong> — 按分类与使用场景筛选，在舞台上直接操作</sub>
    </td>
    <td width="50%">
      <img src="整页样板/03_动效素材库/场景检索.jpg" alt="按场景检索动效并查看整页实例" />
      <br />
      <sub><strong>按操作检索</strong> — 搜“下一篇”直达 47 号下划线扫过并联动整页实例</sub>
    </td>
  </tr>
</table>

#### 陶土主题下的核心控件动效

18 号标签页切换同层内容，41 号数字滚动专用于汇总统计，62 号分段控件底板平滑越过目标少许后轻微回弹落稳：

![标签页、数字滚动与分段控件演示](整页样板/展示/motion.gif)

查看 [宽屏效果](整页样板/03_动效素材库/宽屏.jpg) · [设计记录](整页样板/03_动效素材库/DESIGN.md) · [下载操作录屏（WebM）](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v0.15.0/motion-library.webm)
<!-- /pds:source -->

---

## 核心审美与设计秩序

这套基准库不是松散的灵感拼贴，而是明确写入规则与源码的视觉工程约定：

### 双套克制主题：陶土（默认）与中性灰

新项目默认启用温润的**陶土**主题，也可通过 `--theme neutral` 或页头开关随时切换为冷静的**中性灰**。两套主题共享同一套明暗层次、排版节奏与按压光影：

| 语义角色 | 陶土 `clay`（默认） | 中性灰 `neutral` | 用途说明 |
| --- | --- | --- | --- |
| 侧栏底色 `canvas` | `#f8f4ef` | `#f7f7f7` | 常驻左栏与次级承载区域 |
| 内容纸面 `paper` | `#fffdf9` | `#fefefe` | 主阅读面与工作内容表面 |
| 正文墨色 `ink` | `#362a25` | `#292929` | 标题、正文与核心信息 |
| 辅助文字 `muted` | `#735f55` | `#636363` | 注释、时间与次级元数据 |
| 强调与焦点 `accent` | `#94492e` | `#484848` | 链接、选中线与键盘焦点 |
| 当前项底色 `soft` | `#f1dfd3` | `#ececec` | 列表当前项与选中高亮 |
| 关闭轨道 `switch-off` | `#cabdb3` | `#c2c2c2` | 沿用主题底色，36×20px 胶囊配圆钮 |
| 搜索边线 `search-line` | `#9d887a` | `#8d8d8d` | 白底，静息边线 1px |
| 分段轨道 `control-track` | `#eadfd7` | `#e2e2e2` | 白底板无描边，系统强制配色时用下划线标明选中项 |

- **色彩克制原则**：照片保留自然光线与原色；业务状态、园区定位与专题动效可独立用色；风险确认、显露的危险动作与实际错误才用警示色；**未经明确要求，不默认使用绿色或偏绿灰**（包括成功、选中与焦点状态）。

### 统一几何、连续圆角与清晰分层

- **42px 统一控件外高**：按钮、搜索框、单行输入、下拉框、标签与分段控件统一按 `42px` 外高对齐（含边框与内边距）；紧凑密度下只需调整 `button-height`（如 `36px`）即可成比例整体缩放。
- **内外同心的连续圆角**：矩形控件采用连续圆角，基准半径约为外高的 `28.9%`（`H × 14 / 48.5`），内部底板严格扣除等距内缩（`3.5px`），保证拐角与直边留白均匀。正圆滑块配胶囊轨道，端部圆心对齐。
- **永远清晰的状态边界**：搜索框在两套主题与聚焦态下始终保持纯白底，内置图标、清空按钮与 `Esc` 快捷清空；列表严格区分 `hover`（悬停薄层）、`soft`（当前项加侧标）与 `checked`（批选底色与复选框）。
- **克制的按压与交互物理**：主次按钮无多余描边，静止带轻接触投影，按住时反转明暗并让图文下沉 `1px`，松开或移出即刻复原；`18` 号切内容、`62` 号分段微回弹、`47` 号链接扫线、`53` 号路径画勾，全部兼顾键盘操作与减少动效偏好。
- **中文优先的桌面与宽屏排版**：默认面向桌面与宽屏优化。常驻左栏占视口 `20vw`、无多余拖拽手柄即可拖边调宽；正文自然换行，目录与详情长标题单行省略，悬停或键盘聚焦时平滑滚动并自动复位。

---

## 基准库包含什么

| 模块 | 规模 | 说明 |
| --- | --- | --- |
| **基础材料（Foundations）** | **14 项** | 语义参数与双主题、页面排版与可调侧栏、按钮、输入与白底搜索框、标签与分段、复选框、开关、数据表格、行内展开、功能浮层、情境动作、提示面板、预览版式、线性图标 |
| **动效与交互（Motion）** | **73 项** | 全部提供同源结构工厂与独立运行脚本，分为 **32 项通用**、**19 项按需**、**22 项专题** |
| **复查与纠错** | 按任务定位 | `brief` 匹配规则与材料，`brief U33` 查看开关案例及复测方法 |
| **整页样板（Archetypes）** | **3 套完整单页** | 间页（阅读整理）、工务（维修工单）、动效库（交互目录），均可对照实操 |

<details>
<summary>展开查看 73 项动效素材的 7 大分类</summary>

| 分类 | 数量 | 覆盖场景举例 |
| --- | --- | --- |
| 浮层与收纳 | 11 | 抽屉（01）、模态框（02）、底部浮层（03）、手风琴（04）、气泡卡片（05）、命令面板（07）、下拉菜单（08）、轻提示（09） |
| 布局与排列 | 10 | 卡片网格、共享元素过渡、动态重排、黏性布局与阅读结构 |
| 材质与光影 | 14 | 接触阴影、表面层次、玻璃材质、光效与专题质感 |
| 动效与物理 | 16 | 交错入场（38）、数字滚动（41）、滚动进度（45）、下划线扫过（47）与物理缓动 |
| 状态与反馈 | 10 | 勾选描边（53）、环形进度（54）、复制反馈（60）、步骤条（63）与结果反馈 |
| 控件与输入 | 6 | 标签页（18）、开关（52）、分段控件（62）与输入交互 |
| 界面细节 | 6 | 灯箱（10）、静默滚动条、图片查看与微交互细节 |

</details>

---

## 快速开始

使用本库需要 Python 3.10+（仅用于检索、初始化、编译和检查；**生成后的项目前端运行无需 Python 或原库**）。克隆或解压时请保留隐藏目录 `.agents` 与 `.workbuddy`。

### 方式一：直接交给 AI Agent（推荐）

在 Claude Code、Cursor 或其他工具中，让 Agent 先读 [AGENTS.md](AGENTS.md)，从库根运行下方命令。支持技能的工具也可用 [Agent Skill](.agents/skills/personal-frontend/SKILL.md) 或 [WorkBuddy Skill](.workbuddy/skills/personal-frontend/SKILL.md)。

**新建项目（迁移基准并开始开发）**

> 请把 `Personal-Design-System` 仓库克隆到本地（保留 `.agents` 等隐藏目录），先阅读其中的 [AGENTS.md](AGENTS.md)。然后按我的项目需求运行 `pds.py brief` 匹配规则与材料，再用 `pds.py init` 把所需实现迁移复制到新项目目录 `<目标目录>`，确保移走原基准库后新项目仍可独立运行。之后基于这套本地副本完成界面开发，并在交付前用 `pds.py check` 与 `PersonalDesign.checkGeometry()` 自检。
>
> 我的项目需求：`<在这里填写你的页面或产品需求，例如：一个桌面端工作台，支持左侧可调宽导航、搜索筛选与批量处理>`

**已有项目（引入审美规范或按需合入组件）**

> 请把 `Personal-Design-System` 仓库克隆到本地并阅读 [AGENTS.md](AGENTS.md)。针对我当前项目，先运行 `pds.py brief` 提取排版、配色、42px 控件几何与交互规则；如需直接复用组件实现，先用 `pds.py init` 在临时空目录生成副本、核对同名文件后再合入本项目，最后按基准规则重构并自检页面。

### 方式二：命令行取用与项目接入

在库根目录用 `brief` 查材料、`init` 复制。进入项目后用本地脚本。支持中英文检索，如 `brief "tabs and drawer" --compact`。已读本版规则时可加 `--known-rules <rulesId>`，规则变化会自动重发。`describe` 的取用资料在顶层 `portable`。错误以 JSON 写入标准错误，执行失败返回 1，参数错误返回 2。

<!-- pds:Mac -->
#### Mac 终端

```sh
# 1. 在基准库根目录：按任务查规则与材料
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "搜索和批量选择"
python3 -B .agents/skills/personal-frontend/scripts/pds.py describe field --example

# 2. 复制所需材料到全新的独立项目（默认陶土主题；加 --theme neutral 切换中性灰）
python3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project \
  --id my-project \
  --materials page-layouts,button,field,table,effect-53 \
  --purpose "批量整理资料"

# 3. 进入新项目后：生成白底搜索框、编译样式、生成参考页并执行静态自检
python3 -B .agents/skills/personal-frontend/scripts/pds.py render field --props '{}'
python3 -B .agents/skills/personal-frontend/scripts/pds.py build
python3 -B .agents/skills/personal-frontend/scripts/pds.py preview
python3 -B .agents/skills/personal-frontend/scripts/pds.py check
```
<!-- /pds:Mac -->

<!-- pds:Windows -->
#### Windows PowerShell

```powershell
# 1. 在基准库根目录：按任务查规则与材料
py -3 -B .agents/skills/personal-frontend/scripts/pds.py brief "搜索和批量选择"
py -3 -B .agents/skills/personal-frontend/scripts/pds.py describe field --example

# 2. 复制所需材料到全新的独立项目（默认陶土主题；加 --theme neutral 切换中性灰）
py -3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project `
  --id my-project `
  --materials page-layouts,button,field,table,effect-53 `
  --purpose "批量整理资料"

# 3. 进入新项目后：生成白底搜索框、编译样式、生成参考页并执行静态自检
py -3 -B .agents/skills/personal-frontend/scripts/pds.py render field --props '{}'
py -3 -B .agents/skills/personal-frontend/scripts/pds.py build
py -3 -B .agents/skills/personal-frontend/scripts/pds.py preview
py -3 -B .agents/skills/personal-frontend/scripts/pds.py check
```
<!-- /pds:Windows -->

- **主题与密度**：默认陶土主题（`clay`），加 `--theme neutral` 改用中性灰；需要高密度工作台时加 `--density compact`（统一外高缩至 `36px`）。
- **接入已有工程**：建议先在空目录用 `init` 生成，核对同名文件后再合入现有代码库。
- **纯审美借鉴**：如果项目使用 React / Vue 等自有技术栈，也可以只运行 `brief` 参考审美规则与参数，无需强制使用内置 HTML/JS。

### 最小页面接入示例

将以下示例放入新项目根目录并替换 `data-pds-project` 为你的项目 ID，通过任意本地 HTTP 服务打开即可运行；动态视图卸载前记得调用 `destroy(root)`：

```html
<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<link rel="stylesheet" href="./design/index.css">
<title>项目资料</title>
<body class="pds" data-pds-project="my-project">
  <div data-pds-theme-picker></div>
  <main class="pds-page"><h1>项目资料</h1></main>
  <script type="module">
    import { mount } from "./design/index.js";
    mount(document);
  </script>
</body>
</html>
```

<!-- pds:source -->
### 本地打开交互式预览台

在源仓库根目录双击启动脚本，可离线浏览**设计手册、动效库、项目基准和整页样板**。动效库支持并排比较，样板可切换桌面和宽屏并直接操作。

- Mac：运行 [打开动效预览.command](打开动效预览.command)（结束预览请运行 [关闭设计服务.command](关闭设计服务.command)）
- Windows：运行 [打开动效预览.cmd](打开动效预览.cmd)（结束预览请运行 [关闭设计服务.cmd](关闭设计服务.cmd)）
<!-- /pds:source -->

---

## 质量守门与自检机制

首次生成后运行 `pds.py check`，检查当前项目全部适用案例。之后只复测改动关联项，无变化时保留未解决的警告。只有影响范围无法判断时才用 `check --full`。

默认核对本地资源、引用与作用域，允许业务导航和 API。裸模块交给构建器，外部静态资源仍会报错。纯离线交付用 `check --profile offline`。框架项目先构建，再用 `check --profile host --entry dist/index.html --web-root dist`，多个入口可重复传 `--entry`。逐项确认 `deferred` 中的路由、依赖和运行时挂载。

1. 审美问题进入 `warnings`，给出编号、位置和修法，退出码保持成功。按 `manual` 实测必要的动作。
2. 首次在两套主题下运行 `PersonalDesign.checkGeometry()`。局部改动用本轮 `ran` 数组限定检查，例如 `PersonalDesign.checkGeometry(document, ["U33"])`。检查当前可见状态，待动效停稳后再核对 `pending`。
3. `pds.py preview` 生成项目自己的 `design/reference.html`。用真实页面复核相关项，不必逐页遍历。

---

## 文档导航

| 文档 | 用途 |
| --- | --- |
| [AGENTS.md](AGENTS.md) | AI Agent 每日必读总入口与跨任务硬规则 |
| [个人设计系统/手册.md](个人设计系统/手册.md) | 设计理念、布局取舍、配色逻辑与反例说明 |
| [个人设计系统/材料采用.md](个人设计系统/材料采用.md) | 14 项基础材料与 73 项动效的接入契约与状态说明 |
| [个人设计系统/经验与纠错.md](个人设计系统/经验与纠错.md) | 由规则生成的案例、检查入口与实测要点 |
| [LICENSE](LICENSE) | MIT 开源许可 |

<!-- pds:source -->
> 维护原库、修改共用源码或重新打包离线迁移包前，请阅读 [维护指南](工具/维护.md)。
<!-- /pds:source -->
