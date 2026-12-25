---
name: personal-frontend
description: 按作者的个人前端审美设计或修改页面，在当前副本中查材料、取用实现并复查。
---

从当前库或项目根运行 `python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "本次任务"`，Windows 用 `py -3`。按需 `describe ID --example`。可加 `--compact`，已读同版规则时给 `brief` 传 `--known-rules <rulesId>`。

交付前用 `check`，框架项目构建后用 `check --profile host --entry dist/index.html --web-root dist`，核实 `deferred`。首次检查全部适用项。以后只复测 `ran` 和直接影响处，保留未解决的警告，无变化不重跑。只有影响范围无法判断时才用 `--full`。

不能执行命令时读 [AGENTS.md](../../../AGENTS.md)。维护原库也从该页进入。
