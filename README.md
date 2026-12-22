# Personal Design System · 0.12.0

[中文](#中文) · [English](#english) · MIT

## 中文

这是一套给 AI Agent 使用的个人前端审美基准库。换模型或项目时，沿用排版、控件和动效规则，按任务重新布局。默认面向桌面与宽屏，收录 14 项基础材料和 73 项动效。

**试着把这个任务交给 Agent**

> 先读 [AGENTS.md](AGENTS.md)。设计一个资料库，左侧目录可调宽，右侧支持搜索和批量归档。区分悬停、当前项和勾选项。把所需实现复制进新项目，移走原库后仍可独立运行。

## English

A personal UI reference for AI agents. Keep typography, controls and motion consistent across desktop projects while adapting the layout to each task. Choose from 14 foundations and 73 motion patterns.

> Read [AGENTS.md](AGENTS.md). Build a document library with a resizable sidebar, search and bulk archiving. Distinguish hovered, active and checked rows. Copy the components into a standalone project.

<details>
<summary>取用与项目接入 · Mac / Windows setup</summary>

在库根目录运行，保留隐藏目录。`brief` 按任务查材料，`init` 复制到新目录。

Use Python 3.10+ at the library root. Keep hidden folders. Run `brief` to find patterns and `init` to copy them.

<!-- pds:Mac -->
Mac 终端

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "搜索和批量选择"
python3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project --id my-project --materials page-layouts,button,field,table,effect-53 --purpose "批量整理资料"
```
<!-- /pds:Mac -->

<!-- pds:Windows -->
Windows PowerShell

```powershell
py -3 -B .agents/skills/personal-frontend/scripts/pds.py brief "搜索和批量选择"
py -3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project --id my-project --materials page-layouts,button,field,table,effect-53 --purpose "批量整理资料"
```
<!-- /pds:Windows -->

[Agent](.agents/skills/personal-frontend/SKILL.md) · [WorkBuddy](.workbuddy/skills/personal-frontend/SKILL.md) · [设计手册](个人设计系统/手册.md)

默认陶土，加 `--theme neutral` 改用中性灰。已有工程先在空目录生成，核对同名文件再合入。

Clay is the default. Use `--theme neutral` for gray. For existing apps, generate separately and review before merging.

### 项目内使用 · In your project

用项目内的脚本生成白底搜索框，Windows 用 `py -3` 替换 `python3`。

Use the project’s own script to render a search field with a clear button.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py render field --props '{}'
```

配置改动后运行 `build`。`preview` 生成 `design/reference.html`，`check` 做静态检查。示例放项目根目录，替换项目 ID。动态视图退出前调用 `destroy(root)`。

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

运行页面无需 Python 或原库服务。

Serve the project over HTTP. The UI runs without Python or the original library.

</details>

<!-- pds:source -->
## 页面与交互 · Gallery

### 01　间页 · Reader

拖动目录边界调整行长，切换主题保留照片原色。

Drag the sidebar edge to adjust line length. Photos keep their colors.

![Reading view](整页样板/01_阅读与整理/查阅.jpg)

### 02　工务 · Work orders

切换工单状态时，结果数即时更新。列表与详情并排，方便核对。

Filter counts update immediately. Review details alongside the queue.

![Work orders](整页样板/02_维修工单/桌面.jpg)

#### 按状态筛选 · Filter by status

![Switching queues](整页样板/展示/orders.gif)

### 03　动效库 · Motion library

按操作检索，在同一页比较动效。

Search by task and compare patterns side by side.

![Motion catalog](整页样板/03_动效素材库/桌面.jpg)

#### 陶土 · Clay

标签页切换内容，分段控件选择时段。数字滚动用于统计，搜索和勾选数量直接显示。

Tabs switch views. Segments set the period. Animate totals, but show search and selection counts immediately.

![Tabs, counter and segments](整页样板/展示/motion.gif)
