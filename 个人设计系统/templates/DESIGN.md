# {id}

{purpose}

<!-- 在此记录业务约束、设计取舍和例外。 -->

项目可离线运行。先读 `design/project.json`。可跨版本用本地库的 `brief --project 项目目录` 查建议，交付前用 `check --project 项目目录` 核对实际文件。来源不同时会提示。

原样复现或改配置后重建时，使用版本与 `baseline.version` 一致、构建指纹与 `baseline.revision` 一致的库运行 `build --project 项目目录`。

缺少原库时，将 `https://github.com/whygugesooslim/Personal-Design-System/releases/tag/v<版本>` 中的 `<版本>` 换成 `baseline.version`。下载并解压工具包后，核对 `个人设计系统/dist/release.json` 中的 `version` 和 `revision` 是否与项目记录一致。

用 `status --project 项目目录` 查差异。同版本可复现五个登记文件时无需升级。换版用 `upgrade --project 项目目录` 预演，确认后加 `--apply`。
