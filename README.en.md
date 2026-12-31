# Common Tone 同调 · 3.1.0

Common Tone is an open-source design system for desktop web apps in Chinese. Choose design guidance, controls and interactions as needed. The code stays in your project, so the app runs independently.

Give your coding agent the task, source material and local ZIP or folder in your current chat. It reads [AGENTS.md](AGENTS.md) first and uses `brief --compose` for open briefs.

<!-- pds:source -->
[Live examples](https://whygugesooslim.github.io/common-tone-ui/index.en.html) · [Download the toolkit](https://github.com/whygugesooslim/common-tone-ui/releases/download/v3.1.0/Personal-Design-System-3.1.0.zip) · [Quick start](#quick-start) · [Use in a project](#use-common-tone-in-a-project) · [73 interactions](https://whygugesooslim.github.io/common-tone-ui/动效演示台-v1/index.html) · [简体中文](README.md)

[![The reader switches to focus mode and keeps the first line of the paragraph in view.](整页样板/展示/reader.gif)](https://whygugesooslim.github.io/common-tone-ui/整页样板/01_阅读与整理/index.html)
<!-- /pds:source -->

## Quick start

Use **Python 3.10 or later**. Keep the hidden `.agents` and `.workbuddy` folders when unzipping. Run commands from `Personal-Design-System/`. On Windows, substitute `py -3` for `python3`.

<!-- pds:demo -->
The inventory keeps only failed items checked for retry. The interface is in Chinese.

**With a coding agent**

Send this prompt and the toolkit path to an agent with local file access. No plugin or extra API setup is needed.

```text
Use Common Tone to build the offline inventory demo. Keep .agents and .workbuddy when unzipping.
Read AGENTS.md in the toolkit root. Run pds.py example ledger in the toolkit
with a new output folder. Open the resulting index.html in a browser.

Select ZC-205 and ZC-207. Click 确认盘点 (Confirm count), wait for the
microphone to time out, then click 重试失败项 (Retry failed items).
Verify that only ZC-205 was submitted twice. Give me the full path to index.html.
```

**From the terminal**

<!-- pds:source -->
The local toolkit is ready to use. For a checkout or [source ZIP](https://github.com/whygugesooslim/common-tone-ui/archive/refs/heads/main.zip), [build from source](#build-from-source) first.
<!-- /pds:source -->

If `../demo` already exists, choose a new path such as `../demo-2`.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py example ledger ../demo
```

Open `index.html` in the new folder. Of the five items in the list, select the **wireless microphone** (`ZC-205`) and the **projector** (`ZC-207`), then click **确认盘点** (Confirm count).

<!-- pds:source -->
The animation shows the simplified demo on the English homepage. It includes just these two items.

![The projector syncs on the first try. Only the microphone stays checked for a second attempt.](整页样板/展示/ledger.en.gif)
<!-- /pds:source -->

The projector syncs and its checkbox clears. The microphone times out and stays checked, so **重试失败项** (Retry failed items) sends just that one record. Reload the page to start over.

To try another example, replace the last two arguments in the command.

| Example | Replace `ledger ../demo` with |
| --- | --- |
| Contract approvals | `approval ../approval` |
| Proofreading a long document | `proofread ../proofread` |
| Rearranging a broadcast schedule | `reorder ../reorder` |
<!-- /pds:demo -->

<!-- pds:source -->
## A closer look at the examples

In the [reader](https://whygugesooslim.github.io/common-tone-ui/整页样板/01_阅读与整理/index.html#focus), a [segmented control](https://whygugesooslim.github.io/common-tone-ui/动效演示台-v1/index.html?case=62) lets you switch between browsing and focused reading. You’ll find the same control in the [photo gallery](https://whygugesooslim.github.io/common-tone-ui/整页样板/04_摄影作品与图像浏览/index.html#grid) for switching views and in the [bookshop report](https://whygugesooslim.github.io/common-tone-ui/整页样板/05_数据分析与可视化/index.html) for changing the time scale.

Watch the white highlight on the right. It travels a little past the center of the next option before settling under the label.

![A tab indicator glides between labels, a total counts up, and a segmented control changes selection](整页样板/展示/motion.gif)

[Compare all six examples](https://whygugesooslim.github.io/common-tone-ui/动效演示台-v1/comparison.html) · [Edit a poster](https://whygugesooslim.github.io/common-tone-ui/整页样板/06_编辑器与创作工具/index.html) · [Explore the motion library](https://whygugesooslim.github.io/common-tone-ui/动效演示台-v1/index.html)

The toolkit generates the four small demos above. The six full examples live in `整页样板/` in the source repository. Five open offline from their own `index.html` files. The motion library needs the [preview server](#build-from-source).

<details>
<summary>Design notes, widescreen views, and recordings</summary>

### Reader · Jianye 间页

Halfway through an essay, you switch to focus mode. The reading list disappears and the title moves alongside the text. That changes where the lines break, so keeping the same scroll offset could leave you looking at an entirely different passage.

Just before the layout changes, the reader records which paragraph is at the top of the screen and how far you’ve scrolled into it. Once the text reflows, it uses that information to find your place again.

<table>
  <tr>
    <td width="50%" valign="top"><img src="整页样板/01_阅读与整理/查阅.jpg" alt="An essay with its searchable reading list open"><br><b>查阅 · Browse</b><br>Drag the sidebar edge to make room for longer titles.</td>
    <td width="50%" valign="top"><img src="整页样板/01_阅读与整理/专注.jpg" alt="The same essay in focus mode with the title beside the text"><br><b>专注 · Focus</b><br>The title moves alongside the essay as the sidebar closes.</td>
  </tr>
</table>

[Widescreen view](整页样板/01_阅读与整理/宽屏.jpg) · [Design notes in Chinese](整页样板/01_阅读与整理/DESIGN.md)

### Work orders · Gongwu 工务

In the [work order queue](https://whygugesooslim.github.io/common-tone-ui/整页样板/02_维修工单/index.html), two maintenance requests can have the same title. On a wide display, the work order number and location each have a column. When you open the details pane in a narrower window, those fields move under the title so you can still tell the requests apart.

![The work order list with equipment details and a building diagram](整页样板/02_维修工单/桌面.jpg)

Opening a row changes what you see in the details pane. The checkboxes decide what to export. With no selection, the export covers the current results in their sort order.

Watch the underline move from 处理中 (In progress) to 待验收 (Awaiting inspection) as the list switches to the six work orders awaiting inspection.

![The work order list switches from all 32 orders to 10 in progress, then 6 awaiting inspection, and back to all 32.](整页样板/展示/orders.gif)

[Widescreen view](整页样板/02_维修工单/宽屏.jpg) · [Design notes in Chinese](整页样板/02_维修工单/DESIGN.md) · [Watch the recording (WebM)](https://whygugesooslim.github.io/common-tone-ui/整页样板/展示/work-orders.webm)

### Motion library

You can find that moving underline by searching for `切换工单状态` (switch work order status). We’ve indexed the interactions by the tasks they appear in, so you can find a pattern even if you don’t know its name.

<table>
  <tr>
    <td width="50%" valign="top"><img src="整页样板/03_动效素材库/桌面.jpg" alt="Interactive previews organized by category"><br><b>Compare</b><br>Try a few variations side by side.</td>
    <td width="50%" valign="top"><img src="整页样板/03_动效素材库/场景检索.jpg" alt="Search results for the next article link"><br><b>Search</b><br>Try “next article” to find the link underline (47).</td>
  </tr>
</table>

All three patterns from the animation appear on the work order screen. Tabs (18) switch queues and a segmented control (62) sets the row density. We save the animated counter (41) for summary figures. If you’re refining a search, waiting for a number to finish rolling would only slow you down.

[Widescreen view](整页样板/03_动效素材库/宽屏.jpg) · [Design notes in Chinese](整页样板/03_动效素材库/DESIGN.md) · [Watch the recording (WebM)](https://whygugesooslim.github.io/common-tone-ui/整页样板/展示/motion-library.webm)

### Photo gallery · Guangce 光册

In the sixth photograph, a sliver of sunlight runs along the horizon to the foot of a rainbow. The frame is almost four times as wide as it is tall.

![A single photograph from the dunes of Colorado, with a filmstrip and caption](整页样板/04_摄影作品与图像浏览/桌面.jpg)

We wanted you to see that whole stretch of light even in the grid. The photos in each row line up along the top and bottom, leaving the width of each image to follow its original proportions. Open a photograph in the lightbox to zoom in and pan across it.

[Source HTML](整页样板/04_摄影作品与图像浏览/index.html) · [Widescreen grid](整页样板/04_摄影作品与图像浏览/宽屏.jpg) · [Design notes in Chinese](整页样板/04_摄影作品与图像浏览/DESIGN.md)

### Bookshop sales · Kedu 刻度

Set the month to March 2026. The solid line runs through the 31st, while the dashed line for February ends three days earlier. Filling those last three days with zeros would invent a drop in sales that never happened.

![A bookshop sales report with a trend chart and revenue breakdown](整页样板/05_数据分析与可视化/桌面.jpg)

The report uses simulated sales from five stores. Pick a day to see which categories brought in the most revenue, compare in-store sales with online and bulk orders, or export one store’s figures as a CSV.

[Source HTML](整页样板/05_数据分析与可视化/index.html) · [Widescreen view](整页样板/05_数据分析与可视化/宽屏.jpg) · [Design notes in Chinese](整页样板/05_数据分析与可视化/DESIGN.md)

### Poster editor · Dieyin 叠印

A print from Hokusai’s *Thirty-six Views of Mount Fuji* spans the middle of this exhibition poster. Replace it with a taller image and you’ll probably want to reconsider the space between the title, the print, and the dates.

![An exhibition poster on the canvas between the layer list and the properties panel](整页样板/06_编辑器与创作工具/桌面.jpg)

Use the layer list on the left to change the stacking order. The tools on the right follow your selection. The guides, grid, and selection handles stay in the editor when you export the poster as a PNG.

[Source HTML](整页样板/06_编辑器与创作工具/index.html) · [Widescreen view](整页样板/06_编辑器与创作工具/宽屏.jpg) · [Design notes in Chinese](整页样板/06_编辑器与创作工具/DESIGN.md)

</details>
<!-- /pds:source -->

## Use Common Tone in a project

**Design guidance** needs no project setup. Use the catalog, [handbook](个人设计系统/手册.md) or [design notes](个人设计系统/经验与纠错.md).

For an open brief, the agent reads the task and materials, then runs this before deciding on a layout.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief --compose
```

The agent combines its idea and your task in one full-page brief with `brief --commission`. It delegates to a fresh agent if allowed or builds the page itself, then tries the page and enlarges the window to recheck visual hierarchy, the top and bottom edges, and controls before delivery. For a fixed direction, local edit or simple task, go straight to `brief --list` or `brief --pick ID`.

<!-- pds:tutorial -->
Explore layout effects with `brief --list 空间动效`, e.g. `brief --list 对照` (comparison). Use `brief --list 动效` for eight scenarios or `brief --list 浏览图片` for image browsing.

**In existing projects**, read `DESIGN.md` and `design/project.json` if present. Use `inspect --project ../my-project` to find and reuse components, including custom ones.

See [how to add components](个人设计系统/材料采用.md#新项目接入). Search by keyword for controls, layout notes and checks for a work order list.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表" --compact
```

Try `brief U33` for switch sizing or `describe select dropdown --summary` to compare a single-choice field and an action menu.

**For a full page**, view the whole screen at normal size. What stands out? Does anything upset the intended balance? Check both edges on opening, paging and switching views. Keep short results together and let long content scroll.

After revising, the author gives a fresh agent only the screenshot and a neutral task, checks its answer and tries its proposed next step. The toolkit cannot delegate. Note any missing review at handoff.

<details>
<summary>Build a small page from scratch</summary>

This example counts equipment checks with a single button. The command below adds the layout and button files to `../my-project/design/`.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py init ../my-project --id my-project --materials page-layouts,button
```

Save the following as `../my-project/index.html`. The `data-pds-project` attribute must match the project ID you passed to `init`.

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

Start the server and open `http://127.0.0.1:8000`. Each click on **Record a check** adds one to the total. Press Ctrl+C in the terminal when you’re done.

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory ../my-project
```

</details>

<details>
<summary>Add a component or upgrade the toolkit</summary>

To add a dropdown, [check the project build](个人设计系统/材料采用.md#来源与文件核对), then run this from the matching toolkit.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py build --project ../my-project --add select
```

This adds the dropdown to `design/` and keeps existing components. Use `render` for markup. Older builds without `--add` support [manual updates](个人设计系统/材料采用.md#继续开发). Missing the toolkit? [Recover the original build](个人设计系统/材料采用.md#找回原构建).

Projects in the 2.0 format can query and check with a newer toolkit while keeping their build. An upgrade preserves `neutral` as a custom light palette. Saved gray preferences still open in light mode. Preview changes from the new toolkit.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py upgrade --project ../my-project
```

Review the proposed changes and back up any local edits before running the command again with `--apply`.

</details>

<details>
<summary>Check your page and prepare an offline copy</summary>

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py check --project ../my-project --entry index.html
```

`check` lists [browser checks](个人设计系统/材料采用.md#复查) alongside static results. Add `--page` for a full page. Use `review measure` to locate clipping when needed. At half screen width, does Tab show a clear focus indicator on the counter button? Does Enter add one?

If you need a single file that opens offline, `inline` prints an HTML template with the styles and scripts embedded.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py inline --project ../my-project --entry offline.html
```

Save the output as `../my-project/offline.html`. Add your own markup and behavior outside the generated sections. For an English page, set `lang="en"` on the root element. You can later [refresh the generated sections](个人设计系统/材料采用.md#单文件交付) by appending `--apply` to the command.

Check the file, then open it directly in a browser to test it offline.

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py check --project ../my-project --profile offline --entry offline.html
```

For React or Vue, see [mounting and cleanup](个人设计系统/材料采用.md#挂载与退出).

</details>

<details>
<summary>Typography, continuous corners, and color</summary>

**Room to read**

The interface uses 14px type by default. For a page of prose, we choose the type size and line spacing to suit the width of the text column.

On larger screens, [scale a group proportionally](个人设计系统/页面接入与交互.md#项目与布局) to preserve its composition, or reflow the layout to show more rows.

For a detailed table of contents, start at 18% of the window width. The sidebar defaults to a 320px cap, leaving more room for text or tables. Drag the edge to resize a sidebar or drawer. Hover or focus a long title to read it in full.

**The space around a corner**

Buttons, input fields, dropdowns, and segmented controls often sit on the same line. They share a default height of 42px, which you can adjust with `button-height`.

Look closely at the selected segment. The narrow strip of background around the highlight should look as even through the bend as it does along the straight edge. On a 42px control, the highlight sits 3.5px inside the track. We shorten the semi-axes of its corner curve by that same 3.5px.

The outer curve starts with a reference radius of `height × 14 / 48.5`. The shared styles convert that value to the dimensions of a continuous corner. For a switch, the circular thumb and the curved end of the track share a center when the thumb comes to rest.

**Feedback**

Press a button and its label sinks 1px as the shadow moves inside. A standalone link draws an underline from left to right on hover. In dense lists, a change in row color already tells you where the pointer is, so we leave the underline out. Both modes preserve keyboard focus indicators and respect reduced motion settings.

**Clay in light and dark modes**

Light mode pairs dark brown ink with warm white paper. Add `--theme dark` to `init` for ivory text on warm charcoal. Photos keep their original colors. Check that readers can still identify each chart category in both modes.

| Role | Light `clay` (default) | Dark `dark` |
| --- | --- | --- |
| Content surface `paper` | `#fffdf9` | `#24211f` |
| Body text `ink` | `#362a25` | `#f3ece4` |
| Accent and focus `accent` | `#94492e` | `#efa982` |

Define project colors by role in the `palette` field of `design/project.json`. Here’s a palette with a single role for sales. Run `build --project ../my-project` and use `var(--pds-sales)` for both the sales curve and its legend.

```json
{"sales": {"clay": "#853f2c", "dark": "#edb292"}}
```

The default palettes avoid green and greenish grays. We reserve warning colors for errors and actions that call for extra care.

</details>

<details>
<summary>14 foundation modules and 73 interaction patterns</summary>

The foundation modules cover theme settings, page layouts, adjustable sidebars, common controls, tables, overlays, and icons. The motion library includes 32 general patterns, 19 for specific needs, and 22 specialized examples. Use the numbers in parentheses to look up a particular interaction.

| Category | Count | Examples |
| --- | --- | --- |
| Overlays & Containers | 11 | Drawer (01), modal dialog (02), dropdown menu (08), lightbox (10) |
| Layout & Arrangement | 10 | Masonry (15), scroll snap carousel (17), tabs (18), shrinking sticky header (19) |
| Surface & Lighting | 14 | Ambient shadow (24), frosted glass (25), film grain (26), shine sweep (33) |
| Motion & Physics | 16 | Staggered reveal (38), count up (41), scroll progress (45), link underline (47) |
| State & Feedback | 10 | Toggle switch (52), drawn checkmark (53), progress ring (54), copy feedback (60) |
| Controls & Inputs | 6 | Segmented control (62), progress steps (63), autocomplete (64), floating label (65) |
| Interface Details | 6 | Image hover zoom (68), before/after slider (69), pull to refresh (70), sticky action bar (72) |

</details>
<!-- /pds:tutorial -->

[Design handbook](个人设计系统/手册.md) · [Integration guide](个人设计系统/材料采用.md) · [Design notes](个人设计系统/经验与纠错.md) (in Chinese)

<!-- pds:source -->
<a id="build-from-source" name="build-from-source"></a>
<details>
<summary>Build from source</summary>

From the root of a checkout or source archive, install the development dependencies and build the library. For subsequent builds, run the second command.

```sh
python3 -m pip install -r 工具/requirements-dev.txt
python3 -B 工具/check_docs.py --rebuild
```

To preview the motion library locally, start the server on [macOS](打开动效预览.command) or [Windows](打开动效预览.cmd). Use the matching script for [macOS](关闭设计服务.command) or [Windows](关闭设计服务.cmd) to stop it.

[Back to Quick start](#quick-start) · [Maintenance guide](工具/维护.md)

</details>
<!-- /pds:source -->

[AGENTS.md](AGENTS.md) · [Agent skill](.agents/skills/personal-frontend/SKILL.md) · [WorkBuddy skill](.workbuddy/skills/personal-frontend/SKILL.md) · [MIT license](LICENSE)
