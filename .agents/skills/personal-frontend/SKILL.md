---
name: personal-frontend
description: 按作者的个人审美设计或修改前端，从指定版本的设计库选取材料、接入项目并复查交互。
---

先读库内 [AGENTS.md](../../../AGENTS.md)。已有项目再读项目内的 `DESIGN.md` 和 `design/project.json`。整页任务先按用途判断主次或等权，想好阅读顺序、空间分配和画面下沿，再选布局、用 `brief` 查材料。单项控件按需直接查。

下文命令在库根目录运行，统一加前缀 `python3 -B .agents/skills/personal-frontend/scripts/pds.py`。Windows 用 `py -3` 代替 `python3`。WorkBuddy 使用同一入口。

- 新项目按需选材。工单列表需要表格和搜索框时，运行 `init ../app --id app --materials table,field`。
- 沿用 `init` 返回的 `scope` 和 `entry`，需要时用 `inspect --project ../app` 查看。动态插入后调用 `mount(root)`，移除前调用 `destroy(root)`。
- 直接用已有本地库执行，工具自动核对来源。查询和检查可跨来源。只有缺少本地库或生成命令提示来源不符时，才按[找回原构建](../../../个人设计系统/材料采用.md#找回原构建)自行查找指定版本，核对业务实现指纹后从匹配库执行。
- 增加单选下拉用 `build --project ../app --add select`。修改主题后运行 `build --project ../app`。旧工具没有 `--add` 时见[继续开发](../../../个人设计系统/材料采用.md#继续开发)。
- 明确要求升级时，在目标库运行 `upgrade --project ../app`，确认预演结果后加 `--apply`。已有单文件交付页按[单文件交付](../../../个人设计系统/材料采用.md#单文件交付)刷新内嵌内容。

交付前运行 `check --project ../app`。框架构建后加 `--profile host --entry dist/index.html --web-root dist`，独立离线页加 `--profile offline --entry index.html`。按[复查](../../../个人设计系统/材料采用.md#复查)实测 `manual` 和 `deferred` 中的适用项。整页看完整画面，核对阅读顺序和下沿，单项改动只看受影响处。
