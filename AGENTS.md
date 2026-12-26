# 个人前端审美基准

在根目录执行，Windows 用 `py -3`。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表"
```

无法运行时读下文、`DESIGN.md` 和 `design/project.json`。

<!-- pds:rules -->
## 每次都遵守

- 用户要求优先于项目约定。默认中文桌面与宽屏，用户明示才做窄屏或手机。
- 界面 14px，阅读另定。最小宽度上限 620px，1280 桌面放大 200% 查主操作与返回。空、少、满三态看拥挤，留白不限。
- 标题单行，正文自然换行。目录与详情长标题不缩字，溢出省略，悬停或聚焦滚动再复位。密集列表留编号或位置。
- 默认陶土，可切中性灰。主图精细贴题，禁粗糙示意图。图片、状态与动效独立用色。警示色仅用于错误或危险，默认禁用绿色与偏绿灰。
- 常驻左栏用 `data-pds-sidebar` 与 `--pds-sidebar-width`，默认 20vw，`rail-cap` 封顶，可隐式拖边。开合右栏保留左宽、主操作与返回入口。
- 按钮、搜索、输入、下拉、分段统一高 42px，按钮随内容定宽；缩放只改 `button-height`。连续圆角≈外高×28.9%，内半径扣等距内缩。圆形滑块配胶囊轨道；开关轨道 36×20px，关闭用 `switch-off`，点击区≥42×42px。
- 搜索用纯白底 `search_field` 与静息 `search-line`。展示底 `stage`、轨道 `control-track` 与无描边白底板须可辨。悬停、当前、批选用 `hover`、`soft`、`checked`。目录选中底色清楚时不叠竖条，保留焦点与强制配色标识。
- 优先 `render`。08 保留原值，箭头原位旋转，展开朝上、收起朝下。18 标签共用平移线，47 链接扫线，62 轻弹，09 倒计时。41 仅用于统计，搜索筛选勾选数即时更新。主次按钮无描边轻投影，按住内凹，松开或移出复原。保留原动效。
- 可仅参考。展示与业务同源，取用改副本，禁回指、软链和自动同步。
- 交付前 `check`，首次查适用项和两主题，之后只测 `ran` 与受影响处。无改动不重跑，范围不明才 `--full`。停稳后用 `PersonalDesign.checkGeometry()`。两处 `warnings` 与 `manual/motion` 只提醒。
<!-- /pds:rules -->

`brief U33` 查案例，`describe ID --example`，`build` 编译，框架用 `check --profile host`。indexed 仅可查，缺实现须说明。

<!-- pds:library -->
[取用](README.md#快速开始) · [接口](个人设计系统/材料采用.md) · [纠错](个人设计系统/经验与纠错.md)

<!-- pds:source -->
[维护](工具/维护.md) 改源文件，同步案例、自检和正反例。`python3 -B 工具/check_docs.py`，重建加 `--rebuild`。文档九成先去重。
