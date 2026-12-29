---
name: personal-frontend
description: 用同调 Common Tone 设计或修改中文桌面应用，按需取用经验、控件与动效。
---

先读库根 [AGENTS.md](../../../AGENTS.md)，按其中的命令前缀在库根操作。

- 整页先自由构思，再按需用 `brief --list` 选情境，`brief --pick 标识` 读正文。已知用途可直达。
- 已有项目加 `--project ../app`。`inspect` 查共用入口与调用处。缺少控件时用 `describe select --example` 查契约，再从[原构建](../../../个人设计系统/材料采用.md#找回原构建)运行 `build --project ../app --add select`。
- 准备实现时可查 `brief --list 工程`。首次采用时运行 `init ../app --id app --materials table,field`，按 `scope` 设置项目根，按 `entry` 加载文件。插入后 `mount(root)`，移除前 `destroy(root)`。
- 看整页重心，检查首屏、翻页、切换和程序定位后的上下沿。自改复看后请独立助手复核同稿一次。`review` 可查转交方法，工具包不会自动委派。
- `check --project ../app` 核对入口，整页加 `--page`。框架成品加 `--profile host --entry dist/index.html --web-root dist`，离线页加 `--profile offline --entry index.html` 并双击实测。首次实测适用项，后续按 `manual`、`deferred` 补查遗漏和改动处。
