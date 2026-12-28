# Personal Design System · 2.0.1

<!-- pds:source -->
**[Live preview ↗](https://whygugesooslim.github.io/Personal-Design-System/)** · **[Download cross-platform toolkit 2.0.1 (prebuilt)](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v2.0.1/Personal-Design-System-2.0.1.zip)** · [Quick start](#quick-start) · [Source ZIP (main, build required)](https://github.com/whygugesooslim/Personal-Design-System/archive/refs/heads/main.zip)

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
  A["Task keyword or case ID"] --> B["pds.py brief<br/>Rules · Materials · Review priorities"]
  B --> C["pds.py init<br/>Generate files for selected materials"]
  C --> D["pds.py render / build<br/>Render controls and apply project settings"]
  D --> E["pds.py check + checkGeometry()<br/>Static checks and browser measurements"]
  E --> F["Independent frontend"]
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

**You can query and check projects in the 2.0 format across versions without upgrading them.** Before generating files or code with `build`, `render --project` or `inline`, verify the library build as described in [Existing projects](#existing-projects).

**2.0.0 introduced breaking changes.** Tools run in the library. Applications keep the selected runtime files, configuration, types and license. Earlier projects can stay as delivered. Reintegrate them individually as needed, preserving design decisions and application code. Older libraries are available in GitHub history. Migration is manual.

### Prepare the library

Use Python 3.10 or later. An existing build or the cross-platform `Personal-Design-System-2.0.1.zip` toolkit needs only the standard library. Keep `.agents` and `.workbuddy` when extracting and enter `Personal-Design-System/`. The toolkit includes the compiled library and omits source build tools. The browser runs the application without Python.

<!-- pds:source -->
**For a GitHub source checkout**, install the development dependencies and build the library and previews at the repository root. A separate Python environment is recommended. On Windows replace `python3` with `py -3`.

```sh
python3 -m pip install -r 工具/requirements-dev.txt
python3 -B 工具/check_docs.py --rebuild
```

The repository omits `个人设计系统/dist/` and the two generated previews. Repeat the second command if the build is missing or stale. The five standalone HTML samples open directly.
<!-- /pds:source -->

### Start with an AI agent

Point your agent to [AGENTS.md](AGENTS.md), the [Agent Skill](.agents/skills/personal-frontend/SKILL.md) or the [WorkBuddy Skill](.workbuddy/skills/personal-frontend/SKILL.md). WorkBuddy delegates to the same CLI under `.agents`. An example request follows.

> Design a maintenance ticket list with a single-select filter and bulk assignment. Read DESIGN.md and design/project.json, then look up controls locally. Choose columns and actions for the workflow. Test filtering, submission and focus on return.

### Select materials for a new project

Run these commands at the **library root**. The example application lives in `../my-project`. `brief` looks up keywords or case IDs. `init` uses the explicit `--materials` list and its dependencies. `--purpose` is optional. Clay is the default. Use `--theme neutral` for gray or `--density compact` for 36px controls.

<!-- pds:Mac -->
#### macOS and Linux

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表" --compact
python3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project --id my-project --materials page-layouts,table,select,field,selection --purpose "Filter work orders"
python3 -B .agents/skills/personal-frontend/scripts/pds.py inspect --project ../my-project
```
<!-- /pds:Mac -->

<!-- pds:Windows -->
#### Windows PowerShell

```powershell
py -3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表" --compact
py -3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project --id my-project --materials page-layouts,table,select,field,selection --purpose "Filter work orders"
py -3 -B .agents/skills/personal-frontend/scripts/pds.py inspect --project ../my-project
```
<!-- /pds:Windows -->

`design/` contains just `project.json`, `index.js`, `index.css`, `index.d.ts`, `icons.svg` and `LICENSE`. The CLI creates a root `DESIGN.md` only if missing. Write your own app pages. Tools, previews and source builds stay in the library. Commands below omit the Python and `pds.py` prefix.

### Existing projects

Read `DESIGN.md` and `design/project.json`. Across versions, `inspect`, `brief`, `search`, `describe` and `check` remain read-only and report both sources if they differ. Advice comes from the current library. `check` verifies files on disk against the project’s `files` hashes and checks pages and references. With the original build it also detects config changes pending a rebuild.

| Task | Library command |
| --- | --- |
| Find scope and entry points | `inspect --project ../my-project` |
| Look up switch sizing or export conditions | `brief U33 --project ../my-project`, `search "导出" --project ../my-project` |
| Compare a select and an action menu, then inspect parameters | `describe select dropdown --summary --project ../my-project`, `describe select --example --project ../my-project` |
| Render a white search field | `render --project ../my-project search --props '{}'` |
| Change materials, theme, density or tokens | Edit the config and run `build --project ../my-project` with the original build |
| Embed the runtime for offline use | `inline --project ../my-project --entry pages/index.html` with a project-relative path |

In `status --project ../my-project`, `sameSource` means both version and revision match. If another revision of the same version reproduces all five recorded files from the current config, `needsUpgrade` is `false`. That revision supports `render` and `inline` but can only restore missing files with `build`. A mismatch cannot establish the origin of an edited config.

To upgrade, preview `upgrade --project ../my-project` in the target library. Review differences and preserve local edits before adding `--apply`. Ordinary commands preserve `baseline`. To adopt updates in existing standalone pages, regenerate and recheck their embedded code.

### Retrieve a pinned version

For exact reproduction or configuration changes, look for the original build locally first. To fetch a published toolkit with GitHub CLI, replace `X.Y.Z` with `baseline.version`. Start at the project root, use a fresh destination and stop on failure. On Windows replace `python3` with `py -3`.

```sh
gh release download vX.Y.Z --repo whygugesooslim/Personal-Design-System --pattern Personal-Design-System-X.Y.Z.zip --dir ../pds-X.Y.Z
python3 -m zipfile -e ../pds-X.Y.Z/Personal-Design-System-X.Y.Z.zip ../pds-X.Y.Z
python3 -B ../pds-X.Y.Z/Personal-Design-System/.agents/skills/personal-frontend/scripts/pds.py status --project .
```

If only the tag exists, fetch it from the project root into a fresh directory and follow its README.

```sh
gh repo clone whygugesooslim/Personal-Design-System ../pds-src-X.Y.Z -- --branch vX.Y.Z --depth 1
git -C ../pds-src-X.Y.Z checkout --detach refs/tags/vX.Y.Z
```

<!-- pds:source -->
For this layout, start at the original project root. Replace `my-project` with its directory name.

```sh
cd ../pds-src-X.Y.Z
python3 -m pip install -r 工具/requirements-dev.txt
python3 -B 工具/check_docs.py --rebuild
python3 -B .agents/skills/personal-frontend/scripts/pds.py status --project ../my-project
```
<!-- /pds:source -->

Compare `version` and `revision` in `个人设计系统/dist/release.json` with the project’s `baseline`. Both must match to identify the original build. Never substitute `main` or `latest`. Projects run offline without automatic upgrades.

### Minimal HTML Starter

Save this page as `../my-project/index.html`. Match `data-pds-project` to the project ID. At the library root run `python3 -m http.server 8000 --bind 127.0.0.1 --directory ../my-project` and open `127.0.0.1:8000`. Call `mount(view)` after inserting a view and `destroy(view)` before removing it.

```html
<!doctype html>
<html lang="en">
<meta charset="utf-8">
<link rel="stylesheet" href="./design/index.css">
<title>Work orders</title>
<body class="pds" data-pds-project="my-project">
  <div data-pds-theme-picker></div>
  <main class="pds-page"><h1>Work orders</h1></main>
  <script type="module">
    import { mount } from "./design/index.js";
    mount(document);
  </script>
</body>
</html>
```

TypeScript declarations ship in `design/index.d.ts`. See [React and Vue integration](个人设计系统/材料采用.md#挂载与退出) for mounting and cleanup. Use `example` to list sample workflows or `example reorder ../radio` to generate a standalone show planner.

<!-- pds:source -->
### Local Interactive Workbench

After rebuilding the source checkout, launch the offline preview from the repository root. Compare effects or try pages in the measured Mac browser viewport, split view or simulated external displays.

- macOS: run [Launch Preview (`打开动效预览.command`)](打开动效预览.command) (stop with [Stop Preview](关闭设计服务.command))
- Windows: run [Launch Preview (`打开动效预览.cmd`)](打开动效预览.cmd) (stop with [Stop Preview](关闭设计服务.cmd))
<!-- /pds:source -->

---

## Verification

At the library root, select a check for the delivery. Repeat `--entry` for additional project-relative paths.

- For a regular page, run `check --project ../my-project --entry index.html` to check local references and scope.
- After a framework build, use `check --project ../my-project --profile host --entry dist/index.html --web-root dist`. Review `staticCoverage` and `deferred` and verify dynamic routes, styles and mounts in the browser.
- For offline delivery, run `check --project ../delivery --profile offline --entry index.html`. This also checks standalone pages and local dependencies without a project configuration. Open each file offline and test it.

`ran` lists only this run's static checks. Case findings in `warnings` are advisory. [Install the development inspector](个人设计系统/材料采用.md#复查) and run `PersonalDesign.checkGeometry()` once the layout settles in each theme. For subsequent changes, follow `remaining` and test outstanding actions in `manual`. For example, retry a failed copy and verify both the clipboard contents and feedback. Production pages run independently.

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
