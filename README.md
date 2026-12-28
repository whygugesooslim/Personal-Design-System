# 个人前端审美基准库 · 1.1.0

<!-- pds:source -->
**[在线预览 ↗](https://whygugesooslim.github.io/Personal-Design-System/)** · [快速开始](#快速开始) · [下载源码 ZIP（main）](https://github.com/whygugesooslim/Personal-Design-System/archive/refs/heads/main.zip)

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

六套样板共用控件和排版规则。除动效库由本机预览打开，其余五套都能单独复制 HTML，双击离线使用。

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

园区值班人员可以在同一屏查看队列、比较工单、定位设备。宽屏下自动展开位置、专业、更新时间等列。全页采用 **18 项动效**，悬停、当前行与批量勾选各有标识。按优先级或截止时间排序后，可导出当前结果或仅导出勾选的工单。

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

- **色彩克制原则**：照片保留自然光线与原色；业务状态、园区定位与专题动效可独立用色；风险确认、显露的危险动作与实际错误才用警示色；**未经明确要求，不默认使用绿色或偏绿灰**（包括成功、选中与焦点状态）。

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
| **复查与纠错** | 按任务定位 | `brief "工单系统"` 用 `workflows` 提示任务重点，`pages` 提供布局参考。具体构图自定。`brief U33` 查看开关案例 |
| **整页样板（Archetypes）** | **源码库 6 套** | 阅读、工单、动效、摄影、数据分析和海报编辑 |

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

<!-- pds:source -->
解压源码 ZIP 或克隆仓库后，在含 `AGENTS.md` 的根目录打开终端。组件已编译。自行重建时，Mac 运行 `python3 -B 个人设计系统/build.py`，Windows 运行 `py -3 -B 个人设计系统/build.py`。
<!-- /pds:source -->

解压时保留隐藏目录 `.agents` 和 `.workbuddy`。搭建只用 Python 3.10 及以上版本的标准库。生成后的页面运行时无需 Python 和原库。

### 交给 AI Agent

在 Claude Code、Cursor 等工具中指定 [AGENTS.md](AGENTS.md) 为入口。支持技能的工具也可用 [Agent Skill](.agents/skills/personal-frontend/SKILL.md) 或 [WorkBuddy Skill](.workbuddy/skills/personal-frontend/SKILL.md)。

> 先读 AGENTS.md，运行 `pds.py brief "任务"`。新项目采用实现时先用 `init`，已有副本用 `inspect` 查入口。在项目内用 `check` 和 `PersonalDesign.checkGeometry()` 自检，确认能脱离原库运行。
>
> 只参考设计的普通离线页，直接在库中用 `check --project ../成品 --profile offline --entry index.html` 只读检查实际交付目录。入口相对该目录，可重复传 `--entry`。

### 在终端搭建

从库根目录执行对应平台的命令。`init` 会在库目录旁新建 `my-project`。如目录已存在，请把命令中的两处 `../my-project` 换成相同的新路径。后续命令会切换到项目内，生成参考页并检查本地文件。

<!-- pds:Mac -->
#### Mac 终端

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "侧栏、搜索和批量选择" --compact
python3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project \
  --id my-project --purpose "批量整理资料" \
  --materials page-layouts,button,field,table,effect-53 &&
cd ../my-project &&
python3 -B .agents/skills/personal-frontend/scripts/pds.py preview &&
python3 -B .agents/skills/personal-frontend/scripts/pds.py check
```

查看参考页时，在新项目里运行 `python3 -m http.server 8000 --bind 127.0.0.1`，浏览器打开 `localhost:8000/design/reference.html`。按 Ctrl+C 停止服务。
<!-- /pds:Mac -->

<!-- pds:Windows -->
#### Windows PowerShell

```powershell
py -3 -B .agents/skills/personal-frontend/scripts/pds.py brief "侧栏、搜索和批量选择" --compact
py -3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project `
  --id my-project --purpose "批量整理资料" `
  --materials page-layouts,button,field,table,effect-53
if ($LASTEXITCODE -eq 0) {
    Set-Location -LiteralPath ../my-project -ErrorAction Stop
    py -3 -B .agents/skills/personal-frontend/scripts/pds.py preview
    py -3 -B .agents/skills/personal-frontend/scripts/pds.py check
}
```

查看参考页时，在新项目里运行 `py -3 -m http.server 8000 --bind 127.0.0.1`，浏览器打开 `localhost:8000/design/reference.html`。按 Ctrl+C 停止服务。
<!-- /pds:Windows -->

`design/project.json` 记录项目配置与固定版本，`system/` 存放所选实现。下文命令沿用上方的脚本路径。默认陶土，`--theme neutral` 切换到中性灰，`--density compact` 选用 36px 控件。手改配置后在项目内运行 `build`。

- `brief`、`search`、`init` 可重复传 `--action select` 和 `--exclude 导出`。用 `describe --summary field table toast` 批查。若传 `init --materials`，以清单为准。
- 在库中用 `example` 列出组合范例。`example reorder ../radio` 生成可双击的播出单。另有合同审批、设备台账和长文校对。范例不随 `init` 复制。
- 在项目里用 `describe search --example` 查参数，用 `render search --props '{}'` 生成白底搜索框。普通输入用 `input`，其余常用入口有 `textarea`、`radio`、`slider`、`progress`、`empty`、`breadcrumb`、`pagination`。用 `describe select dropdown --example` 一次查询单选下拉和操作菜单，按输入顺序返回。
- 已有工程首次接入时用 `init ../app --mode runtime --id app --purpose "工单" --materials button,select`，只新建 `design/`。从兼容库调用 `build`、`render`、`check`，加 `--project ../app`。
- 在取用源运行 `status --project ../my-project`，按 `next` 核对改动或缺失项。兼容时用 `add ../my-project --materials skeleton,autocomplete` 或 `remove ../my-project --materials skeleton`。共用依赖保留。
- `upgrade ../my-project` 预演，核对后加 `--apply`。冲突时整批停止。轻量清单格式 2 只按同版所用依赖判断。轻量项目缺少 `design/pds.lock.json` 时从历史恢复。完整副本跨构建缺清单或涉及旧文件改名时，用 `--from 可信旧库目录` 调用该库 CLI 复建。
- `brief` 以 6 KiB 的 UTF-8 输出为目标，先省略通用参数，保留自定义规则。按 `business` 补业务逻辑，优先复测 `retest`。读过规则可传 `--known-rules <rulesId>`。动效契约见 `describe ID --example` 的 `portable`。`stale: true` 表示查询采用了最新源码，按 `rebuild` 提示重建后再取用。错误以 JSON 写入标准错误，执行失败返回 1，参数错误返回 2。

### 最小页面接入示例

保存为项目根目录的 `index.html`，将 `data-pds-project` 改为项目 ID，在 `localhost:8000` 预览。动态插入视图后调用 `mount(view)`，移除前对同一容器调用 `destroy(view)`。双击页用 `inline --project ../app --entry pages/index.html` 输出轻量 HTML，按实际保存位置填写页面路径。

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

双击源仓库根目录的启动脚本，离线浏览**设计手册、动效库、项目基准和整页样板**。动效库可并排比较。整页样板默认采用 Mac 内屏实测的网页内容区，可切换分屏和外接屏预览。

- Mac：运行 [打开动效预览.command](打开动效预览.command)（结束预览请运行 [关闭设计服务.command](关闭设计服务.command)）
- Windows：运行 [打开动效预览.cmd](打开动效预览.cmd)（结束预览请运行 [关闭设计服务.cmd](关闭设计服务.cmd)）
<!-- /pds:source -->

---

## 交付前自检

`pds.py check` 核对本地资源、引用和作用域。缺失依赖和外部静态资源会报错，默认允许业务导航和 API。纯离线交付用 `check --profile offline`。框架项目先构建，再用 `check --profile host --entry dist/index.html --web-root dist`，多入口可重复传 `--entry`。按 `deferred` 核对路由、依赖和挂载。

- **静态检查**　`ran` 列出本轮检查的案例，`pageReview` 列出脚本或样式变动的页面。完整副本复用未变的结果，保留警告。影响范围不明时先复查相关页面，仍无法定位再用 `--full`。轻量项目每次全查。`warnings` 和 `motion` 只提醒。
- **页面测量**　首次在双主题下运行 `PersonalDesign.checkGeometry()`，以后按 `remaining` 检查受影响处，如 `PersonalDesign.checkGeometry(document, ["U33"])`。未命中目标时先触发对应状态，布局停稳后复查。加载方式见[材料采用](个人设计系统/材料采用.md#复查)。
- **操作实测**　先看 `remaining` 指出的本次重点。`manual` 保留适用操作，未变项只补测缺少实测结果的部分。例如复制失败后重试，要核对剪贴板内容和提示。

完整副本用 `preview` 构建项目参考页。发布可排除 `design/preview/` 和 `design/reference.html`。生产入口无需加载检查器或访问原库。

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
