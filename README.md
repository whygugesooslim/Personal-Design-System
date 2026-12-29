# 同调 Common Tone · 3.0.0

同调是一套面向中文桌面应用的开源设计系统。我们把常用的控件和动效连同设计时的取舍一起整理出来，方便你和 AI 编程助手在不同项目中沿用熟悉的排版和操作方式。

有些细节要放回具体的页面里才看得出用意。譬如读到一半收起目录，正文会随着栏宽的变化重新排版。我们希望读者能接着刚才那一段往下读，不必停下来重新找位置。

**本地交付版，尚未公开发布。** 请使用随附的 `Personal-Design-System-3.0.0.zip`。线上示例和 GitHub 最新发布页可能仍是旧版。

<!-- pds:source -->
[在线体验](https://whygugesooslim.github.io/Personal-Design-System/) · [下载工具包（发布后可用）](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v3.0.0/Personal-Design-System-3.0.0.zip) · [快速开始](#快速开始) · [接入自己的项目](#接入自己的项目) · [73 项动效](https://whygugesooslim.github.io/Personal-Design-System/动效演示台-v1/index.html) · [English](README.en.md)

[![间页切换到专注模式后，正文第一行仍是“房子会动的时候，船就来了。”](整页样板/展示/reader.gif)](https://whygugesooslim.github.io/Personal-Design-System/整页样板/01_阅读与整理/index.html)
<!-- /pds:source -->

## 快速开始

一次盘点几十台设备，最费事的有时是回到列表里找出那一两条没能同步的记录。台账会替你保留这些记录的勾选状态，重试时就省去了这一步。

生成这份模拟台账需要 Python 3.10 或更高版本。

**交给 AI 编程助手**

在当前对话里，把下面的指令和本地工具包的路径一起发给能读写文件的编程助手。无需安装插件或另配 API。

```text
请用我提供的同调 Common Tone 工具包生成一份可以离线打开的设备台账。
如果还没解压，解压时请保留 .agents 和 .workbuddy 两个隐藏目录。
按工具包根目录下 AGENTS.md 的说明，用 pds.py example ledger 在新目录里生成范例。
在浏览器里打开台账，勾选无线麦克风（ZC-205）和会议投影仪（ZC-207）后点“确认盘点”。
等麦克风提示同步超时再点“重试失败项”，确认投影仪的记录没有重复提交。完成后请把 index.html 的完整路径发给我。
```

**自己运行**

<!-- pds:source -->
下文以本地工具包为例。若使用的是仓库源码，请先[从源码构建](#从源码构建)。
<!-- /pds:source -->

解压工具包时请保留 `.agents` 和 `.workbuddy` 两个隐藏目录。以下命令都在 `Personal-Design-System` 目录中运行，Windows 用户请将 `python3` 换成 `py -3`。

命令末尾的 `../demo` 是准备新建的目录。如果上一级目录里已有 `demo` 文件夹，请先改用别的名字，例如 `../demo-2`。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py example ledger ../demo
```

双击新目录里的 `index.html` 打开台账，在五台设备中勾选无线麦克风（ZC-205）和会议投影仪（ZC-207）后点“确认盘点”。

<!-- pds:source -->
![投影仪同步成功，重试时只提交无线麦克风的盘点记录。](整页样板/展示/ledger.gif)
<!-- /pds:source -->

第一次同步时，投影仪会显示“已盘点”，麦克风则会提示“同步超时”。这时列表里只剩麦克风还勾着，点“重试失败项”便能单独提交这一条。刷新页面可恢复初始状态。

工具包里的另外三个范例也用这条命令生成，只需把末尾的 `ledger ../demo` 换成相应的范例名称和新目录。

| 范例 | 替换内容 |
| --- | --- |
| 合同审批 | `approval ../approval` |
| 长文校对 | `proofread ../proofread` |
| 播出编排 | `reorder ../reorder` |

<!-- pds:source -->
## 同一个控件的三种用法

[间页](https://whygugesooslim.github.io/Personal-Design-System/整页样板/01_阅读与整理/index.html#focus)里用来切换“查阅”和“专注”的[分段控件](https://whygugesooslim.github.io/Personal-Design-System/动效演示台-v1/index.html?case=62)，在[光册](https://whygugesooslim.github.io/Personal-Design-System/整页样板/04_摄影作品与图像浏览/index.html#grid)和[刻度](https://whygugesooslim.github.io/Personal-Design-System/整页样板/05_数据分析与可视化/index.html)里也能见到。光册用它在单张照片和网格视图之间切换，刻度则用它选择按日还是按周查看销售趋势。

下图最右边演示了选项切换的过程。白色底板在停稳之前会稍稍越过新选项的中心，再轻轻回弹到文字正下方。

![标签页下方的指示线随选项移动，汇总数字滚动更新，分段控件的选中底板轻微回弹](整页样板/展示/motion.gif)

[浏览六套整页样板](https://whygugesooslim.github.io/Personal-Design-System/动效演示台-v1/comparison.html) · [用叠印做一张海报](https://whygugesooslim.github.io/Personal-Design-System/整页样板/06_编辑器与创作工具/index.html) · [按操作查找动效](https://whygugesooslim.github.io/Personal-Design-System/动效演示台-v1/index.html)

前面用到的四个范例都在工具包里，六套整页样板则随[仓库源码](https://github.com/whygugesooslim/Personal-Design-System/archive/refs/heads/main.zip)提供。下载源码后，除动效库需要[启动本地预览](#从源码构建)外，其余五套都能直接双击各自目录里的 `index.html` 离线浏览。

<details>
<summary>六套样板的设计说明、截图和操作录屏</summary>

### 间页 · 阅读与整理

查阅几篇相关的文章时，把目录留在左侧更便于来回翻找。间页默认把窗口宽度的 18% 留给左侧目录，篇名较长时可以拖动右边缘把这一栏拉宽些。

选定一篇细读时，可以切到专注模式。为了让你在正文重新排版后仍能接着往下读，间页会在收起目录前记下当前的段落和段内的阅读位置。

<table>
  <tr>
    <td width="50%">
      <img src="整页样板/01_阅读与整理/查阅.jpg" alt="间页查阅模式" />
      <br />
      <sub><strong>查阅模式</strong> — 左栏可以按篇名搜索，鼠标停在显示不全的篇名上便能看全。</sub>
    </td>
    <td width="50%">
      <img src="整页样板/01_阅读与整理/专注.jpg" alt="间页专注模式" />
      <br />
      <sub><strong>专注模式</strong> — 收起目录，篇名与正文并排展开。</sub>
    </td>
  </tr>
</table>

[宽屏效果](整页样板/01_阅读与整理/宽屏.jpg) · [设计记录](整页样板/01_阅读与整理/DESIGN.md)

### 工务 · 维修工单

值班人员在[工务](https://whygugesooslim.github.io/Personal-Design-System/整页样板/02_维修工单/index.html)里核对工单时，随时可以对照右侧的设备详情。分屏后留给列表的地方窄了，我们便把原本各占一列的编号和位置移到标题下方。两张工单即便同名，也能分辨各自报修的是哪一处。

工单可以按优先级或截止时间排序。整份查询结果可以一次导出，也可以只挑其中几张。勾选两张工单后再点开第三张核对详情，导出的仍是先前勾选的两张。

![工务桌面工作台](整页样板/02_维修工单/桌面.jpg)

切换状态时，标签下方的细线会随之移动。还没等它停稳，列表和工单数已经更新了。

![切换工单状态演示](整页样板/展示/orders.gif)

[宽屏效果](整页样板/02_维修工单/宽屏.jpg) · [设计记录](整页样板/02_维修工单/DESIGN.md) · [下载操作录屏（WebM）](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v0.15.0/work-orders.webm)

### 动效库 · 按操作查找动效

刚才那道随标签移动的细线，在动效库里只要搜“切换工单状态”就能找到。我们把样板里的常用操作也收进了搜索词，方便记得某种用法却叫不出动效名称的人查找。

在预览区并排试过几种动效后，还可以回到整页样板里看看实际效果。

<table>
  <tr>
    <td width="50%">
      <img src="整页样板/03_动效素材库/桌面.jpg" alt="动效库全部目录" />
      <br />
      <sub><strong>交互目录</strong> — 挑几种用途相近的动效并排试用。</sub>
    </td>
    <td width="50%">
      <img src="整页样板/03_动效素材库/场景检索.jpg" alt="按场景检索动效并查看整页实例" />
      <br />
      <sub><strong>按操作检索</strong> — 搜索“下一篇”即可找到第 47 项“下划线扫过”。</sub>
    </td>
  </tr>
</table>

工务里也用到了前面动图中的标签页（18）、数字滚动（41）和分段控件（62）。我们只在汇总统计里让数字滚动。筛选工单时，数量和列表一起更新，免得每改一次条件都得等数字停稳才知道还剩几张工单。

[宽屏效果](整页样板/03_动效素材库/宽屏.jpg) · [设计记录](整页样板/03_动效素材库/DESIGN.md) · [下载操作录屏（WebM）](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v0.15.0/motion-library.webm)

### 光册 · 浏览照片

《群山与流沙》收录了十幅摄于美国科罗拉多州大沙丘的照片。第六幅《雨幡之外》的图注写道：“远山隐在雨里。草原上那一线日光沿着地平线一直伸到彩虹脚下。”

这幅全景的宽度接近高度的四倍。为了在浏览整组作品时也能看全这道光，我们只把同一行照片的高度取齐，宽度则依各自的比例而定。想看得更仔细，还可以点开大图进入灯箱。

![光册 · 摄影作品与图像浏览](整页样板/04_摄影作品与图像浏览/桌面.jpg)

[单页源码](整页样板/04_摄影作品与图像浏览/index.html) · [宽屏网格](整页样板/04_摄影作品与图像浏览/宽屏.jpg) · [设计记录](整页样板/04_摄影作品与图像浏览/DESIGN.md)

### 刻度 · 书店销售分析

我们用折页书店五家门店的模拟账目做了一份月报。翻到三月，图上代表本月销售额的实线一直延伸到三十一日，用来对照上月的虚线却提前三天停住了。

这一年二月只有二十八天。若为了把两条线画得一样长而在月底补上三个零，图上就会平白多出一次销售额的骤降。

点选曲线上的某一天，就能比较当天各类图书的销售额，或是看看门店零售、线上商城和团体订购各占多少。各家门店的数据也能单独导出为 CSV，方便核对。

![刻度 · 数据分析与可视化](整页样板/05_数据分析与可视化/桌面.jpg)

[单页源码](整页样板/05_数据分析与可视化/index.html) · [宽屏效果](整页样板/05_数据分析与可视化/宽屏.jpg) · [设计记录](整页样板/05_数据分析与可视化/DESIGN.md)

### 叠印 · 海报编辑

在《富岳三十六景》的展览海报上，葛饰北斋的《凯风快晴》横贯画面中部。展名排在版画上方，展期和场馆则落在下方的留白里。换一幅比例不同的作品，图文之间的疏密也得重新斟酌。

画布左侧列出了各个图层的叠放次序，右侧的工具随选中的图层而变。用来对齐的点阵和辅助线只在编辑时可见。导出 PNG 时，画布外的界面用哪套配色都不会影响海报本身。

![叠印 · 编辑器与创作工具](整页样板/06_编辑器与创作工具/桌面.jpg)

[单页源码](整页样板/06_编辑器与创作工具/index.html) · [宽屏效果](整页样板/06_编辑器与创作工具/宽屏.jpg) · [设计记录](整页样板/06_编辑器与创作工具/DESIGN.md)

</details>
<!-- /pds:source -->

## 接入自己的项目

**只借鉴设计**，可以读[设计手册](个人设计系统/手册.md)和[经验与纠错](个人设计系统/经验与纠错.md)，也可以让助手从目录里挑出适用的经验，无须初始化项目。

例如做书店月报，店长想看这个月卖了多少钱，各类书又占多少。先看账目，想好画面要让人一眼看清什么。`brief --list` 默认只展开五个构图选项。用 `--pick` 读“总量与构成”这一条，也可以跨组直接选多条，或沿用自己的构思。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief --list
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief --pick 总量与构成
```

布局还可以调整时，用 `brief --list 空间动效` 查看分组。例如，临时查看另一层内容和停在某处比较两个版本，适合的交互就不同，用 `brief --list 对照` 可以查看这两种情境。具体操作可从 `brief --list 动效` 的八个场景中选，也可直接查 `brief --list 浏览图片`。

**接手已有项目**时，先读项目里的 `DESIGN.md` 和 `design/project.json`（如果有）。用 `inspect --project ../my-project` 查找组件定义和调用处。例如给列表补搜索框时，可以沿用助手上次为同类列表写的搜索框。

需要新控件时，按[接入指南](个人设计系统/材料采用.md#新项目接入)把所需代码放进项目。移走工具包后，应用仍能独立运行。也可以按关键词查找控件、布局建议和复查事项。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表" --compact
```

用 `brief U33` 可以查到开关尺寸的来由。要区分单选下拉框和操作菜单，用 `describe select dropdown --summary` 对照两者的用途。

**看整页效果**时，让助手按正常尺寸看完整画面，比较预期重心和实际最抢眼的内容，调整后再看。细化前，助手先记下自己的观察。若当前工具能把同一张截图交给独立助手复核，就只附上任务和必要要求，等对方看过一次再对照意见。工具包本身不会自动发起委派，未能独立复核时应在交付中注明。

<details>
<summary>新建设备点检页面</summary>

这个点检页面只用到基本布局和一个按钮。下面的命令会在 `../my-project/design/` 目录里生成所需的文件。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project --id my-project --materials page-layouts,button
```

将下面的代码保存为 `../my-project/index.html`。其中的 `data-pds-project` 沿用上一步为 `--id` 指定的项目名。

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

用下面的命令启动本地服务后，在浏览器中打开 `http://127.0.0.1:8000` 试用。每点一次“记录一台”，点检总数就会加一。回到终端按 Ctrl+C 可停止服务。

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory ../my-project
```

</details>

<details>
<summary>给已有项目添加控件或升级版本</summary>

给刚才的点检页面添加单选下拉框之前，请先[核对项目使用的版本和文件](个人设计系统/材料采用.md#来源与文件核对)，再到与项目匹配的工具包根目录运行以下命令。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py build --project ../my-project --add select
```

`build` 会把下拉框加入原有的控件清单，合并重复项后更新 `design/` 目录下的文件。要把下拉框放到页面上，还需用 `render` 生成相应的代码。

旧版工具若没有 `--add` 选项，请按[继续开发](个人设计系统/材料采用.md#继续开发)一节的说明手动添加。需要重新获取原来的工具包时，可参阅[找回原构建](个人设计系统/材料采用.md#找回原构建)。

采用 2.0 格式的项目无须升级也能跨版本查询和检查。旧项目继续使用原构建。主动升级时，原中性灰（`neutral`）项目的浅色外观会保留在项目色板中。旧偏好不会触发深色模式。

在目标工具包根目录运行下面的命令预览差异。核对差异并备份本地修改后，加上 `--apply` 重新运行才会正式升级。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py upgrade --project ../my-project
```

</details>

<details>
<summary>检查页面并制作离线 HTML 文件</summary>

在工具包根目录运行以下命令，检查刚才的点检页面。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py check --project ../my-project --entry index.html
```

`check` 会检查代码和配置，并列出[需要在浏览器里复查的内容](个人设计系统/材料采用.md#复查)。试用刚才的页面时，不妨将窗口缩到半屏，按 Tab 键把焦点移到“记录一台”上。按钮四周的焦点标记应当清晰可见，按下回车键后计数也应随之增加。

要让人双击一个文件就能离线使用这个页面，可以用 `inline` 把所需的样式和脚本写进同一份 HTML 模板。命令默认将模板输出到终端，请将输出内容保存为 `../my-project/offline.html`。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py inline --project ../my-project --entry offline.html
```

编辑模板时，把自己写的内容放在自动生成的区域之外。以后在命令末尾加上 `--apply` 就能单独[更新生成区域](个人设计系统/材料采用.md#单文件交付)，保留其余内容。

用下面的命令检查文件后，还要双击打开它，确认离线时页面也能正常使用。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py check --project ../my-project --profile offline --entry offline.html
```

在 React 或 Vue 项目中使用这些控件，另见[挂载与退出](个人设计系统/材料采用.md#挂载与退出)。

</details>

<details>
<summary>界面布局、控件与配色</summary>

**阅读与布局**

界面文字默认用 `14px`，阅读区的正文则根据文章的篇幅和版心宽度另定字号与行距。

在笔记本电脑上，左侧栏放复杂目录时，建议先用窗口宽度的 18%。换到宽屏显示器上仍按这个比例分配，目录里就会空出很大一块。我们给侧栏的默认宽度设了 `320px` 的上限，把多出来的空间留给文章和表格。

侧栏和抽屉都可以直接拖动边缘调整宽度。偶尔遇到一个显示不全的标题，倒不必特意拉宽整栏。鼠标悬停或键盘焦点移到标题上时，全文会滚动显示。

**控件与圆角**

按钮、输入框、下拉框和分段控件经常排在同一行。为了让它们的上下边缘自然对齐，我们把这几种控件的默认高度统一定为 `42px`。要改高度，调整 `button-height` 即可。

同调的矩形控件采用**连续圆角**。沿着轮廓看过去，直边在接近转角时渐渐弯成一道弧。绘制时先将控件高度乘以 `14 / 48.5` 得到基准半径，再换算成曲线的半轴长度。

分段控件的圆角还要顾及内外两层的关系。选中项底板和轨道之间的那一圈留白，到了转角处也要和直边处一样宽。以 `42px` 高的控件为例，底板从外框向内缩进 `3.5px`，圆角的半轴也随之缩短 `3.5px`。

开关两端的留白也照此处理。圆形滑块移到胶囊形轨道的任意一端时，恰好与那一端的半圆同心。

**操作反馈**

按下按钮时，文字和图标下沉 `1px`，原本落在按钮外侧的阴影也随之转到内侧。松手后按钮恢复原状。

鼠标移到独立的文字链接上，文字下方会从左向右展开一道细线。在密集的列表里，整行底色的变化已经足以标明鼠标停在哪里，再画一道线反而多余。浅色和深色模式都保留键盘焦点提示，也会按系统设置减弱动效。

**陶土浅色与深色**

默认用暖白纸面衬深褐色文字。在 `init` 时加 `--theme dark`，新项目就会用暖炭底衬米白字。照片保留原色，图表里的同一类别在两种模式下都应容易辨认。

| 用途 | 浅色 `clay`（默认） | 深色 `dark` |
| --- | --- | --- |
| 内容底色 `paper` | `#fffdf9` | `#24211f` |
| 正文 `ink` | `#362a25` | `#f3ece4` |
| 强调与焦点 `accent` | `#94492e` | `#efa982` |

在 `design/project.json` 的 `palette` 中按用途定色。下面是一份只定义销售额颜色的色板。运行 `build --project ../my-project` 后，销售额曲线与图例都可以用 `var(--pds-sales)` 取色。

```json
{"sales": {"clay": "#853f2c", "dark": "#edb292"}}
```

基础配色避开了绿色和偏绿的灰色。只有出错或需要确认有风险的操作时，才用警示色提醒。

</details>

<details>
<summary>14 项基础材料和 73 项动效</summary>

14 项基础材料涵盖了界面配色和尺寸、页面布局、可调宽度的侧栏，以及按钮、输入框、搜索框、标签页、分段控件、复选框、开关、表格、浮层和图标等常用元素。

动效库收录了 73 项动效，其中 32 项通用，19 项可按需选用，另有 22 项用于特定场景。下表按使用场景列举了部分示例，括号里的编号对应动效库中的条目。

| 分类 | 数量 | 示例 |
| --- | --- | --- |
| 浮层与收纳 | 11 | 抽屉（01）、模态框（02）、下拉菜单（08）、灯箱（10） |
| 布局与排列 | 10 | 瀑布流（15）、吸附轮播（17）、标签页（18）、吸顶收缩（19） |
| 材质与光影 | 14 | 多级阴影（24）、毛玻璃（25）、噪点肌理（26）、光泽扫过（33） |
| 动效与物理 | 16 | 交错入场（38）、数字滚动（41）、滚动进度（45）、下划线扫过（47） |
| 状态与反馈 | 10 | 开关（52）、勾选描边（53）、环形进度（54）、复制反馈（60） |
| 控件与输入 | 6 | 分段控件（62）、步骤条（63）、自动补全（64）、浮动标签（65） |
| 界面细节 | 6 | 图片悬停放大（68）、前后对比（69）、下拉刷新（70）、吸底操作条（72） |

</details>

<!-- pds:source -->
<a id="从源码构建" name="从源码构建"></a>
<details>
<summary>从源码构建并在本机预览</summary>

使用已构建的工具包可以跳过这一步。第一次从源码构建时，请在仓库根目录依次运行下面两条命令。第一条命令用来安装开发依赖，以后重新生成库文件和预览页时只需运行第二条。

```sh
python3 -m pip install -r 工具/requirements-dev.txt
python3 -B 工具/check_docs.py --rebuild
```

在本机预览动效库时，请根据操作系统运行 [macOS 启动脚本](打开动效预览.command) 或 [Windows 启动脚本](打开动效预览.cmd)。预览结束后用对应的 [macOS 关闭脚本](关闭设计服务.command) 或 [Windows 关闭脚本](关闭设计服务.cmd) 停止服务。

[返回快速开始](#快速开始) · [维护指南](工具/维护.md)

</details>
<!-- /pds:source -->

[材料采用](个人设计系统/材料采用.md) · [AGENTS.md](AGENTS.md) · [Agent Skill](.agents/skills/personal-frontend/SKILL.md) · [WorkBuddy Skill](.workbuddy/skills/personal-frontend/SKILL.md) · [MIT 许可](LICENSE)
