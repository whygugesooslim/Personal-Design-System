# Personal Design System · 2.1.1

<!-- pds:source -->
**[Live preview ↗](https://whygugesooslim.github.io/Personal-Design-System/)** · **[Download cross-platform toolkit 2.1.1 (prebuilt)](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v2.1.1/Personal-Design-System-2.1.1.zip)** · [Quick start](#quick-start) · [Source ZIP (main, build required)](https://github.com/whygugesooslim/Personal-Design-System/archive/refs/heads/main.zip)

<!-- /pds:source -->
[简体中文](README.md) · **English** · [MIT License](LICENSE)

Give AI agents a consistent starting point for typography, control sizes and interaction. Use the design guidance on its own or copy selected components into an independent project.

<!-- pds:source -->
<table>
  <tr>
    <td width="50%">
      <img src="整页样板/01_阅读与整理/查阅.jpg" alt="Jianye — Editorial reading and curation reference" />
      <br />
      <sub><strong>Jianye · Reading &amp; Curation</strong> — Resizable sidebar, controlled line measure, natural photography</sub>
    </td>
    <td width="50%">
      <img src="整页样板/02_维修工单/桌面.jpg" alt="Gongwu — Work orders workbench reference" />
      <br />
      <sub><strong>Gongwu · Operations Workbench</strong> — Adaptive columns, bulk assignment and CSV export</sub>
    </td>
  </tr>
</table>
<!-- /pds:source -->

---

## Why This Baseline Exists

The library records design decisions and turns past mistakes into numbered checks. Layout follows the task. The reader limits line length, the work order table aligns fields, and the gallery adapts its columns to the available width.

```mermaid
flowchart LR
  A["Choose materials"] --> B["pds.py init"]
  C["Optional lookup · pds.py brief"] -.-> A
  B --> D["Build the page with local files"]
  D --> E["pds.py check + browser review"]
```

<!-- pds:source -->
---

## Reference Archetypes & Live Motion

Six interactive examples show how the same controls and typography adapt to different kinds of work. The five standalone HTML files open offline. The motion library runs in the local preview.

### 01 · Jianye — Reading & Curation

Drag the edge of the `20vw` sidebar to resize it. Focus mode moves the index into a drawer and gives the text more room. Photos keep their colors in both themes.

<table>
  <tr>
    <td width="50%">
      <img src="整页样板/01_阅读与整理/查阅.jpg" alt="Jianye reading split view" />
      <br />
      <sub><strong>Reading Mode</strong> — Resizable sidebar, pure-white search field, hover-scrolling long titles</sub>
    </td>
    <td width="50%">
      <img src="整页样板/01_阅读与整理/专注.jpg" alt="Jianye focus mode" />
      <br />
      <sub><strong>Focus Mode</strong> — Index tucked into a drawer with split title and reading column</sub>
    </td>
  </tr>
</table>

See [Widescreen capture](整页样板/01_阅读与整理/宽屏.jpg) · [Design notes (ZH)](整页样板/01_阅读与整理/DESIGN.md)

### 02 · Gongwu — Work Orders Workbench

Facility teams can compare queues, locate equipment and update tickets on one screen. Wider screens reveal extra columns. The page uses **18 motion patterns** and distinguishes hovered, active and checked rows. Sort by priority or due date, then export all filtered results or just the checked tickets.

![Gongwu desktop workbench](整页样板/02_维修工单/桌面.jpg)

#### Status Filtering with Instant Counts

When you switch queues, the tab indicator slides and counts update in the same frame as the table.

![Switching work order queues](整页样板/展示/orders.gif)

See [Widescreen capture](整页样板/02_维修工单/宽屏.jpg) · [Design notes (ZH)](整页样板/02_维修工单/DESIGN.md) · [Download recording (WebM)](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v0.15.0/work-orders.webm)

### 03 · Motion Library — Task Search & Comparison

Search **73 motion and interaction patterns** by task, compare them side by side, see them in full pages and copy the markup.

<table>
  <tr>
    <td width="50%">
      <img src="整页样板/03_动效素材库/桌面.jpg" alt="Motion library full catalog" />
      <br />
      <sub><strong>Interactive Catalog</strong> — Browse by category or task and test every pattern directly on stage</sub>
    </td>
    <td width="50%">
      <img src="整页样板/03_动效素材库/场景检索.jpg" alt="Task search with full-page references" />
      <br />
      <sub><strong>Intent Search</strong> — Find pattern #47 Link Underline and inspect its real full-page instances</sub>
    </td>
  </tr>
</table>

#### Core Control Motion in Clay Theme

Tabs (18) switch views. Counters (41) animate summary totals. The selected segment (62) settles with a slight bounce.

![Tabs, rolling counter, and segmented control demo](整页样板/展示/motion.gif)

See [Widescreen capture](整页样板/03_动效素材库/宽屏.jpg) · [Design notes (ZH)](整页样板/03_动效素材库/DESIGN.md) · [Download recording (WebM)](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v0.15.0/motion-library.webm)

### 04 · Guangce · Photography

Browse ten photographs at their original proportions, zoom into a single frame, or open local images.

![Guangce · Photography](整页样板/04_摄影作品与图像浏览/桌面.jpg)

[Source HTML](整页样板/04_摄影作品与图像浏览/index.html) · [Widescreen grid](整页样板/04_摄影作品与图像浏览/宽屏.jpg) · [Design notes (ZH)](整页样板/04_摄影作品与图像浏览/DESIGN.md)

### 05 · Kedu · Bookshop analytics

Explore sales across five stores, compare daily or weekly trends and check the underlying demo data in a CSV.

![Kedu · Bookshop analytics](整页样板/05_数据分析与可视化/桌面.jpg)

[Source HTML](整页样板/05_数据分析与可视化/index.html) · [Widescreen](整页样板/05_数据分析与可视化/宽屏.jpg) · [Design notes (ZH)](整页样板/05_数据分析与可视化/DESIGN.md)

### 06 · Dieyin · Poster editor

Arrange Hokusai prints and type, edit the layer order, then export a 1080 × 1350 PNG without guides.

![Dieyin · Poster editor](整页样板/06_编辑器与创作工具/桌面.jpg)

[Source HTML](整页样板/06_编辑器与创作工具/index.html) · [Widescreen](整页样板/06_编辑器与创作工具/宽屏.jpg) · [Design notes (ZH)](整页样板/06_编辑器与创作工具/DESIGN.md)
<!-- /pds:source -->

---

## Core Aesthetic & Engineering Principles

### Clay and Neutral

Start with **Clay** or switch to **Neutral** with `--theme neutral` or the built-in picker. Use similar light backgrounds for panels and darker tones for text and small accents. Both themes share typography and press lighting.

| Semantic Token | Clay `clay` (Default) | Neutral `neutral` | Role |
| --- | --- | --- | --- |
| Sidebar surface `canvas` | `#f8f4ef` | `#f7f7f7` | Persistent left rail and secondary chrome |
| Content surface `paper` | `#fffdf9` | `#fefefe` | Primary reading and working surface |
| Primary ink `ink` | `#362a25` | `#292929` | Headings, body copy, and key values |
| Secondary text `muted` | `#735f55` | `#636363` | Captions, timestamps, and metadata |
| Accent & focus `accent` | `#94492e` | `#484848` | Links, active indicators, and keyboard focus |
| Active highlight `soft` | `#f1dfd3` | `#ececec` | Selected item and active navigation pill |
| Off switch `switch-off` | `#cabdb3` | `#c2c2c2` | 36×20px pill track and a round thumb |
| Search border `search-line` | `#9d887a` | `#8d8d8d` | White fill, 1px resting border |
| Control track `control-track` | `#eadfd7` | `#e2e2e2` | Borderless white thumb. Only forced colors underline the selected option. |

Keep photos true to their original colors. Status indicators, maps and special effects may use their own palettes. Reserve warning colors for risks, destructive actions and errors. Avoid green and greenish gray unless requested, even for success, selection and focus.

### Unified Geometry, Continuous Corners & Layering

- Interface text defaults to `14px`. Reading text has its own scale. Buttons, search, single-line fields, selects, tabs and segments share one outer height (`42px` by default).
- For continuous corners, multiply the height by `14 / 48.5`. Subtract the inset from the outer radius for nested surfaces. A circular thumb sits on a capsule track.
- Search stays white in both themes and supports Esc to clear. Rows distinguish hover, current and checked states. Avoid a second marker when the current row is already clear.
- Buttons sink `1px` on press. Tabs share a sliding indicator. Segments settle with a small rebound. Standalone links can use an underline sweep. Dense rows with a hover fill skip the underline. Dropdown arrows rotate in place. Support keyboard input and reduced motion.
- **Design for everyday desktop use first.** Check composition, spacing and density with real tasks. In split view, allow scrolling and verify controls and focus. On wide screens, check line length and panel proportions.
- Drag either sidebar or drawer by its inner edge. The left sidebar defaults to `20vw`, capped at `320px`. Give extra room to content. Long titles stay on one line and scroll on hover or focus.

---

## What's Inside

| Layer | Inventory | Overview |
| --- | --- | --- |
| **Foundations** | **14 modules** | Semantic tokens & dual themes, page layouts & resizable rail, buttons, inputs & search field, tabs & segments, checkbox, switch, data tables, inline disclosure, overlay panels, context actions, notices, specimen layout, linear icons |
| **Motion Patterns** | **73 patterns** | Shared markup factories and isolated runtime scripts: **32 default candidates**, **19 conditional**, **22 topic-specific** |
| **Rules & Lessons** | By task | Use `brief "工单列表"` for work order priorities and layout ideas, or `brief U33` for switch sizing. |
| **Reference Pages** | **6 in the source repository** | Reading, work orders, motion library, photography, analytics and poster editing |

<details>
<summary>Explore all 7 categories of the 73 motion patterns</summary>

| Category | Count | Representative Patterns |
| --- | --- | --- |
| Overlays & Containers | 11 | Drawer (01), modal dialog (02), dropdown menu (08), lightbox (10) |
| Layout & Arrangement | 10 | Masonry (15), scroll snap carousel (17), tabs (18), shrinking sticky header (19) |
| Surface & Lighting | 14 | Ambient shadow (24), frosted glass (25), film grain (26), shine sweep (33) |
| Motion & Physics | 16 | Staggered reveal (38), count up (41), scroll progress (45), link underline (47) |
| State & Feedback | 10 | Toggle switch (52), drawn checkmark (53), progress ring (54), copy feedback (60) |
| Controls & Inputs | 6 | Segmented control (62), progress steps (63), autocomplete (64), floating label (65) |
| Interface Details | 6 | Image hover zoom (68), before/after slider (69), pull to refresh (70), sticky action bar (72) |

</details>

---

## Quick Start

Use Python 3.10+ with a built library or the prebuilt `Personal-Design-System-2.1.1.zip` toolkit. Extract the toolkit with `.agents` and `.workbuddy` intact and enter `Personal-Design-System/`. Run the commands below at the library root. On Windows, replace `python3` with `py -3`.

<!-- pds:source -->
Using a GitHub checkout or source ZIP? [Build the library first](#build-from-source).
<!-- /pds:source -->

Run `init` once to add the page layout and button to `../my-project/design/`.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project --id my-project --materials page-layouts,button
```

Save the following as `../my-project/index.html`. The value of `data-pds-project` must match `--id`.

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Equipment checks</title>
  <link rel="stylesheet" href="./design/index.css">
</head>
<body class="pds pds-page-root" data-pds-project="my-project">
  <main class="pds-page">
    <h1>Equipment checks</h1>
    <p>Units checked <output id="count">0</output></p>
    <button type="button" class="pds-button" id="record">Record a check</button>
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

Start a local server and open `127.0.0.1:8000`. Each click on **Record a check** adds one to the count. Press Ctrl+C in the terminal to stop the server.

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory ../my-project
```

### Existing projects

To add a single-select control, use a library with the [same version and implementation fingerprint](个人设计系统/材料采用.md#来源与文件核对) as the project. This command adds the material once and rebuilds the project files. Then use `render` to generate the control markup and insert it into your page.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py build --project ../my-project --add select
```

If the original toolkit lacks `--add`, see [Continue development](个人设计系统/材料采用.md#继续开发). If the library is missing, see [Recover the original build](个人设计系统/材料采用.md#找回原构建).

Projects in the 2.0 format support read-only queries and checks across versions. To change versions, preview the upgrade in the target library. Review the differences and preserve local edits before repeating the command with `--apply`.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py upgrade --project ../my-project
```

### Offline pages and checks

Maintain your application source separately. By default, `inline` prints a standalone HTML starter without writing to disk.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py inline --project ../my-project --entry offline.html
```

Add your content outside the generated sections and save as `../my-project/offline.html`. For later updates, append `--apply` to the command above to [refresh verified sections](个人设计系统/材料采用.md#单文件交付). Run the following check and open the file directly to test it.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py check --project ../my-project --profile offline --entry offline.html
```

For the original example, run `python3 -B .agents/skills/personal-frontend/scripts/pds.py check --project ../my-project --entry index.html`. See [Verification](个人设计系统/材料采用.md#复查) for framework builds and browser checks.

### Find materials and guides

Optionally look up a task such as a work order list.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表" --compact
```

- For AI agents, start with [AGENTS.md](AGENTS.md), the [Agent Skill](.agents/skills/personal-frontend/SKILL.md) or the [WorkBuddy Skill](.workbuddy/skills/personal-frontend/SKILL.md).
- [Handbook](个人设计系统/手册.md) · [Material integration](个人设计系统/材料采用.md) · [React and Vue](个人设计系统/材料采用.md#挂载与退出) · [Lessons](个人设计系统/经验与纠错.md)

<!-- pds:source -->
### Build from source

Install the development dependencies at the repository root and build the library and previews. Repeat the second command if the build becomes stale.

```sh
python3 -m pip install -r 工具/requirements-dev.txt
python3 -B 工具/check_docs.py --rebuild
```

[Back to Quick Start](#quick-start) · [Maintenance guide](工具/维护.md)

Open the local preview on [macOS](打开动效预览.command) or [Windows](打开动效预览.cmd). Stop it on [macOS](关闭设计服务.command) or [Windows](关闭设计服务.cmd).
<!-- /pds:source -->
