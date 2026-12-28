# 个人前端审美基准库 · 2.0.1

<!-- pds:source -->
**[在线预览 ↗](https://whygugesooslim.github.io/Personal-Design-System/)** · **[下载跨平台工具包 2.0.1（解压即用）](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v2.0.1/Personal-Design-System-2.0.1.zip)** · [快速开始](#快速开始) · [源码 ZIP（main，需构建）](https://github.com/whygugesooslim/Personal-Design-System/archive/refs/heads/main.zip)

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
  A["任务关键词或案例编号"] --> B["pds.py brief<br/>规则 · 推荐材料 · 复查重点"]
  B --> C["pds.py init<br/>显式选材，生成项目文件"]
  C --> D["pds.py render / build<br/>生成控件，应用项目配置"]
  D --> E["pds.py check + checkGeometry()<br/>静态检查与浏览器测量"]
  E --> F["脱离原库独立运行的前端"]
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

**采用 2.0 格式的项目可跨版本查询和检查，无需升级。** 用 `build`、`render --project` 或 `inline` 生成文件或代码前，请按[已有项目](#已有项目)中的说明核对来源。

**2.0.0 是破坏性改版。** 工具在设计库中运行，项目只保留所选材料的运行文件、配置、类型声明和许可。更早的项目可保持原状，按需逐个重新接入一次，保留设计决策和业务代码。旧库可从 GitHub 历史查找，不自动迁移。

### 准备设计库

请准备 Python 3.10 或更高版本。使用已构建的本地库或跨平台工具包 `Personal-Design-System-2.0.1.zip`，只需 Python 标准库。解压保留 `.agents` 和 `.workbuddy`，进入 `Personal-Design-System/`。工具包已含编译结果，不含源码构建工具。运行页面无需 Python。

<!-- pds:source -->
**使用 GitHub 源码时**，首次在仓库根目录安装开发依赖并生成库文件和预览页。建议使用独立 Python 环境。Windows 将 `python3` 换成 `py -3`。

```sh
python3 -m pip install -r 工具/requirements-dev.txt
python3 -B 工具/check_docs.py --rebuild
```

源码仓库不跟踪 `个人设计系统/dist/` 和两套库内生成预览。缺少构建或构建过期时按提示重新运行第二条命令。五套独立 HTML 样板可直接打开。
<!-- /pds:source -->

### 交给 AI Agent

指定 [AGENTS.md](AGENTS.md)、[Agent Skill](.agents/skills/personal-frontend/SKILL.md) 或 [WorkBuddy Skill](.workbuddy/skills/personal-frontend/SKILL.md) 为入口。WorkBuddy 委托 `.agents` 下的同一份 CLI。可以直接给出这样的任务。

> 设计一个维修工单列表，支持单选筛选和批量分派。先读项目的 DESIGN.md 和 design/project.json，用本地库查材料。按业务决定列和操作，实测筛选、提交及返回焦点。

### 新项目选材

在**设计库根目录**运行以下命令，示例业务目录为 `../my-project`。`brief` 按关键词或编号查材料，`init` 只采用 `--materials` 明列的材料及其依赖。`--purpose` 可省略。默认陶土主题，可用 `--theme neutral` 切换中性灰，用 `--density compact` 选择 36px 控件。

<!-- pds:Mac -->
#### macOS 与 Linux

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表" --compact
python3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project --id my-project --materials page-layouts,table,select,field,selection --purpose "筛选工单"
python3 -B .agents/skills/personal-frontend/scripts/pds.py inspect --project ../my-project
```
<!-- /pds:Mac -->

<!-- pds:Windows -->
#### Windows PowerShell

```powershell
py -3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表" --compact
py -3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project --id my-project --materials page-layouts,table,select,field,selection --purpose "筛选工单"
py -3 -B .agents/skills/personal-frontend/scripts/pds.py inspect --project ../my-project
```
<!-- /pds:Windows -->

`design/` 只有 `project.json`、`index.js`、`index.css`、`index.d.ts`、`icons.svg` 和 `LICENSE`。根目录缺少 `DESIGN.md` 才会创建。业务页面自行编写，工具、预览和源码构建留在库里。下文省略 Python 和 `pds.py` 路径。

### 已有项目

先读 `DESIGN.md` 和 `design/project.json`。`inspect`、`brief`、`search`、`describe` 和 `check` 支持跨版本只读操作。来源不同时会列出双方信息，建议来自当前库。`check` 按项目 `files` 中的散列核对磁盘文件，检查页面和引用。来源一致时还能发现配置改后未重建。

| 目的 | 库内命令 |
| --- | --- |
| 确认作用域和入口 | `inspect --project ../my-project` |
| 查开关尺寸案例、导出条件 | `brief U33 --project ../my-project`、`search "导出" --project ../my-project` |
| 对照单选与操作菜单，再查参数 | `describe select dropdown --summary --project ../my-project`、`describe select --example --project ../my-project` |
| 生成白底搜索框 | `render --project ../my-project search --props '{}'` |
| 改材料、主题、密度或参数 | 修改配置后，在原库运行 `build --project ../my-project` |
| 取双击页的内嵌入口 | `inline --project ../my-project --entry pages/index.html`，路径相对项目根 |

运行 `status --project ../my-project`。只有版本和指纹都相同，`sameSource` 才为 `true`。若版本相同、指纹不同，但当前库能按现有配置复现全部五个登记文件，`needsUpgrade` 为 `false`。此时可用 `render`、`inline`，`build` 仅可恢复缺失文件。无法复现时，不能据此断定已改配置的来源。

若要换版，先在目标库预演 `upgrade --project ../my-project`，核对差异、保留本地修改后再加 `--apply`。普通操作保留 `baseline`。已有内嵌页面若要采用更新，需重新生成内嵌内容并复查。

### 找回指定版本

原样复现或改配置重建时，先查本地库和缓存。缺少原构建时，用 GitHub CLI 下载已发布的工具包。将 `X.Y.Z` 换成 `baseline.version`，在项目根逐条执行，使用空目录，失败即停。Windows 用 `py -3` 代替 `python3`。

```sh
gh release download vX.Y.Z --repo whygugesooslim/Personal-Design-System --pattern Personal-Design-System-X.Y.Z.zip --dir ../pds-X.Y.Z
python3 -m zipfile -e ../pds-X.Y.Z/Personal-Design-System-X.Y.Z.zip ../pds-X.Y.Z
python3 -B ../pds-X.Y.Z/Personal-Design-System/.agents/skills/personal-frontend/scripts/pds.py status --project .
```

仅有对应标签时，从项目根取回源码到新目录，按其 README 构建。

```sh
gh repo clone whygugesooslim/Personal-Design-System ../pds-src-X.Y.Z -- --branch vX.Y.Z --depth 1
git -C ../pds-src-X.Y.Z checkout --detach refs/tags/vX.Y.Z
```

<!-- pds:source -->
本版从原项目根执行以下命令，`my-project` 换成原目录名。

```sh
cd ../pds-src-X.Y.Z
python3 -m pip install -r 工具/requirements-dev.txt
python3 -B 工具/check_docs.py --rebuild
python3 -B .agents/skills/personal-frontend/scripts/pds.py status --project ../my-project
```
<!-- /pds:source -->

核对库内 `个人设计系统/dist/release.json` 与项目 `baseline` 的 `version` 和 `revision`。两项都相同才是原构建。找不到时不以 `main` 或 `latest` 替代。项目可离线运行，不自动换版。

### 最小页面接入示例

把以下内容保存为 `../my-project/index.html`，`data-pds-project` 与项目 ID 一致。在库根运行 `python3 -m http.server 8000 --bind 127.0.0.1 --directory ../my-project`，打开 `127.0.0.1:8000`。动态视图插入后调用 `mount(view)`，移除前调用 `destroy(view)`。

```html
<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<link rel="stylesheet" href="./design/index.css">
<title>维修工单</title>
<body class="pds" data-pds-project="my-project">
  <div data-pds-theme-picker></div>
  <main class="pds-page"><h1>维修工单</h1></main>
  <script type="module">
    import { mount } from "./design/index.js";
    mount(document);
  </script>
</body>
</html>
```

`design/index.d.ts` 随模块提供类型声明。[React 与 Vue 接入](个人设计系统/材料采用.md#挂载与退出)说明如何挂载和销毁控件。用 `example` 查看组合范例，`example reorder ../radio` 可生成独立的播出单。

<!-- pds:source -->
### 本地打开交互式预览台

完成源码重建后，双击仓库根目录的启动脚本，离线浏览**设计手册、动效库、项目基准和整页样板**。动效库可并排比较。整页样板默认采用 Mac 内屏实测的网页内容区，可切换分屏和外接屏预览。

- Mac：运行 [打开动效预览.command](打开动效预览.command)（结束预览请运行 [关闭设计服务.command](关闭设计服务.command)）
- Windows：运行 [打开动效预览.cmd](打开动效预览.cmd)（结束预览请运行 [关闭设计服务.cmd](关闭设计服务.cmd)）
<!-- /pds:source -->

---

## 交付前自检

在库根目录选择与交付内容相符的检查，`--entry` 相对项目根，可重复指定。

- 普通页面用 `check --project ../my-project --entry index.html` 核对本地引用和作用域。
- 框架构建后用 `check --project ../my-project --profile host --entry dist/index.html --web-root dist`。对照 `staticCoverage` 和 `deferred` 在浏览器中核实动态路由、样式与挂载。
- 纯离线成品用 `check --project ../delivery --profile offline --entry index.html`。无项目配置也可只读检查指定页面和本地依赖。逐页双击实测。

`ran` 仅列本轮静态检查，`warnings` 中的案例只作提醒。首次在两套主题下[安装开发检查器](个人设计系统/材料采用.md#复查)，待布局停稳后调用 `PersonalDesign.checkGeometry()`。后续按 `remaining` 复测受影响的状态，补测 `manual` 中尚未验证的操作。例如复制失败后重试，核对剪贴板和反馈。生产页面独立运行。

---

## 文档导航

| 文档 | 用途 |
| --- | --- |
| [AGENTS.md](AGENTS.md) | AI Agent 每日必读总入口与跨任务硬规则 |
| [个人设计系统/手册.md](个人设计系统/手册.md) | 设计理念、布局取舍、配色逻辑与反例说明 |
| [个人设计系统/材料采用.md](个人设计系统/材料采用.md) | 公共接入协议，单项契约用 `describe ID` 查看 |
| [个人设计系统/经验与纠错.md](个人设计系统/经验与纠错.md) | 由规则生成的案例、检查入口与实测要点 |
| [LICENSE](LICENSE) | MIT 开源许可 |

<!-- pds:source -->
> 维护原库请看 [维护指南](工具/维护.md)。
<!-- /pds:source -->
