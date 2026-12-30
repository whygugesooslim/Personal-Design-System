---
name: personal-frontend
description: 用同调 Common Tone 设计或修改中文桌面应用，按需取用经验、控件与动效。
---

在库根运行，命令前缀与窗口适配见 [AGENTS.md](../../../AGENTS.md)。

- 自由构图先用 `brief --compose`，再用 `brief --commission` 组装一份委托。受托作者直接实现，不再委派。已有方向、局部或简单任务用 `brief --list 组名` 或 `brief --pick 标识`。
- 已有项目加 `--project ../app`，用 `inspect` 查共用入口与调用。缺控件用 `describe select --example` 查契约，从[原构建](../../../个人设计系统/材料采用.md#找回原构建)运行 `build --project ../app --add select`。
- 工程见 `brief --list 工程`。首次用 `init ../app --id app --materials semantic-tokens`，控件用逗号追加。按 `scope` 设项目根，按 `entry` 加载文件。插入后 `mount(root)`，移除前 `destroy(root)`。
- 主作者自改复看后，按 `review` 另请助手凭原图和中性需求独立读图、指出下一步，自己核实并实测。工具不会自动委派。
- `check --project ../app` 查入口，整页加 `--page`。框架加 `--profile host --entry dist/index.html --web-root dist`，离线页加 `--profile offline --entry index.html` 并双击实测。首次实测适用项，后续按 `manual`、`deferred` 补查遗漏和改动处。
