# {id}

{purpose}

<!-- 在此记录业务约束、设计取舍和例外。 -->

先看 `design/project.json` 的材料、模式与项目色板。同一用途、相同条件沿用实际共用组件，包括自创组件。顺着已有列表、入口、导出或具名模板找定义和调用处。新增可复用组件共用同一份实现，无需另行登记。

项目可独立运行。在设计库根目录运行 `python3 -B .agents/skills/personal-frontend/scripts/pds.py check --project 项目目录` 检查交付。Windows 用 `py -3` 代替 `python3`。

整页按库根 `AGENTS.md` 构思和看稿，检查时加 `--page`。看完整视口中的主体或等权关系，首屏、翻页、切换和程序定位后要看全一组内容与必要操作。局部修改只复查受影响处。框架构建后加 `--profile host --entry dist/index.html --web-root dist`，离线页加 `--profile offline --entry index.html`，路径按实际入口调整。

已有本地库可用 `inspect --project 项目目录` 查共用入口，用 `brief --list --project 项目目录` 选取经验。工具自动核对来源。查询和检查可跨来源。修改配置后运行 `build --project 项目目录`，增加单选下拉可加 `--add select`。

缺少本地库或生成命令提示来源不符时，查找随附工具包、缓存和源码库的 `output/delivery/`。已发布的版本也可以用 `baseline.version` 替换 `https://github.com/whygugesooslim/Personal-Design-System/releases/tag/vX.Y.Z` 中的 `X.Y.Z`，下载正式包并独立解压。核对库内 `个人设计系统/dist/release.json` 的版本与业务实现指纹，从匹配 `baseline.version` 和 `baseline.revision` 的库执行。

主动换版前在目标库用 `upgrade --project 项目目录` 预演，保留本地修改。
