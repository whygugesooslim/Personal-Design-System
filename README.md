# Personal Design System · 0.10.1

[中文](#中文) · [English](#english) · MIT

## 中文

这套个人前端审美基准库让不同 AI Agent 沿用相同的排版、配色和交互习惯。14 项基础材料和 73 项动效按操作检索，默认面向桌面与宽屏。

可以把库目录和下面的任务一起交给 Agent。

> 先读 [AGENTS.md](AGENTS.md)。做一个能批量归档的资料库，左侧放可调宽度的目录，右侧保留列表和详情。按操作查材料，把所需实现复制进新项目。移走基准库后，页面仍能运行和修改。

## English

A personal design reference for consistent desktop interfaces across AI agents. Search 14 foundations and 73 motion patterns by task. Clay is the default theme. Use `--theme neutral` for gray.

> Read [AGENTS.md](AGENTS.md). Build a document library with a resizable sidebar, list, detail view and bulk archiving. Copy the selected components into the project so it runs independently.

<details>
<summary>取用与项目接入 · Mac / Windows setup</summary>

在库根目录用 Python 3.10+ 运行。保留隐藏目录。先查材料，再复制到新目录。

Run from the library root with Python 3.10+. Keep hidden folders. Use `brief` to find patterns and `init` to create a separate project.

<!-- pds:Mac -->
Mac 终端

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "侧栏和批量选择"
python3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project --id my-project --materials page-layouts,button,field,effect-53 --purpose "批量整理资料"
```
<!-- /pds:Mac -->

<!-- pds:Windows -->
Windows PowerShell

```powershell
py -3 -B .agents/skills/personal-frontend/scripts/pds.py brief "侧栏和批量选择"
py -3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project --id my-project --materials page-layouts,button,field,effect-53 --purpose "批量整理资料"
```
<!-- /pds:Windows -->

支持技能的工具也可以直接调用 [personal-frontend](.agents/skills/personal-frontend/SKILL.md) 或 [WorkBuddy 入口](.workbuddy/skills/personal-frontend/SKILL.md)。

设计取舍见[手册](个人设计系统/手册.md)。用 `search 批量选择` 查操作，`describe effect-53 --example` 看参数。默认陶土，加 `--theme neutral` 改用中性灰。`--tokens` 接受 JSON 对象或参数文件。已有工程先在空目录生成，核对同名文件再合入。

### 在新项目中继续

改用新项目的 `pds.py`。`brief` 读取项目选择，`inspect` 列出配置，`render effect-53 --props props.json` 生成结构。配置改动后运行 `build`，用 `preview` 生成 `design/reference.html`，通过项目 HTTP 服务查看。`check` 只做静态检查。

示例放项目根目录，替换项目 ID。固定配色可移除选择器。动态视图退出前调用 `destroy(root)`。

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

迁移时保留隐藏工具目录。页面运行无需 Python，材料按需另行复制。

Use the project’s own tools for future changes. The UI needs neither Python nor a running copy of this library.

</details>

<!-- pds:source -->
## 页面与交互 · Gallery

### 01　间页 · Reader

拖动目录边界调整阅读空间。切换主题时，照片保持原色。

Resize the index to adjust reading space. Photos retain their colors across themes.

![Reading view](整页样板/01_阅读与整理/查阅.jpg)

### 02　工务 · Work orders

列表与详情并排，切换主题保留当前选择和状态色。

Review tickets side by side with the queue. Theme changes preserve selection and status colors.

![Work orders](整页样板/02_维修工单/桌面.jpg)

#### 按状态筛选 · Filter by status

![Switching queues](整页样板/展示/orders.gif)

### 03　动效库 · Motion library

按操作检索，在同一页试用和比较。

Find and compare patterns by task.

![Motion catalog](整页样板/03_动效素材库/桌面.jpg)

#### 陶土 · Clay

标签页切换内容，数字滚动，分段控件切换时段。

Tabs switch views, numbers roll up, and segments set the time range.

![Tabs, counter and segments](整页样板/展示/motion.gif)
