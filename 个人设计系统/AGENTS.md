# 共用源维护

先读[协作入口](../AGENTS.md)。维护时按材料查看[使用边界](材料采用.md)、[设计手册](手册.md)和[经验](经验与纠错.md)。

参数和基础登记在 `source/system.json`，动效在 `materials/catalog.json`，结构工厂在 `pds_markup.py`。修改共用源后运行 `build.py`。经验和自检分别从 `source/lessons.json` 与 `source/verification.json` 生成。

局部修复保留无关颜色、材质、几何和节奏，性能修复保持动效完整。根据影响校对，必要时在实际环境操作受影响的场景。项目通过自己的配置选择材料。
