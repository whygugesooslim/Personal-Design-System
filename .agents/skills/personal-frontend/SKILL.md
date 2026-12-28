---
name: personal-frontend
description: 按作者的个人审美设计或修改前端，从指定版本的设计库选取材料、接入项目并复查交互。
---

先读库内 [AGENTS.md](../../../AGENTS.md)。在库根运行 `python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表"`，Windows 用 `py -3` 代替 `python3`。WorkBuddy 转调同一脚本。源码首次使用见[快速开始](../../../README.md#快速开始)。

已有项目先读项目根的 `DESIGN.md` 和 `design/project.json`。在本地库运行 `status --project ../app`，将 `baseline.version` 和 `baseline.revision` 与库内 `个人设计系统/dist/release.json` 逐项核对。缺少匹配库时可[从 GitHub 取指定版](../../../README.md#找回指定版本) `vX.Y.Z` 到独立缓存，核对指纹。未发布或指纹不符时找原构建，不回退到 main 或 latest。项目运行不依赖联网，不自动换版。

新项目用 `init ../app --id app --materials table,select,field` 显式选材。已有项目用 `inspect --project ../app` 查入口，`brief`、`search`、`describe` 和 `render` 加 `--project ../app`。改 `materials` 后运行 `build --project ../app`。仅在明确换版时从目标库预演 `upgrade --project ../app`，核对后加 `--apply`。

交付前运行 `check --project ../app`。框架构建后加 `--profile host --entry dist/index.html --web-root dist`，独立离线页加 `--profile offline --entry index.html`。按[复查](../../../个人设计系统/材料采用.md#复查)实测布局、`manual` 和 `deferred` 中未验证的内容。
