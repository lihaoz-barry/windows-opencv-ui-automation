# Windows Image-based UI Automation Demo

这是一个演示如何在 Windows 上使用 Python 进行基于图像的 UI 自动化的项目。

## 功能特性

1. **启动进程并获取 PID** - 使用 `subprocess` 启动 cmd.exe
2. **PID → 窗口查找** - 使用 Win32 APIs 根据 PID 查找窗口句柄
3. **可视化边框** - 在检测到的窗口周围绘制红色边框
4. **模板匹配** - 使用 OpenCV 在窗口截图中查找模板图像

## 系统要求

- Windows 10+
- Python 3.7+

## 安装

1. 克隆或下载此项目
2. 安装依赖：

```bash
pip install -r requirements.txt
```

## 使用方法

直接运行主脚本：

```bash
python demo_image_ui.py
```

## 测试模板匹配

如果想测试模板匹配功能：

1. 脚本会自动创建 `templates/` 目录
2. 将你想要查找的图像保存为 `templates/demo_icon.png`
3. 重新运行脚本

例如：截取 cmd.exe 窗口中的某个图标或文字，保存为 PNG 格式放入 templates 目录。

## 项目结构

```
.
├── demo_image_ui.py    # 主脚本
├── requirements.txt    # Python 依赖
├── README.md          # 项目说明
└── templates/         # 模板图像目录（自动创建）
    └── demo_icon.png  # 示例模板（可选）
```

## 故障排除

脚本包含详细的日志输出，如果遇到问题：

- 查看控制台输出中的错误信息
- 检查是否所有依赖都已正确安装
- 确保 cmd.exe 窗口在启动后没有立即关闭
- 如果模板匹配失败，检查模板图像是否清晰且在窗口中可见
