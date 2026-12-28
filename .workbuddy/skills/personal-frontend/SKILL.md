---
name: personal-frontend
description: 按作者的个人审美设计或修改前端，从指定版本的设计库选取材料、接入项目并复查交互。
---

先读库内 [AGENTS.md](../../../AGENTS.md)。在库根运行 `python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表"`，Windows 用 `py -3` 代替 `python3`。WorkBuddy 转调同一脚本。源码首次使用见[快速开始](../../../README.md#快速开始)。

已有项目先读 `DESIGN.md` 和 `design/project.json`，在本地库用 `status --project ../app` 查差异。`inspect`、`brief`、`search`、`describe` 和 `check` 加 `--project ../app` 可跨版本只读使用。来源不同时会提示，建议来自当前库，静态检查按项目记录核对磁盘文件。

新项目用 `init ../app --id app --materials table,select,field`。同一版本能复现五个登记文件即可用 `render --project ../app` 和 `inline`，无需升级。改 `materials` 后用原库运行 `build --project ../app`。缺少原库时[从 GitHub 取指定版](../../../README.md#找回指定版本)，核对版本和指纹。换版先在目标库预演 `upgrade --project ../app`，核对后加 `--apply`。

交付前运行 `check --project ../app`。框架构建后加 `--profile host --entry dist/index.html --web-root dist`，独立离线页加 `--profile offline --entry index.html`。按[复查](../../../个人设计系统/材料采用.md#复查)实测布局、`manual` 和 `deferred` 中未验证的内容。
