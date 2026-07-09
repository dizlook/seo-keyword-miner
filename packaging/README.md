# Windows 打包说明

本项目优先打包为 PyInstaller 便携文件夹包，稳定性通常高于单文件 exe。

## 打包环境

- Windows 10 或 Windows 11
- Python 3.10+
- 网络可访问 PyPI

## 打包步骤

在项目根目录运行：

```bat
packaging\build_windows.bat
```

脚本会自动：

1. 创建 `.venv` 虚拟环境。
2. 安装 `requirements.txt`。
3. 使用 PyInstaller 打包。
4. 生成 `dist\seo-keyword-miner` 文件夹。

## 运行方式

打包完成后双击：

```text
dist\seo-keyword-miner\seo-keyword-miner.exe
```

同目录下会保留：

- `config\`：停用词、黑名单和配置示例。
- `output\`：默认 CSV 输出目录。
- `logs\`：失败日志目录。

## 注意事项

- API Key 不要写入源码。
- 如果启用 AI，建议只在界面中临时填写 API Key。
- 搜索引擎请求已加入低并发延迟、重试和失败日志，但不承诺规避平台风控。
- macOS 不能直接打包 Windows exe，需要在 Windows 机器上运行本脚本。

