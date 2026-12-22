# 本地动效预览

源工程中可选的开发预览，用于操作 73 项现有效果及对照原版。项目取用走本地工具，项目自己的预览从实际材料选择生成。

源库更新后，可在根目录依次执行：

```sh
python3 个人设计系统/build.py --showcase
python3 个人设计系统/project.py 个人设计系统/design/project.json --preview
python3 个人设计系统/project.py 动效演示台-v1/design/project.json --preview
python3 动效演示台-v1/build.py
python3 工具/preview.py start
```

开发预览构建使用 lxml。已生成时可直接使用根目录打开或关闭预览的脚本。运行中的预览使用本机地址。默认端口占用时自动顺延，`python3 工具/preview.py stop` 可关闭本库启动的预览。
