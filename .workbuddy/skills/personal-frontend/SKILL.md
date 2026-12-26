---
name: personal-frontend
description: 按作者的个人前端审美设计或修改页面，在当前副本中查材料、取用实现并复查。
---

从当前库或项目根运行 `python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "本次任务"`，Windows 用 `py -3`。将 `brief` 和任务换成 `describe select --example` 可查单选下拉用法。`--compact` 只去掉 JSON 排版。读过同版规则后可传 `--known-rules <rulesId>` 跳过重复规则。

交付前用 `check`，框架项目构建后用 `check --profile host --entry dist/index.html --web-root dist`，核实 `deferred` 中待确认的依赖。首次检查全部适用项。以后只复测 `ran` 列出的案例和直接受影响处。保留未解决的警告，范围不明才用 `--full`。

不能执行命令时读 [AGENTS.md](../../../AGENTS.md)。维护原库也从该页进入。
