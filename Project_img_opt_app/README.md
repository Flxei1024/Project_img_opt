# 一键P图 — Windows 桌面版

独立可执行程序，双击运行，无需安装 Python 或浏览器。打包了完整运行环境。

## 快速使用

1. 打开 `dist/一键P图.exe`（77MB）
2. 弹出控制台窗口，显示本地地址
3. 浏览器自动打开 → 开始使用
4. 关闭控制台窗口即可退出

## 目录结构

```
Project_img_opt_app/
├── launcher.py             # 启动入口（PyInstaller 打包入口）
├── app.py                  # Flask 后端（已适配 _MEIPASS 路径）
├── image_processor.py      # 图像处理引擎 (969行)
├── requirements.txt        # Python 依赖（含 pyinstaller）
├── build.bat               # 一键打包脚本
├── templates/
│   └── index.html          # 前端页面
├── static/
│   ├── css/style.css       # 样式表
│   └── js/main.js          # 前端交互
└── dist/
    └── 一键P图.exe          # ★ 成品：77MB 独立可执行文件
```

## 与 Web 版的区别

| 特性 | Web 版 | 桌面版 |
|------|--------|--------|
| 启动 | `python app.py` | 双击 `一键P图.exe` |
| Python 环境 | 需自行安装 | **内置，无需安装** |
| 端口 | 固定 5000 | **自动寻找可用端口** (5000-5099) |
| 浏览器 | 手动打开 | **自动打开默认浏览器** |
| 资源路径 | 相对路径 → 绝对路径 | **PyInstaller _MEIPASS 虚拟目录** |
| 模板/静态文件 | 外部目录 | **打包进 exe** |
| 上传目录 | `BASE_DIR/uploads` | **系统临时目录** |
| Debug 模式 | 默认开启 | **关闭** |
| 分发 | 需复制整个项目 | **单个 exe 文件** |

## 重新打包

修改代码后，重新构建：

```bash
# 方式一：脚本
build.bat

# 方式二：命令行
python -m PyInstaller --onefile --name "一键P图" \
    --add-data "templates;templates" \
    --add-data "static;static" \
    --hidden-import flask \
    --hidden-import PIL \
    --hidden-import numpy \
    --hidden-import scipy \
    --collect-all flask \
    --collect-all PIL \
    --collect-all numpy \
    --collect-all scipy \
    launcher.py
```

## 技术细节

### 路径处理 (app.py)

```python
if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS      # PyInstaller 临时解压目录
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__,
    template_folder=os.path.join(BASE_DIR, 'templates'),
    static_folder=os.path.join(BASE_DIR, 'static'))
```

### 端口自动检测 (launcher.py)

启动时从 5000 开始扫描空闲端口，避免端口冲突。

### uft-8 控制台

Windows 控制台默认 GBK 编码，通过 `sys.stdout.reconfigure(encoding='utf-8')` 确保 emoji 正常显示。

## 依赖

**运行时：** Flask, Pillow, numpy, scipy（已打包进 exe，用户无需安装）

**开发/打包：**
- Python 3.8+
- PyInstaller >= 6.0

## 测试结果

| 测试项 | 结果 |
|--------|------|
| 开发模式启动 | ✅ 端口 5001 自动分配 |
| exe 启动 | ✅ 端口 5000 |
| 首页 `/` | ✅ 200 |
| 静态文件 CSS/JS | ✅ 200 |
| API `/api/info` | ✅ 200 |
| 图像上传处理 | ✅ landscape + cinematic 滤镜 0.36s |
| 模板/静态路径 (exe) | ✅ _MEIPASS 正确解析 |
