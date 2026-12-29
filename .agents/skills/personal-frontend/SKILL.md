---
name: personal-frontend
description: 用同调 Common Tone 设计或修改中文桌面应用，按需取用设计经验、控件与动效，沿用项目基准。
---

先读库根 [AGENTS.md](../../../AGENTS.md)，两端共用其中的命令前缀。在库根按当前任务取用即可。

- 整页先构思，再用 `brief --list` 看情境，按需用 `brief --pick 标识`。已知用途可直达。保留 `brief "工单列表"`、`search`、`brief U33` 等原查询。
- 已有项目加 `--project ../app`。`inspect` 查共用入口和调用处。新增控件先用 `describe select --example` 查契约与复查项，再从[原构建](../../../个人设计系统/材料采用.md#找回原构建)运行 `build --project ../app --add select`。
- 首次采用时用 `init ../app --id app --materials table,field`，按返回的 `scope`、`entry` [接入项目](../../../个人设计系统/材料采用.md)。动态插入后 `mount(root)`，移除前 `destroy(root)`。
- 整页自改复看后按根指引请独立助手看同稿一次。`review` 可查宿主的转交方法，工具包不会自动委派。
- `check --project ../app` 核对实际入口，整页加 `--page`。框架成品加 `--profile host --entry dist/index.html --web-root dist`，离线页加 `--profile offline --entry index.html` 并双击实测。[首次实测适用项](../../../个人设计系统/材料采用.md#复查)，后续按 `manual`、`deferred` 补查遗漏和改动处。
