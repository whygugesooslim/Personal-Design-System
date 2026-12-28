# {id}

{purpose}

<!-- 在此记录业务约束、设计取舍和例外。 -->

项目可独立离线运行。修改设计前先读 `design/project.json`，优先用本地工具包。

本地缺少工具时，将 `https://github.com/whygugesooslim/Personal-Design-System/releases/tag/v<版本>` 中的 `<版本>` 换成 `baseline.version`，下载对应的工具包到独立的本地缓存。运行工具包的 `status`，确认 `version` 和 `revision` 都与 `baseline` 一致后再使用。该版本尚未发布时，请使用原工具包，不自动换版。

用库内 `pds.py brief --project 项目目录` 查看规则。修改材料或参数后运行 `build --project 项目目录`，交付前运行 `check --project 项目目录`。
