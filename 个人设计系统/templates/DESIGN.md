# {id}

{purpose}

<!-- 在此记录业务约束、设计取舍和例外。 -->

项目可独立运行，材料和参数见 `design/project.json`。在设计库根目录运行 `python3 -B .agents/skills/personal-frontend/scripts/pds.py check --project 项目目录` 检查交付。Windows 用 `py -3` 代替 `python3`。

修改配置后在原库运行 `build --project 项目目录`。添加单选下拉可直接用 `build --project 项目目录 --add select`。换版前在目标库用 `upgrade --project 项目目录` 预演。

缺少原库时，将 `https://github.com/whygugesooslim/Personal-Design-System/releases/tag/vX.Y.Z` 中的 `X.Y.Z` 换成 `baseline.version`。解压工具包，核对 `个人设计系统/dist/release.json` 的版本和指纹是否分别匹配 `baseline.version`、`baseline.revision`。
