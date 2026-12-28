# {id}

{purpose}

<!-- 在此记录业务约束、设计取舍和例外。 -->

项目可独立运行，材料和参数见 `design/project.json`。在设计库根目录运行 `python3 -B .agents/skills/personal-frontend/scripts/pds.py check --project 项目目录` 检查交付。Windows 用 `py -3` 代替 `python3`。

框架构建后给检查命令加 `--profile host --entry dist/index.html --web-root dist`，离线页加 `--profile offline --entry index.html`，路径按实际入口调整。

直接用已有本地库执行，工具自动核对来源。查询和检查可跨来源。修改配置后运行 `build --project 项目目录`，增加单选下拉可加 `--add select`。

只有缺少本地库或生成命令提示来源不符时，才自行查找缓存和源码库的 `output/delivery/`。若仍缺包，用 `baseline.version` 替换 `https://github.com/whygugesooslim/Personal-Design-System/releases/tag/vX.Y.Z` 中的 `X.Y.Z`，下载正式包并独立解压。核对库内 `个人设计系统/dist/release.json` 的版本与业务实现指纹，从匹配 `baseline.version` 和 `baseline.revision` 的库执行。

主动换版前在目标库用 `upgrade --project 项目目录` 预演，保留本地修改。
