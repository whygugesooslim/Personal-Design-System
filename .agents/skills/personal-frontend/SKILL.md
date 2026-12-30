---
name: personal-frontend
description: 用同调 Common Tone 设计或修改中文桌面应用，按需取用经验、控件与动效。
---

在库根按 [AGENTS.md](../../../AGENTS.md) 的命令前缀运行。

- 自由构图时，主作者先用 `brief --compose`，再用 `brief --commission` 组装一份委托。受托作者直接实现，不再委派。方向已定、局部修改或简单任务用 `brief --list 组名` 或 `brief --pick 标识`。
- 已有项目加 `--project ../app`。`inspect` 查共用入口与调用处。缺少控件时用 `describe select --example` 查契约，再从[原构建](../../../个人设计系统/材料采用.md#找回原构建)运行 `build --project ../app --add select`。
- 实现可查 `brief --list 工程`。首次用 `init ../app --id app --materials semantic-tokens`，可用逗号追加控件。按 `scope` 设置项目根，按 `entry` 加载文件。插入后 `mount(root)`，移除前 `destroy(root)`。
- 主作者自改复看后，按 `review` 另请独立助手凭原图和中性需求读图、指出下一步。自己核实并实测。工具包不会自动委派。
- `check --project ../app` 核对入口，整页加 `--page`。框架成品加 `--profile host --entry dist/index.html --web-root dist`，离线页加 `--profile offline --entry index.html` 并双击实测。首次实测适用项，后续按 `manual`、`deferred` 补查遗漏和改动处。
