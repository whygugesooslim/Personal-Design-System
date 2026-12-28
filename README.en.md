# Personal Design System · 1.1.1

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

The library records design decisions and turns past mistakes into numbered checks. Layout follows the task. The reader limits line length, the work order table aligns fields, and the gallery adapts its columns to the available width.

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
| **Rules & Lessons** | By task | `brief "maintenance tickets"` returns task priorities in `workflows` and layout ideas in `pages`. Choose your own composition. Use `brief U33` for switch checks. |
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

<!-- pds:source -->
Components are prebuilt. To rebuild from source, run `python3 -B 个人设计系统/build.py` on macOS or `py -3 -B 个人设计系统/build.py` on Windows.
<!-- /pds:source -->

Keep `.agents` and `.workbuddy` when extracting. Setup needs only Python 3.10+ and its standard library. Pages run without Python or the library.

### Start with an AI agent

Point your agent to [AGENTS.md](AGENTS.md), [Agent Skill](.agents/skills/personal-frontend/SKILL.md) or [WorkBuddy Skill](.workbuddy/skills/personal-frontend/SKILL.md).

> Read AGENTS.md and run `pds.py brief "task"`. Use `init` for new projects and `inspect` for existing copies. Implement `business` requirements, prioritize `retest` cases and run `check` before delivery.

### Set up a project in the terminal

Start at the library root beside `AGENTS.md`. The example creates and enters a full copy at `../my-project`. If it exists, change both paths to the same new location.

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

Run `python3 -m http.server 8000 --bind 127.0.0.1` in the project. Open `localhost:8000/design/reference.html`. Press Ctrl+C to stop.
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

Run `py -3 -m http.server 8000 --bind 127.0.0.1` in the project. Open `localhost:8000/design/reference.html`. Press Ctrl+C to stop.
<!-- /pds:Windows -->

**You are now in the full project.** `preview` generates CSS and JS entry files and a reference page. You create the app pages. The first `check` reports an empty `businessPages` list. After adding the HTML below, rerun `check` and look for `index.html` in that list. Examples below omit the Python command and `pds.py` path.

#### In the full project

- Use `inspect` for scope and entry points. `design/project.json` pins the version in `system/`. Run `build` after configuration changes. Use `preview` to generate the reference page.
- Try `describe search --example` and `render search --props '{}'`. Use `input` for plain fields. Other controls include `textarea`, `radio`, `slider`, `progress`, `empty`, `breadcrumb` and `pagination`. Compare a single select and an action menu with `describe select dropdown --example`.

#### Back at the library root

Open another terminal at the library root. Use its script and resolve the following paths from there.

- Run `status --project ../my-project`. Review local edits or name collisions in `changedFiles`, then follow `next` to restore `missingFiles`. For compatible projects use `add ../my-project --materials skeleton,autocomplete` or `remove ../my-project --materials skeleton`. Shared dependencies stay installed.
- Run `upgrade ../my-project` from the target library for a dry run. Review additions, replacements and removals, then append `--apply`. Any `conflicts` block the entire update. For a full copy missing its lock across builds or containing retired paths, add `--from trusted-old-library` to run the old CLI for comparison.
- To add only `design/` to an existing app, run `init ../app --mode runtime --id app --purpose "Orders" --materials button,select`. Run `inspect`, `build`, `render` and `check` with `--project ../app` from a compatible library. Runtime lock v2 compares dependencies used within the same version. Restore a missing `design/pds.lock.json` from project history.
- `inline --project ../app --entry pages/index.html` prints a standalone runtime page. `--entry` specifies where you plan to save it. The command writes no files.
- `example` lists optional demos. `example reorder ../radio` creates an offline show planner. Other demos cover approvals, inventory and proofreading. `init` skips them.

#### Choosing materials

`init` defaults to Clay. Use `--theme neutral` for gray or `--density compact` for 36px controls. Repeat `--action select` or `--exclude export` with `brief`, `search` and `init`. An explicit `--materials` list takes priority. Try `describe --summary field table toast` or see `portable` in `describe ID --example` for motion contracts.

`brief` targets 6 KiB and prioritizes custom rules. Skip known rules with `--known-rules <rulesId>`. On `stale: true`, queries use the latest source. Follow `rebuild` before copying. Errors use JSON on stderr. Exit 1 means failure, 2 means invalid arguments.

### Minimal HTML Starter

Save as `index.html` in the full project root. Set `data-pds-project` to your ID and visit `localhost:8000` with the server running. Call `mount(view)` after insertion and `destroy(view)` before removal.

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

`check` verifies local references and scope. Missing dependencies and remote static assets fail. Navigation and API requests are allowed by default. For frameworks, build first and run `check --profile host --entry dist/index.html --web-root dist`. Verify routes, dependencies and mounts in `deferred`.

Use `check --profile offline` for offline projects. For standalone files without project configuration, run `check --project ../delivery --profile offline --entry index.html` from the library root. This read-only check covers the specified pages and local dependencies. Repeat `--entry` for paths relative to the delivery folder. Open each file offline to test loading and interactions.

- **Static checks**  `ran` lists cases evaluated in this run. `pageReview` lists pages with changed scripts or styles. Full copies reuse unchanged static results and retain warnings. Use `--full` if the scope is still unclear after reviewing those pages. Runtime copies always run a full check. Findings in `warnings` and suggestions in `motion` are advisory.
- **Browser measurements**  Run `PersonalDesign.checkGeometry()` in both themes initially. Follow `remaining` for changes, e.g. `PersonalDesign.checkGeometry(document, ["U33"])` for switches. If the target is missing, trigger the state and retry once motion settles. See [inspector setup](个人设计系统/材料采用.md#复查).
- **Interactions**  Follow `remaining` for the current changes. `manual` retains applicable actions. For unchanged cases, test only those without a valid observation. For example, retry a failed copy and verify the clipboard contents and feedback.

Deployments can omit `design/preview/` and `design/reference.html`. Production runs independently of the inspector and library.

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
