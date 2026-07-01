# 一键P图 — Web 版

基于 Flask + Pillow/numpy/scipy 的浏览器端 AI 图像美化工具。支持 8 种图像类型、10 个可调美化步骤、10 款风格滤镜，手机/桌面浏览器均可使用。

## 快速启动

```bash
cd Project_img_opt_web
pip install -r requirements.txt
python app.py
```

浏览器打开 `http://localhost:5000`

## 目录结构

```
Project_img_opt_web/
├── app.py                  # Flask 后端 (172行)
├── image_processor.py      # 图像处理引擎 (969行)
├── requirements.txt        # Python 依赖
├── templates/
│   └── index.html          # 前端页面
└── static/
    ├── css/
    │   └── style.css       # 样式表 (含4级响应式)
    └── js/
        └── main.js         # 前端交互 (实时预览/防抖)
```

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 主页 |
| GET | `/api/info` | 返回图像类型、美化步骤、滤镜元数据 |
| POST | `/api/upload` | 上传图像并处理，返回原图与结果的 base64 |

### POST `/api/upload`

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file` | File | 是 | 图像文件 (jpg/png/webp/bmp/tiff, max 32MB) |
| `image_type` | String | 否 | 图像类型，默认 `auto` 自动检测 |
| `steps` | JSON | 否 | 步骤强度，如 `{"denoise": 80}` |
| `filter` | String | 否 | 滤镜名称，默认 `none` |

成功响应：
```json
{
  "success": true,
  "detected_type": "landscape",
  "applied_filter": "cinematic",
  "original": "data:image/jpeg;base64,...",
  "result": "data:image/jpeg;base64,...",
  "processing_time": 0.35,
  "applied_steps": {"white_balance": 80, ...}
}
```

## 功能一览

### 8 种图像类型
👤 人物 · 🏔️ 风景 · 🐾 动物 · 🏛️ 建筑 · 🍽️ 食物 · 🌃 夜景 · 🌺 花卉 · ✨ 智能通用

### 10 个美化步骤
白平衡 → 降噪(YCbCr分离) → 曝光 → 对比度 → 色彩增强 → 美颜(肤色mask) → 天空增强 → 色彩分级 → 锐化(Unsharp Mask) → 暗角

### 10 款滤镜
复古胶片 · 日系清新 · 黑白经典 · 电影质感 · 暖阳午后 · 冷调蓝系 · 褪色记忆 · 鲜艳浓郁 · 暗调情绪 · 清新绿调

## 工作目录

- 模板和静态文件使用 `__file__` 绝对路径，确保从任意工作目录启动均正常工作
- 上传文件存储在 `BASE_DIR/uploads/`

## 依赖

- Python 3.8+
- Flask >= 3.0
- Pillow >= 10.0
- numpy >= 1.24
- scipy >= 1.10

## 测试结果

| 测试项 | 结果 |
|--------|------|
| `/` 首页 | ✅ 200 |
| `/static/css/style.css` | ✅ 200 |
| `/static/js/main.js` | ✅ 200 |
| `/api/info` | ✅ 200 (8类型/10步骤/10滤镜) |
| 8 种图像类型处理 | ✅ |
| 10 款滤镜处理 | ✅ |
| 边界 (全0/全100/自动检测/组合) | ✅ |
