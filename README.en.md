# Personal Design System · 1.0.0

<!-- pds:source -->
**[Live preview ↗](https://whygugesooslim.github.io/Personal-Design-System/)** · [Quick start](#quick-start) · [Download source ZIP (main)](https://github.com/whygugesooslim/Personal-Design-System/archive/refs/heads/main.zip)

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

The library captures design choices that would otherwise need explaining to each new agent. Past mistakes become numbered checks. The layout follows the work. The reader limits line length, the work order table aligns fields, and the gallery adapts its columns to the space available. Each project carries its own files and runs without the original library or a CDN.

```mermaid
flowchart LR
  A["Natural-Language Task"] --> B["pds.py brief<br/>Rules · Patterns · Review Checks"]
  B --> C["pds.py init<br/>Copy Standalone Bundle"]
  C --> D["pds.py render / build<br/>Shared Markup & Theme Build"]
  D --> E["pds.py check + checkGeometry()<br/>Static & Runtime Geometry Audit"]
  E --> F["Self-Contained Frontend App"]
```

<!-- pds:source -->
---

## Reference Archetypes & Live Motion

Six interactive examples show how the same controls and typography adapt to different kinds of work. The five standalone HTML files open offline. The motion library runs in the local preview.

### 01 · Jianye — Reading & Curation

A quiet editorial workspace for long-form reading and essay curation. The permanent left sidebar defaults to `20vw` and resizes cleanly by dragging its edge; body text adapts to remaining space, or collapses the index into a drawer in Focus Mode. Photographs always preserve their natural colors across theme switches.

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

Switching queues glides the tab indicator smoothly while updating counts in the same frame as the table — avoiding misleading transient numbers during rapid filtering:

![Switching work order queues](整页样板/展示/orders.gif)

See [Widescreen capture](整页样板/02_维修工单/宽屏.jpg) · [Design notes (ZH)](整页样板/02_维修工单/DESIGN.md) · [Download recording (WebM)](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v0.15.0/work-orders.webm)

### 03 · Motion Library — Task Search & Comparison

An interactive catalog of all **73 motion and interaction patterns**. Search by real user intent (such as *"next article"* or *"switch order status"*), compare candidates live side by side, jump straight to full-page usage examples, and copy adoption markup in one click.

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

Tabs (`#18`) switch peer views, rolling counters (`#41`) are reserved for summary totals, and segmented controls (`#62`) glide with a subtle single-bounce settle:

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

- **Color discipline**: Photographs retain natural lighting and original color; operational statuses, maps, and topic animations may use independent color; danger red is reserved for explicit risk confirmation, revealed destructive actions, and real errors; **no default green or green-tinted gray** (including success, selection, and focus states) unless explicitly requested.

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
| **Rules & Lessons** | By task | `brief "maintenance tickets"` returns task priorities in `workflows` and layout ideas in `pages`. Choose your own composition. Use `brief U33` for switch checks. |
| **Reference Pages** | **6 in the source repository** | Reading, work orders, motion library, photography, analytics and poster editing |

<details>
<summary>Explore all 7 categories of the 73 motion patterns</summary>

| Category | Count | Representative Patterns |
| --- | --- | --- |
| Overlays & Containers | 11 | Drawer (01), Modal Dialog (02), Bottom Sheet (03), Accordion (04), Popover (05), Command Palette (07), Dropdown (08), Toast (09) |
| Layout & Arrangement | 10 | Adaptive grids, shared-element transitions, list choreography, sticky headers, and reading structures |
| Surface & Lighting | 14 | Contact shadows, surface hierarchy, glass treatments, ambient light, and tactile finishes |
| Motion & Physics | 16 | Staggered entrance (38), Rolling counter (41), Scroll progress (45), Link underline sweep (47), and spring curves |
| State & Feedback | 10 | Drawn checkmark (53), Progress ring (54), Copy feedback (60), Stepper (63), and live status transitions |
| Controls & Inputs | 6 | Tabs (18), Switch (52), Segmented control (62), and form interaction details |
| Interface Details | 6 | Lightbox (10), quiet scrollbars, media gestures, and micro-interaction polish |

</details>

---

## Quick Start

<!-- pds:source -->
Use the source ZIP above or clone the repository. macOS and Windows use the same source tree. Extract it and open a terminal in the directory containing `AGENTS.md`.

The `init` command below builds your project locally. The source archive includes compiled components. To rebuild those first, run `python3 -B 个人设计系统/build.py` on macOS or `py -3 -B 个人设计系统/build.py` on Windows.
<!-- /pds:source -->

Keep `.agents` and `.workbuddy` when extracting. Setup uses only Python 3.10+ and its standard library. The generated frontend runs without Python or the original repository.

### Start with an AI agent

In Claude Code, Cursor or another agent, point to [AGENTS.md](AGENTS.md). Tools with skill support can also use [Agent Skill](.agents/skills/personal-frontend/SKILL.md) or [WorkBuddy Skill](.workbuddy/skills/personal-frontend/SKILL.md).

> Read AGENTS.md. Run `pds.py brief` for `<task>`. Copy selected components with `init` and use the new project’s copy. Verify with `check` and `PersonalDesign.checkGeometry()` after moving the source folder away.

### Set up a project in the terminal

Run the commands for your system from the library root. `init` creates a sibling directory named `my-project`. If it already exists, replace both occurrences of `../my-project` with the same new path. The commands switch into the project, generate its reference page and check the local files.

<!-- pds:Mac -->
#### macOS Terminal

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "sidebar, search and bulk selection" --compact
python3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project \
  --id my-project --purpose "Organize documents in bulk" \
  --materials page-layouts,button,field,table,effect-53 &&
cd ../my-project &&
python3 -B .agents/skills/personal-frontend/scripts/pds.py preview &&
python3 -B .agents/skills/personal-frontend/scripts/pds.py check
```

To view your project reference, run `python3 -m http.server 8000 --bind 127.0.0.1` in the new project and open `localhost:8000/design/reference.html`. Stop the server with Ctrl+C.
<!-- /pds:Mac -->

<!-- pds:Windows -->
#### Windows PowerShell

```powershell
py -3 -B .agents/skills/personal-frontend/scripts/pds.py brief "sidebar, search and bulk selection" --compact
py -3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project `
  --id my-project --purpose "Organize documents in bulk" `
  --materials page-layouts,button,field,table,effect-53
if ($LASTEXITCODE -eq 0) {
    Set-Location -LiteralPath ../my-project -ErrorAction Stop
    py -3 -B .agents/skills/personal-frontend/scripts/pds.py preview
    py -3 -B .agents/skills/personal-frontend/scripts/pds.py check
}
```

To view your project reference, run `py -3 -m http.server 8000 --bind 127.0.0.1` in the new project and open `localhost:8000/design/reference.html`. Stop the server with Ctrl+C.
<!-- /pds:Windows -->

`design/project.json` pins the copy in `system/`. Clay is the default. Use `--theme neutral` for gray or `--density compact` for 36px controls. Run `build` in the project after editing its configuration.

- Repeat `--action select` or `--exclude export` with `brief`, `search` and `init`. Review with `describe --summary field table toast`. An explicit `init --materials` list takes priority.
- Run `example` in the library to list optional examples. `example reorder ../radio` creates an offline show planner. Other examples cover approvals, inventory and proofreading. `init` skips them.
- Try `describe search --example` and `render search --props '{}'`. Plain fields use `input`. Other built-ins include `textarea`, `radio`, `slider`, `progress`, `empty`, `breadcrumb` and `pagination`. Run `describe select dropdown --example` for a single choice and an action menu, in that order.
- Add only `design/` to an existing app with `init ../app --mode runtime --id app --purpose "Orders" --materials button,select`. Use `--project ../app` with `build`, `render` and `check` in a compatible library.
- Run `status --project ../my-project` before `add ../my-project --materials skeleton,autocomplete` or `remove ../my-project --materials skeleton`. Shared dependencies stay installed.
- Preview `upgrade ../my-project`, then add `--apply`. Conflicts stop the update. Runtime lock v2 checks same-version dependencies. Restore a missing `design/pds.lock.json` from history. For a full copy with a missing lock or retired paths, use `--from trusted-old-library` to run its CLI.
- `brief` targets 6 KiB in UTF-8, omitting generic parameters first. Follow `business` and prioritize `retest`. Skip known rules with `--known-rules <rulesId>`. For motion contracts see `portable` in `describe ID --example`. On `stale: true`, follow `rebuild` before copying. Errors use JSON on stderr. Exit 1 means failure, 2 means invalid arguments.

### Minimal HTML Starter

Save as `index.html` at the project root. Set `data-pds-project` to your ID and visit `localhost:8000`. Call `mount(view)` after insertion and `destroy(view)` before removal. For a runtime page that opens from disk, `inline --project ../app --entry pages/index.html` prints HTML with asset paths relative to the chosen page.

```html
<!doctype html>
<html lang="en">
<meta charset="utf-8">
<link rel="stylesheet" href="./design/index.css">
<title>Project Library</title>
<body class="pds" data-pds-project="my-project">
  <div data-pds-theme-picker></div>
  <main class="pds-page"><h1>Project Library</h1></main>
  <script type="module">
    import { mount } from "./design/index.js";
    mount(document);
  </script>
</body>
</html>
```

<!-- pds:source -->
### Local Interactive Workbench

Launch the offline preview from the repository root. Compare effects or try pages in the measured Mac browser viewport, split view or simulated external displays.

- macOS: run [Launch Preview (`打开动效预览.command`)](打开动效预览.command) (stop with [Stop Preview](关闭设计服务.command))
- Windows: run [Launch Preview (`打开动效预览.cmd`)](打开动效预览.cmd) (stop with [Stop Preview](关闭设计服务.cmd))
<!-- /pds:source -->

---

## Verification

`pds.py check` checks local references and scope. Missing dependencies and remote static assets fail. Navigation and API requests are allowed by default. Use `check --profile offline` for offline delivery. For framework projects, build first, then run `check --profile host --entry dist/index.html --web-root dist`. Repeat `--entry` for additional pages. Verify routes, dependencies and mounts listed in `deferred`.

- **Static checks**  `ran` lists cases evaluated in this run. `pageReview` lists pages with changed scripts or styles. Full copies reuse unchanged static results and retain warnings. Use `--full` if the scope is still unclear after reviewing those pages. Runtime copies always run a full check. Findings in `warnings` and suggestions in `motion` are advisory.
- **Browser measurements**  Run `PersonalDesign.checkGeometry()` in both themes initially. Follow `remaining` for changes, e.g. `PersonalDesign.checkGeometry(document, ["U33"])` for switches. If the target is missing, trigger the state and retry once motion settles. See [inspector setup](个人设计系统/材料采用.md#复查).
- **Interactions**  Follow `remaining` for the current changes. `manual` retains applicable actions. For unchanged cases, test only those without a valid observation. For example, retry a failed copy and verify the clipboard contents and feedback.

Full copies support `preview`. Deployments can omit `design/preview/` and `design/reference.html`. Production runs independently of the inspector and source library.

---

## Documentation Map

| Document | Purpose |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Primary agent entrypoint and cross-task non-negotiable rules (ZH) |
| [Design Handbook](个人设计系统/手册.md) | Design rationale, layout trade-offs, color logic, and anti-patterns (ZH) |
| [Material Contracts](个人设计系统/材料采用.md) | Shared integration protocol (ZH). Use `describe ID` for each pattern. |
| [Rules & Lessons](个人设计系统/经验与纠错.md) | Generated examples, checks and verification steps (ZH) |
| [LICENSE](LICENSE) | MIT License |

<!-- pds:source -->
> See the [Maintenance Guide (ZH)](工具/维护.md) for library development.
<!-- /pds:source -->
