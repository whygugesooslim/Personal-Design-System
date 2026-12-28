# 个人前端审美基准库 · 2.1.0

<!-- pds:source -->
**[在线预览 ↗](https://whygugesooslim.github.io/Personal-Design-System/)** · **[下载跨平台工具包 2.1.0（解压即用）](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v2.1.0/Personal-Design-System-2.1.0.zip)** · [快速开始](#快速开始) · [源码 ZIP（main，需构建）](https://github.com/whygugesooslim/Personal-Design-System/archive/refs/heads/main.zip)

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
      <sub><strong>工务 · 高密度工作台</strong> — 三栏协同、自适应表格列、批量分派与导出</sub>
    </td>
  </tr>
</table>
<!-- /pds:source -->

---

## 为什么建立这个基准库

把反复确认的设计决定做成可检索的材料，把实际出过的错做成带编号的检查。页面结构由任务决定。阅读页控制行长，工单页对齐字段，动效库按剩余宽度排列卡片。

```mermaid
flowchart LR
  A["选定材料"] --> B["pds.py init"]
  C["按需查询 · pds.py brief"] -.-> A
  B --> D["用项目内的文件搭建页面"]
  D --> E["pds.py check + 浏览器实测"]
```

<!-- pds:source -->
---

## 整页样板与交互实录

六套样板共用控件和排版规则。除动效库由本机预览打开，其余五套都能单独复制 HTML，双击离线使用。

### 01 · 间页 — 中文阅读与整理

左侧目录默认占 `20vw`，可拖边调宽。专注模式将目录收入抽屉，正文随可用宽度重排。切换主题时，照片保留原色。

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

园区值班人员可以在同一屏查看队列、比较工单、定位设备。宽屏下自动展开位置、专业、更新时间等列。全页采用 **18 项动效**，悬停、当前行与批量勾选各有标识。按优先级或截止时间排序后，可导出当前结果或仅导出勾选的工单。

![工务桌面工作台](整页样板/02_维修工单/桌面.jpg)

#### 按状态筛选与即时计数

切换队列时，标签指示条平移，列表与计数同帧更新。

![切换工单状态演示](整页样板/展示/orders.gif)

查看 [宽屏效果](整页样板/02_维修工单/宽屏.jpg) · [设计记录](整页样板/02_维修工单/DESIGN.md) · [下载操作录屏（WebM）](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v0.15.0/work-orders.webm)

### 03 · 动效库 — 按操作检索与并排比较

按“下一篇”或“切换工单状态”等操作检索 **73 项动效与交互素材**，并排试用，查看整页样板中的用法，复制所需结构。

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

18 号标签页切换同层内容，41 号数字滚动专用于汇总统计，62 号分段控件的底板轻微回弹。

![标签页、数字滚动与分段控件演示](整页样板/展示/motion.gif)

查看 [宽屏效果](整页样板/03_动效素材库/宽屏.jpg) · [设计记录](整页样板/03_动效素材库/DESIGN.md) · [下载操作录屏（WebM）](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v0.15.0/motion-library.webm)

### 04 · 光册 · 摄影作品与图像浏览

单张保留完整构图，网格按原片比例排列。可导入本机照片，在灯箱里放大、平移和逐张查看。

![光册 · 摄影作品与图像浏览](整页样板/04_摄影作品与图像浏览/桌面.jpg)

[单页源码](整页样板/04_摄影作品与图像浏览/index.html) · [宽屏网格](整页样板/04_摄影作品与图像浏览/宽屏.jpg) · [设计记录](整页样板/04_摄影作品与图像浏览/DESIGN.md)

### 05 · 刻度 · 数据分析与可视化

从书店的月度指标追到单店单日。切换日周趋势，对照销售构成，导出 CSV 核对同一份演示账目。

![刻度 · 数据分析与可视化](整页样板/05_数据分析与可视化/桌面.jpg)

[单页源码](整页样板/05_数据分析与可视化/index.html) · [宽屏效果](整页样板/05_数据分析与可视化/宽屏.jpg) · [设计记录](整页样板/05_数据分析与可视化/DESIGN.md)

### 06 · 叠印 · 编辑器与创作工具

用葛饰北斋的版画排一张展览海报。移动文字、调整图层顺序、替换图片，预览后导出 PNG。

![叠印 · 编辑器与创作工具](整页样板/06_编辑器与创作工具/桌面.jpg)

[单页源码](整页样板/06_编辑器与创作工具/index.html) · [宽屏效果](整页样板/06_编辑器与创作工具/宽屏.jpg) · [设计记录](整页样板/06_编辑器与创作工具/DESIGN.md)
<!-- /pds:source -->

---

## 核心审美与设计秩序

### 陶土与中性灰

默认用**陶土**，可通过 `--theme neutral` 或页头切换至**中性灰**。两套主题都以相近的浅底分区，深色突出文字和局部操作，保持排版与按压光影。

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

照片保留原色，状态、地图和专题动效可独立用色。警示色只用于风险确认、危险操作和错误。除非明确要求，界面避免绿色和偏绿灰，包括成功、选中和焦点状态。

### 统一几何、连续圆角与清晰分层

- 常规界面用 `14px` 字号，阅读正文单独排版。按钮、搜索、单行输入、下拉、标签和分段控件外高默认 `42px`，在同一项目中随 `button-height` 统一缩放。
- 矩形用连续圆角，基准半径为外高的 `14 / 48.5`。内层半径扣除实际内缩，分段控件在标准高度时内缩 `3.5px`。圆钮配胶囊轨道，两端同心。
- 白底搜索框支持图标、清空按钮和 Esc。列表用 `hover`、`soft`、`checked` 区分悬停、当前项和批量勾选，当前底色清楚时去掉侧标。
- 按钮以轻投影表现层次，按住时明暗反转，图文下沉 `1px`。标签共用平移线，分段底板轻弹，下拉箭头原位转向。独立链接可扫线，密集列表已有悬停底色时不加下划线。保留键盘操作与减少动效选项。
- **优先保证日常桌面的审美和体验。** 用真实内容推敲构图、留白和信息密度，实际完成任务。分屏允许滚动，检查操作、返回和焦点。宽屏复查正文行长和面板比例。
- 侧栏和抽屉可拖边调宽，边界不加手柄。左栏默认 `20vw`，上限 `320px`。宽屏余量留给内容，长标题单行省略，悬停或聚焦滚动。

---

## 基准库包含什么

| 模块 | 规模 | 说明 |
| --- | --- | --- |
| **基础材料（Foundations）** | **14 项** | 语义参数与双主题、页面排版与可调侧栏、按钮、输入与白底搜索框、标签与分段、复选框、开关、数据表格、行内展开、功能浮层、情境动作、提示面板、预览版式、线性图标 |
| **动效与交互（Motion）** | **73 项** | 全部提供同源结构工厂与独立运行脚本，分为 **32 项通用**、**19 项按需**、**22 项专题** |
| **复查与纠错** | 按任务定位 | `brief "工单列表"` 查任务重点和布局参考，`brief U33` 查看开关尺寸案例 |
| **整页样板（Archetypes）** | **源码库 6 套** | 阅读、工单、动效、摄影、数据分析和海报编辑 |

<details>
<summary>展开查看 73 项动效素材的 7 大分类</summary>

| 分类 | 数量 | 覆盖场景举例 |
| --- | --- | --- |
| 浮层与收纳 | 11 | 抽屉（01）、模态框（02）、下拉菜单（08）、灯箱（10） |
| 布局与排列 | 10 | 瀑布流（15）、吸附轮播（17）、标签页（18）、吸顶收缩（19） |
| 材质与光影 | 14 | 多级阴影（24）、毛玻璃（25）、噪点肌理（26）、光泽扫过（33） |
| 动效与物理 | 16 | 交错入场（38）、数字滚动（41）、滚动进度（45）、下划线扫过（47） |
| 状态与反馈 | 10 | 开关（52）、勾选描边（53）、环形进度（54）、复制反馈（60） |
| 控件与输入 | 6 | 分段控件（62）、步骤条（63）、自动补全（64）、浮动标签（65） |
| 界面细节 | 6 | 图片悬停放大（68）、前后对比（69）、下拉刷新（70）、吸底操作条（72） |

</details>

---

## 快速开始

准备 Python 3.10 或更高版本，使用已构建的本地库或跨平台工具包 `Personal-Design-System-2.1.0.zip`。解压时保留 `.agents` 和 `.workbuddy`，进入 `Personal-Design-System/`。以下命令都在库根目录运行，Windows 将 `python3` 换成 `py -3`。

<!-- pds:source -->
如果使用 GitHub 仓库或源码 ZIP，请先[从源码构建](#从源码构建)。
<!-- /pds:source -->

运行一次 `init`，把页面布局和按钮所需的文件生成到 `../my-project/design/`。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project --id my-project --materials page-layouts,button
```

把下面的页面保存为 `../my-project/index.html`。`data-pds-project` 的值与 `--id` 一致。

```html
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>设备点检</title>
  <link rel="stylesheet" href="./design/index.css">
</head>
<body class="pds pds-page-root" data-pds-project="my-project">
  <main class="pds-page">
    <h1>设备点检</h1>
    <p>已点检台数 <output id="count">0</output></p>
    <button type="button" class="pds-button" id="record">记录一台</button>
  </main>
  <script type="module">
    import { mount } from "./design/index.js";
    mount(document);
    const count = document.querySelector("#count");
    document.querySelector("#record").addEventListener("click", () => {
      count.value = Number(count.value) + 1;
    });
  </script>
</body>
</html>
```

运行下面的命令，打开 `127.0.0.1:8000`。每点一次“记录一台”，已点检台数就增加一。回到终端按 Ctrl+C 停止服务。

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory ../my-project
```

### 已有项目

要增加单选下拉框，在[版本和业务实现指纹匹配的库](个人设计系统/材料采用.md#来源与文件核对)运行以下命令。工具会合并选材、去重并重建项目文件。随后用 `render` 生成控件代码并放进业务页面。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py build --project ../my-project --add select
```

旧工具没有 `--add` 时，见[继续开发](个人设计系统/材料采用.md#继续开发)。缺少原库时，见[找回原构建](个人设计系统/材料采用.md#找回原构建)。

采用 2.0 格式的项目可跨版本查询和检查，无需升级。确需换版时，在目标库运行以下命令预演。核对差异、保留本地修改后，再加 `--apply` 执行。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py upgrade --project ../my-project
```

### 离线单页与检查

日常修改业务源码。需要双击打开的单文件时，用 `inline` 输出 HTML 骨架，命令不会回写文件。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py inline --project ../my-project --entry offline.html
```

把页面内容和事件处理代码放在[生成标记区](个人设计系统/材料采用.md#项目与布局)外，保存为 `../my-project/offline.html`。更新时只替换生成的 CSS 和 JS 区段。运行下面的检查后，双击打开文件实测。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py check --project ../my-project --profile offline --entry offline.html
```

检查上面的普通页面用 `python3 -B .agents/skills/personal-frontend/scripts/pds.py check --project ../my-project --entry index.html`。框架构建和浏览器实测见[复查](个人设计系统/材料采用.md#复查)。

### 按需查询与文档

需要选材建议时，可按任务查询，例如查工单列表。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表" --compact
```

- AI 入口可选 [AGENTS.md](AGENTS.md)、[Agent Skill](.agents/skills/personal-frontend/SKILL.md) 或 [WorkBuddy Skill](.workbuddy/skills/personal-frontend/SKILL.md)。
- [设计手册](个人设计系统/手册.md) · [材料采用](个人设计系统/材料采用.md) · [React 与 Vue 接入](个人设计系统/材料采用.md#挂载与退出) · [经验与纠错](个人设计系统/经验与纠错.md)

<!-- pds:source -->
### 从源码构建

首次在仓库根目录安装开发依赖，生成库文件和预览页。构建过期时再运行第二条命令。

```sh
python3 -m pip install -r 工具/requirements-dev.txt
python3 -B 工具/check_docs.py --rebuild
```

[返回快速开始](#快速开始) · [维护指南](工具/维护.md)

本机预览可用 [Mac 启动脚本](打开动效预览.command) 或 [Windows 启动脚本](打开动效预览.cmd)。结束时运行 [Mac 关闭脚本](关闭设计服务.command) 或 [Windows 关闭脚本](关闭设计服务.cmd)。
<!-- /pds:source -->
