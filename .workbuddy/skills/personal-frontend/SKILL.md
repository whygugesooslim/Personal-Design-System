---
name: personal-frontend
description: 按作者的个人前端审美设计或修改页面，在当前副本中查材料、取用实现并复查。
---

根目录运行 `python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "任务"`，Windows 用 `py -3`。新项目取用先运行 `init`，已有副本用 `inspect`。仅参考的离线页在库中用 `check --project 交付目录 --profile offline --entry index.html`。

`brief`、`search`、`init` 可重复传 `--action select`、`--exclude 导出`。`describe --summary` 批查，`describe select --example` 查示例。`--known-rules <rulesId>` 跳过已读规则。

交付前用 `check`，框架构建后加 `--profile host --entry dist/index.html --web-root dist`。按 `remaining` 复查，实测 `manual` 和 `deferred` 中的未验证项。范围不明才用 `--full`。

维护或无法运行时读 [AGENTS.md](../../../AGENTS.md)。
