# 个人前端审美基准

根目录执行，Windows 用 `py -3`。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表与批量选择"
```

无法运行时读下文、`DESIGN.md` 和 `design/project.json`。

<!-- pds:rules -->
## 每次都遵守

- 用户要求优先，其次项目约定。默认中文桌面与宽屏，明确要求才做窄屏或手机。
- 标题单行，正文自然换行。目录与详情长标题不缩字，省略溢出，悬停或聚焦时滚动并复位。密集列表留编号或位置。
- 陶土默认，可切中性灰。主图贴合内容且精细，禁用粗糙示意图。图像、状态与动效独立用色，警示色仅用于错误或危险；未要求时禁用绿色和偏绿灰。
- 常驻左栏用 `data-pds-sidebar` 与 `--pds-sidebar-width`，默认 20vw 且受 `rail-cap` 封顶，隐式拖边调宽。开合右栏不改左宽，余量归正文列数，保留主操作与恢复入口。
- 按钮、搜索、输入、下拉、分段统一高 42px，图文按钮随内容扩宽；缩放只改 `button-height`。连续圆角半径≈外高×28.9%，内半径扣等距内缩。圆形滑块配胶囊轨道；开关轨道 36×20px，关闭用 `switch-off`，点击区≥42×42px。
- 搜索用纯白底 `search_field` 与静息 `search-line`。展示底 `stage`、轨道 `control-track` 与无描边白底板须可辨；强制配色另标选中与焦点。悬停、当前、批选用 `hover`、`soft`、`checked`。
- 按操作取用，优先用 `render button/tabs/segment/toast/copy`。47 扫线、18 切内容、62 轻弹、09 倒计时。41 仅用于统计，搜索筛选勾选数即时更新。主次按钮无描边轻投影，按住内凹，松开或移出复原。保留既有动效与样式。
- 可只参考审美。展示与业务同源，只改副本，禁止回指原库、软链接或自动同步。
- 交付前 `check`：首次全查适用项和两主题，此后只测 `ran` 与受影响处；无改动不重跑，范围不明才 `--full`。核对 `warnings`/`manual`/`motion`（不阻断），停稳后用 `PersonalDesign.checkGeometry()`。
<!-- /pds:rules -->

`brief --compact`，`U33` 查案例，`describe ID --example` 看用法，`build` 编译，框架用 `check --profile host`。indexed 仅可查，缺实现须说明。

<!-- pds:library -->
[取用](README.md#快速开始) · [接口](个人设计系统/材料采用.md) · [纠错](个人设计系统/经验与纠错.md)

<!-- pds:source -->
[维护原库](工具/维护.md) 只改源文件，同步案例、检查和正反例。`python3 -B 工具/check_docs.py`，重建加 `--rebuild`。文档到九成先去重。
