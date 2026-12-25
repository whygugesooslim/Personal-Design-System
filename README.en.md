# Personal Design System · 0.15.0

<!-- pds:source -->
**[Live preview ↗](https://whygugesooslim.github.io/Personal-Design-System/)** · [Release 0.15.0](https://github.com/whygugesooslim/Personal-Design-System/releases/tag/v0.15.0) · [Mac ZIP](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v0.15.0/pds-0.15.0-mac.zip) · [Windows ZIP](https://github.com/whygugesooslim/Personal-Design-System/releases/download/v0.15.0/pds-0.15.0-windows.zip)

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
      <sub><strong>Gongwu · Operations Workbench</strong> — 3-column workflow, adaptive columns, 17 motion patterns</sub>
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

Three completely different desktop and widescreen reference apps demonstrate how one cohesive aesthetic adapts across editorial, operational, and catalog workflows.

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

A high-density operations interface for facility teams comparing queues, locating equipment, and advancing tickets side by side. Columns expand automatically from laptop screens to ultrawide displays. Uses **17 motion patterns** in production while keeping hovered, active, and batch-checked rows unmistakably distinct.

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
<!-- /pds:source -->

---

## Core Aesthetic & Engineering Principles

Rather than vague mood boards, this baseline encodes concrete visual and behavioral contracts into both rules and source code:

### Two Restrained Themes: Clay (Default) & Neutral

Every new project starts with the warm **Clay** palette and can switch to crisp **Neutral** via `--theme neutral` or the built-in theme picker while preserving identical contrast hierarchy, typography, and tactile press lighting:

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

- **Unified `42px` control height**: Buttons, search fields, single-line inputs, selects, tabs, and segmented controls all share a `42px` outer height (including border and padding). Compact density scales cleanly by changing a single token (`button-height: 36px`).
- **Concentric continuous corners**: Rectangular controls use continuous curvature (`radius ≈ H × 14 / 48.5`), while inner surfaces deduct equal inset (`3.5px` on segments) so inner and outer corners stay optically parallel. Circular thumbs always pair with capsule tracks.
- **Unambiguous visual states**: Search fields remain pure white across both themes and focus states, bundling icon, clear action, and `Esc` reset. Rows strictly separate `hover` (subtle wash), `soft` (active + side bar), and `checked` (batch selection tint + checkbox).
- **Restrained tactile physics**: Primary and secondary buttons omit harsh outlines, carry soft rest contact shadows, invert lighting with a `1px` inner sink on press, and restore immediately on release or pointer leave. Key motions (`#18` tabs, `#62` segmented bounce, `#47` underline sweep, `#53` drawn checkmark) respect keyboard focus and `prefers-reduced-motion`.
- **Desktop & widescreen first (CJK-ready)**: Built for laptop and ultrawide screens with real Chinese & Latin typography. The `20vw` sidebar resizes seamlessly without visual grab-handles; body text wraps naturally while long sidebar and detail titles stay single-line, truncate cleanly, and scroll on hover or keyboard focus.

---

## What's Inside

| Layer | Inventory | Overview |
| --- | --- | --- |
| **Foundations** | **14 modules** | Semantic tokens & dual themes, page layouts & resizable rail, buttons, inputs & search field, tabs & segments, checkbox, switch, data tables, inline disclosure, overlay panels, context actions, notices, specimen layout, linear icons |
| **Motion Patterns** | **73 patterns** | Shared markup factories and isolated runtime scripts: **32 default candidates**, **19 conditional**, **22 topic-specific** |
| **Rules & Lessons** | By task | Use `brief` for relevant materials or `brief U33` for the switch example and its checks |
| **Reference Pages** | **3 full apps** | Jianye (Reading), Gongwu (Work Orders), and Motion Library — interactive proofs of real-world composition |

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

Python 3.10+ is used only for querying, initializing, compiling, and checking. **Generated projects run with zero Python and zero connection to this library.** Keep the hidden `.agents` and `.workbuddy` folders when cloning or extracting.

### Option 1: Hand Directly to Your AI Agent (Recommended)

In Claude Code, Cursor, or another agent, start with [AGENTS.md](AGENTS.md) and run the commands below from the library root. Tools with skill support can use [Agent Skill](.agents/skills/personal-frontend/SKILL.md) or [WorkBuddy Skill](.workbuddy/skills/personal-frontend/SKILL.md).

**New Project (Migrate the baseline and build)**

> Clone the `Personal-Design-System` repository locally (keeping hidden folders like `.agents`) and read its [AGENTS.md](AGENTS.md) first. Run `pds.py brief` for my requirements to select the applicable rules and materials, then run `pds.py init` to copy the standalone baseline bundle into `<target-directory>` so the project runs independently even after removing the downloaded repo. Build the frontend on top of that local copy, and verify with `pds.py check` and `PersonalDesign.checkGeometry()` before finishing.
>
> My project requirements: `<Describe your app or page here, e.g., a desktop operations console with a resizable sidebar, search filtering, and bulk actions>`

**Existing Project (Adopt the aesthetic rules or merge components)**

> Clone the `Personal-Design-System` repository locally and read [AGENTS.md](AGENTS.md). Run `pds.py brief` to pull the typography, theme, 42px control geometry, and interaction rules for my current project. If reusing the bundled components, run `pds.py init` into a clean directory first and review overlapping files before merging; otherwise apply the rules directly to refactor my existing UI and verify against the checklist.

### Option 2: CLI Query & Standalone Setup

Run `brief` and `init` at the library root, then use the project's local script. Try `brief "tabs and drawer" --compact`. Pass `--known-rules <rulesId>` only after reading that version. Changed rules are returned automatically. `describe` keeps a single top-level `portable` object. Errors go to stderr as JSON with exit code 1 for execution errors or 2 for argument errors.

<!-- pds:Mac -->
#### macOS Terminal

```sh
# 1. At the library root: query rules and matching materials for your task
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "sidebar, button, field, table, effect-53"
python3 -B .agents/skills/personal-frontend/scripts/pds.py describe field --example

# 2. Copy selected materials into a standalone project (Clay default; add --theme neutral for Gray)
python3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project \
  --id my-project \
  --materials page-layouts,button,field,table,effect-53 \
  --purpose "Document triage and bulk archiving"

# 3. Inside the new project: render a white search field, compile assets, generate preview, and check
python3 -B .agents/skills/personal-frontend/scripts/pds.py render field --props '{}'
python3 -B .agents/skills/personal-frontend/scripts/pds.py build
python3 -B .agents/skills/personal-frontend/scripts/pds.py preview
python3 -B .agents/skills/personal-frontend/scripts/pds.py check
```
<!-- /pds:Mac -->

<!-- pds:Windows -->
#### Windows PowerShell

```powershell
# 1. At the library root: query rules and matching materials for your task
py -3 -B .agents/skills/personal-frontend/scripts/pds.py brief "sidebar, button, field, table, effect-53"
py -3 -B .agents/skills/personal-frontend/scripts/pds.py describe field --example

# 2. Copy selected materials into a standalone project (Clay default; add --theme neutral for Gray)
py -3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project `
  --id my-project `
  --materials page-layouts,button,field,table,effect-53 `
  --purpose "Document triage and bulk archiving"

# 3. Inside the new project: render a white search field, compile assets, generate preview, and check
py -3 -B .agents/skills/personal-frontend/scripts/pds.py render field --props '{}'
py -3 -B .agents/skills/personal-frontend/scripts/pds.py build
py -3 -B .agents/skills/personal-frontend/scripts/pds.py preview
py -3 -B .agents/skills/personal-frontend/scripts/pds.py check
```
<!-- /pds:Windows -->

- **Themes & density**: Clay (`clay`) is the default; pass `--theme neutral` for Neutral Gray, and `--density compact` for a tighter `36px` control height.
- **Integrating into existing apps**: Run `init` into an empty directory first, then review overlapping files before merging.
- **Aesthetic-only adoption**: Using React, Vue, or another stack? You can still run `brief` for the design rules, tokens, and checklists without adopting the bundled HTML/JS runtime.

### Minimal HTML Starter

Place this file at your new project root, match `data-pds-project` to your project ID, and serve over local HTTP. Call `destroy(root)` before unmounting dynamic views:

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

Launch the local preview from the repository root to browse the **Design Handbook, Motion Library, Project Reference, and Full-Page Examples** offline. Compare any two effects or try a live page at desktop and widescreen sizes.

- macOS: run [Launch Preview (`打开动效预览.command`)](打开动效预览.command) (stop with [Stop Preview](关闭设计服务.command))
- Windows: run [Launch Preview (`打开动效预览.cmd`)](打开动效预览.cmd) (stop with [Stop Preview](关闭设计服务.cmd))
<!-- /pds:source -->

---

## Verification & Quality Gates

The first `pds.py check` evaluates all applicable cases. Subsequent runs retest affected cases and retain unresolved warnings. Use `check --full` only if the impact is unclear.

The default check verifies local references and scope. Navigation and API requests are allowed. The bundler resolves bare imports. Remote static assets still fail. Use `check --profile offline` for strict offline delivery. For framework projects, build first, then run `check --profile host --entry dist/index.html --web-root dist`. Repeat `--entry` for additional pages. Review the routes, dependencies and runtime mounts listed in `deferred`.

1. Design findings appear in `warnings` with locations and fixes. They leave the exit code unchanged. Use `manual` for interactions that need observation.
2. Run `PersonalDesign.checkGeometry()` in both themes initially. For local edits pass the `ran` IDs, e.g. `PersonalDesign.checkGeometry(document, ["U33"])`. Check visible states and revisit `pending` items after motion settles.
3. `pds.py preview` builds `design/reference.html` from the local copy. Verify affected controls in context.

---

## Documentation Map

| Document | Purpose |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Primary agent entrypoint and cross-task non-negotiable rules (ZH) |
| [Design Handbook](个人设计系统/手册.md) | Design rationale, layout trade-offs, color logic, and anti-patterns (ZH) |
| [Material Contracts](个人设计系统/材料采用.md) | Integration contracts and states for all 14 foundations and 73 patterns (ZH) |
| [Rules & Lessons](个人设计系统/经验与纠错.md) | Generated examples, checks and verification steps (ZH) |
| [LICENSE](LICENSE) | MIT License |

<!-- pds:source -->
> Before modifying shared sources, rebuilding previews, or packaging offline bundles, read the [Maintenance Guide (ZH)](工具/维护.md).
<!-- /pds:source -->
