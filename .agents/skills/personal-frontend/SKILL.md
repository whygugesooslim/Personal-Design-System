---
name: personal-frontend
description: 按作者的个人前端审美设计或修改页面，在当前副本中查材料、取用实现并复查。
---

在根目录运行 `python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "本次任务"`，Windows 用 `py -3`。`brief`、`search`、`init` 可重复传 `--action select` 和 `--exclude 导出`。用 `describe --summary field table toast` 核实，`describe select --example` 查示例。`--compact` 只去掉 JSON 排版，`--known-rules <rulesId>` 跳过已读规则。

交付前用 `check`，框架项目构建后用 `check --profile host --entry dist/index.html --web-root dist`。按 `remaining` 复查，实测 `manual` 和 `deferred` 中未验证的操作与依赖。静态结果可复用，范围不明才用 `--full`。

维护或无法运行时读 [AGENTS.md](../../../AGENTS.md)。
