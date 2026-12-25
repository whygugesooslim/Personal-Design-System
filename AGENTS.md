# 个人前端审美基准

根目录运行，Windows 用 `py -3`。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表与批量选择"
```

无法运行时读下文、 `DESIGN.md`、`design/project.json`。

<!-- pds:rules -->
## 每次都遵守

- 用户要求优先，其次项目约定。默认中文桌面与宽屏，明确要求才做常规窄屏或手机。
- 标题单行，正文自然换行。目录与详情长标题不缩字，尾部省略，悬停或键盘聚焦时滚动，离开复位。密集列表保留编号或位置。
- 陶土默认，可切中性灰。主图贴合内容且精细，禁用粗糙示意图。图像、状态与动效独立用色，警示色仅用于错误或危险。未要求时禁用绿色和偏绿灰。
- 常驻左栏用 `data-pds-sidebar` 与 `--pds-sidebar-width`，默认 20vw 且受 `rail-cap` 封顶，拖边调宽，无手柄或提示。开合右栏不改左宽，余量留给正文列数，保留主操作与恢复入口。
- 按钮、搜索、单行输入、下拉、分段统一高 42px，图文按钮随内容扩宽。缩放只改 `button-height`。连续圆角半径≈外高×28.9%，内半径扣除等距内缩。圆形滑块配胶囊轨道。开关轨道 36×20px，关闭底色用 `switch-off`，点击区至少 42×42px。
- 搜索复用纯白底 `search_field`，静息边线用 `search-line`。展示底 `stage`、分段轨道 `control-track` 和无描边白底板须可辨。强制配色时单独标明选中与焦点。悬停、当前与批选分别用 `hover`、`soft`、`checked`。
- 展示与业务同源。18 切内容，62 滑动轻弹一次，47 链接扫线。41 用于统计，搜索、筛选、勾选数即时更新。主次按钮无描边、轻投影，按住内凹，松开或移出复原。保留既有动效与无关样式。
- 可只参考审美。采用实现只改副本，禁止回指原库、软链接或自动同步。
- 交付前 `check`。首次全查适用案例和两主题，此后只测 `ran` 与直接影响处；无改动不重跑，范围不明才 `--full`。查 `warnings`/`manual`（不阻断），停稳后用 `PersonalDesign.checkGeometry()`。
<!-- /pds:rules -->

`brief` 支持 `--compact`，`U33` 查案例，`describe ID --example` 看用法，`render` 取结构，`build` 编译，框架用 `check --profile host`。缺材料须说明。

<!-- pds:library -->
[取用](README.md#快速开始) · [接口](个人设计系统/材料采用.md) · [纠错](个人设计系统/经验与纠错.md)

<!-- pds:source -->
[维护原库](工具/维护.md) 只改源文件。复现后同步案例、检查与正反例。`python3 -B 工具/check_docs.py`，重建加 `--rebuild`。文档到九成先去重。
