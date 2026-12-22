---
name: personal-frontend
description: 在本项目内查看已复制的设计材料，生成控件、构建入口、预览并检查页面。
---

先读项目根目录 DESIGN.md 的屏幕范围和单行标题规则，再核对 design/project.json。只使用配置指定的项目内副本，默认在 system。无需安装、启动或连接原库，禁止添加回指原库的导入、软链接和自动同步。

在项目根目录用 Python 3.10+ 运行本技能的 scripts/pds.py。用 status 和 inspect 查看本项目，用 search、describe 和 render 取用已复制的材料。改配置后执行 build，按需执行 preview、check。页面使用 design/index.css、design/index.js 和项目作用域。检查只覆盖静态关系，变更的行为和画面按实际场景验证。需要新材料时另行取用，复制到本项目后再使用。
