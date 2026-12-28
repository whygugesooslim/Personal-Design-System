# 个人前端审美基准

在设计库根目录运行，Windows 用 `py -3` 代替 `python3`。WorkBuddy 委托同一入口。下文省略命令前缀。

```sh
python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表"
```

已有项目先读 `DESIGN.md` 和 `design/project.json`。优先在本地用 `status --project ../app` 核对 `baseline.version` 和 `baseline.revision`。缺少匹配库时可[从 GitHub 取指定版](README.md#找回指定版本)到独立缓存，核对指纹。项目运行不依赖联网，不自动换版。查询加 `--project ../app`，按 `business` 补业务逻辑，优先复测 `retest`。

<!-- pds:rules -->
## 每次都遵守

- 用户要求优先，其次沿用项目约定。默认中文桌面，明确要求才适配手机。先在 1512×868 实际操作，按任务安排构图、留白和层次。长内容自然滚动。分屏 756×868 检查操作可达、返回后焦点可见。宽屏按需看行长和分栏比例。
- 界面文字默认 14px，阅读正文另定。标题单行，溢出时显示省略号，悬停或聚焦时滚动，离开复位。列表用编号或位置区分同名项。检查空列表、少量和满页数据。
- 默认陶土，可切换中性灰。页面、侧栏和大面板优先用相近浅色，以留白、细线或轻微色差分区。深色留给文字、关键数字和小面积强调。界面避免绿色和偏绿灰，警示色只用于错误或危险。主图要精细贴题，照片保留自然色彩。状态和动效可按用途选色。
- 左右侧栏用 `data-pds-sidebar`，右栏加 `data-pds-side="right"`。侧栏和抽屉可分别拖边调宽，无手柄或文字提示。左栏默认占视口 20%，由 `rail-cap` 封顶。开合右栏保留左宽与阅读位置。
- 优先用 `render` 生成控件。按钮、输入框、下拉框和分段控件默认同高 42px，随项目 `button-height` 调整。文字按钮按内容定宽。矩形用连续圆角，内半径等于外半径减内缩距离。圆形滑块配胶囊轨道，开关的点击区独立于轨道。
- 搜索框用纯白底。分段控件要能区分背景、轨道和选中底板。选中底色清晰的目录不加竖条。有悬停底色的密集列表不叠加下划线。保留键盘焦点和勾选标记。
- 按操作查动效。单选下拉保留原生值，箭头展开朝上、收起朝下。标签页共用一条平移的选中线，独立文字链接从左向右画线。分段切换时底板轻微回弹。主次按钮无描边、轻投影，按住内凹，松开或移出复原。
- 导出等耗时操作要有等待反馈，结果轻提示的底线表示剩余显示时间。数字滚动只用于汇总统计，搜索、筛选和勾选数随结果即时更新。
- 可只参考设计。采用实现时复制到项目内，禁止回链原库、软链接和自动同步。交付前用 `check`，案例警告只提醒。`ran` 仅列本轮静态检查项。首次双主题实测适用项，后续查受影响处和 `manual` 未验证项。按 `remaining` 提示，布局停稳后调用 `PersonalDesign.checkGeometry()`。
<!-- /pds:rules -->

## 在项目里使用

按 `inspect --project ../app` 的 `scope` 和 `entry` 设置根与入口。插入后 `mount(root)`，移除前 `destroy(root)`。双击页用 `inline --project ../app --entry index.html`。

用 `describe select dropdown --summary` 对照单选和操作菜单，`describe select --example` 查参数。`brief U33` 查开关尺寸案例。增删材料改 `materials`，再运行 `build --project ../app`。换版先在目标库预演 `upgrade --project ../app`，确认后加 `--apply`。

<!-- pds:library -->
新项目只取明确列出的材料，例如 `init ../app --id app --materials table,select,field`。交付前运行 `check --project ../app`。

[取用](README.md#快速开始) · [接口](个人设计系统/材料采用.md) · [纠错](个人设计系统/经验与纠错.md)

<!-- pds:source -->
源码首次运行 `python3 -m pip install -r 工具/requirements-dev.txt`，再用 `python3 -B 工具/check_docs.py --rebuild` 重建。按[维护指南](工具/维护.md)同步案例、自检和正反例，编号注明用途。
