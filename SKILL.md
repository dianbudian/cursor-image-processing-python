---
name: image-processing
description: 批量处理图片：压缩、尺寸调整、格式转换、加水印、滤镜、等分裁剪、批量命名、在线人脸识别裁剪头像。当用户需要处理图片文件夹、压缩图片、改尺寸、转格式、加水印、加滤镜、等分切图、批量重命名或通过 AI 识别人脸/头像/人物并批量裁剪头像时使用本 skill。
author: Lanthor
email: 251238751@qq.com
---

# 图片处理 Skill

**作者**：Lanthor &lt;251238751@qq.com&gt;

在用户需要**批量处理图片**时使用本 skill。支持：压缩、等比缩放（按宽/按高/限制最大宽高）、格式转换、文字/图片水印（可调位置与尺寸）、滤镜、居中裁剪为固定尺寸、等分裁剪、批量旋转、列出图片信息、批量重命名，以及通过在线人脸识别模型批量裁剪「肩部以上头像」。**输入可为单张图片或目录**，输出目录不存在时会自动创建。

## 环境准备

- **Python**：需要 3.6 或更高版本。若未安装，Windows 可运行 `scripts/setup_env.ps1` 按提示自动安装（或使用 `winget install Python.Python.3.12`），也可从 [python.org](https://www.python.org/downloads/) 下载安装（勾选 “Add Python to PATH”）。
- **pip**：若已装 Python 但无 pip，运行脚本时会尝试自动执行 `python -m ensurepip --upgrade`；也可先运行 `scripts/setup_env.ps1` 一次性检查并安装 pip 与 Pillow。
- **Pillow**：若未安装，运行 `image_tool.py` 时会自动尝试 `pip install Pillow`；或手动执行：
  ```bash
  pip install Pillow
  ```
- **一键准备（Windows）**：在 PowerShell 中于本 skill 根目录执行：
  ```powershell
  .\scripts\setup_env.ps1
  ```
  会依次检测/安装 Python（可选）、pip、Pillow。

## 使用方式

所有功能通过统一脚本 `scripts/image_tool.py` 以子命令调用。**除 rename/list 外，多数子命令的输入可为「单张图片」或「目录」**；路径可为相对路径或绝对路径。

### 1. 压缩 (compress)

按 JPEG 质量压缩。输入：目录或单张图片。

```bash
python scripts/image_tool.py compress <输入> <输出目录> [--quality 80]
```

- `--quality`：1–100，默认 80，越小文件越小、画质越低。

### 2. 尺寸调整 (resize)

等比缩放，支持三种方式。输入：目录或单张图片。

```bash
# 按宽度缩放（默认）
python scripts/image_tool.py resize <输入> <输出目录> <宽度>

# 按高度缩放
python scripts/image_tool.py resize <输入> <输出目录> <高度> --by-height

# 限制在最大宽高内（适合上传限制、缩略图）
python scripts/image_tool.py resize <输入> <输出目录> --max-width 1920 --max-height 1080
```

示例：宽度 1920 → `resize ./photos ./resized 1920`；不超过 1920×1080 → `resize ./photos ./out --max-width 1920 --max-height 1080`。

### 3. 格式转换 (convert)

将图片转为指定格式（如 jpg、png、webp）。输入：目录或单张图片。

```bash
python scripts/image_tool.py convert <输入> <输出目录> <目标格式>
```

- 目标格式：jpg、jpeg、png、webp 等 PIL 支持的格式。

### 4. 加水印 (watermark)

**文字水印**（可指定位置）：

```bash
python scripts/image_tool.py watermark text <输入> <输出目录> "水印文字" [--size 24] [--opacity 180] [--position right-bottom]
```

- `--size`：字体大小，默认 24。  
- `--opacity`：0–255，默认 180。  
- `--position`：`left-top`、`right-top`、`left-bottom`、`right-bottom`、`center`，默认 `right-bottom`。

**图片水印**（可调位置与显示尺寸）：

```bash
python scripts/image_tool.py watermark image <输入> <输出目录> <水印图片路径> [--opacity 0.8] [--position right-bottom] [--wm-width 200] [--wm-height 80]
```

- `--wm-width` / `--wm-height`：水印显示宽高（像素），默认 200×80。

### 5. 滤镜 (filter)

对图片应用内置滤镜。输入：目录或单张图片。

```bash
python scripts/image_tool.py filter <输入> <输出目录> <滤镜名>
```

可选滤镜：`grayscale`（灰度）、`blur`（模糊）、`sharpen`（锐化）、`contour`（轮廓）、`emboss`（浮雕）。

### 6. 等分裁剪 (crop-equal)

将每张图横向或纵向等分为 N 份，每份存为单独文件。输入：目录或单张图片。

```bash
python scripts/image_tool.py crop-equal <输入> <输出目录> <份数> [--direction row] [--prefix 前缀]
```

- `--direction row`：横向等分；`col`：纵向等分。默认 `row`。  
- `--prefix`：输出文件名前缀，如 `招商` 则输出 招商1.jpg、招商2.jpg …。

### 7. 居中裁剪 (crop)

将每张图**居中裁剪**为固定宽高，适合封面、头像、固定比例展示。不足部分会先等比放大再裁。输入：目录或单张图片。

```bash
python scripts/image_tool.py crop <输入> <输出目录> <宽度> <高度>
```

示例：统一为 800×600 → `crop ./photos ./cover 800 600`；头像 200×200 → `crop ./avatars ./out 200 200`。

### 8. 批量旋转 (rotate)

批量旋转 90°、180° 或 270°。输入：目录或单张图片。

```bash
python scripts/image_tool.py rotate <输入> <输出目录> [--angle 90]
```

- `--angle`：90、180、270，默认 90。

### 9. 列出图片信息 (list)

查看目录或单张图片的尺寸、色彩模式、格式、文件大小，便于确认后再处理。

```bash
python scripts/image_tool.py list <目录或单张图片路径>
```

### 10. 批量命名 (rename)

**按序号重命名**（01、02、03…，保留原扩展名）：

```bash
python scripts/image_tool.py rename index <目录> [--output <输出目录>]
```

- 不写 `--output` 时在原目录内重命名；写了则复制到输出目录并用新名称。

**按关键字替换文件名**：

```bash
python scripts/image_tool.py rename replace <目录> <旧关键字> <新关键字>
```

在原目录内原地替换文件名中的关键字。

### 11. 在线人脸识别裁剪头像 (crop-avatars-online)

当用户说「AI 识别人脸」「AI 识别头像」「AI 识别人像/人物」「自动裁剪人物头像」等需求时，优先考虑使用本功能。它会调用 **百度智能云【人脸检测】在线模型**，在多张人物照片中自动检测主要人脸，并裁剪为「肩部以上头像」统一输出。

**前置准备（一次性配置）**：

1. 注册百度智能云并在控制台开通「人脸识别」服务。  
2. 创建一个应用，拿到 `API Key` 和 `Secret Key`。  
3. **配置百度 Key 的两种方式（二选一即可）**：  
   - **方式 A：直接写在脚本里**：  
     打开 `@.cursor/skills/skill-image-processing-python/scripts/crop_avatars_online.py`，  
     在文件顶部的 `BAIDU_API_KEY`、`BAIDU_SECRET_KEY` 变量中填入你的 Key。  
   - **方式 B：使用系统环境变量**（推荐在多机器/多人协作时使用）：  

```powershell
setx BAIDU_API_KEY "你的APIKey" /M
setx BAIDU_SECRET_KEY "你的SecretKey" /M
```

关闭并重新打开终端后生效。

**使用命令（在 `e:\Skills\image-cover` 根目录执行）**：

```bash
python scripts/crop_avatars_online.py --input <人物照片目录> --output <头像输出目录> --size 512
```

- `--input`：包含多人照片的目录（会递归查找常见图片格式）。  
- `--output`：生成头像的输出目录（自动创建）。  
- `--size`：输出头像统一缩放为 `size x size`，默认 `512`；设为 `0` 则保持裁剪后的原始尺寸。

## 常见场景速查

| 场景 | 建议命令 |
|------|----------|
| 发网页/公众号前缩小体积 | `compress <目录> <输出> --quality 80` |
| 长图限制宽度便于阅读 | `resize <目录> <输出> 1080` |
| 竖图统一高度 | `resize <目录> <输出> 1920 --by-height` |
| 上传限制「不超过 1920×1080」 | `resize <目录> <输出> --max-width 1920 --max-height 1080` |
| 做封面/头图固定比例 | `crop <目录> <输出> 800 600` 或 `crop <目录> <输出> 200 200` |
| 照片横竖错了 | `rotate <目录> <输出> --angle 90` |
| 长图等分多张发朋友圈 | `crop-equal <目录> <输出> 6 --direction col --prefix 图` |
| 批量加版权水印 | `watermark text <目录> <输出> "© 作者" --position center` |
| 先看有哪些图、多大 | `list <目录>` |
| 导出为统一格式 | `convert <目录> <输出> jpg` 或 `webp` |
| 按 01、02 编号 | `rename index <目录> [--output <输出>]` |
| AI 识别人脸/自动裁剪人物头像 | `python scripts/crop_avatars_online.py --input <人物照片目录> --output <头像输出目录> --size 512` |

## 工作流建议

1. **环境**：若用户未装 Python 或 pip，先建议运行 `scripts/setup_env.ps1`（Windows）或按“环境准备”安装；直接运行 `image_tool.py` 时会自动尝试安装 pip 与 Pillow。  
2. 先确认用户要做的操作（压缩/缩放/转格式/水印/滤镜/裁剪/旋转/重命名/查看信息）。  
3. 确认输入是单张图片还是目录、输出目录（若需要）及关键参数（质量、宽高、份数、水印文字与位置等）。  
4. 不确定时可先用 `list <路径>` 查看图片信息，再执行处理命令。  
5. 在项目根目录或 skill 的 `scripts` 所在目录执行命令；若脚本在 skill 内，注意用正确相对路径调用 `image_tool.py`。  
6. 多步操作按顺序执行（例如先 resize 再 compress，或先 crop/等分再 rename）。

## 补充说明

- **输入**：除 rename/list 外，子命令的「输入」可为单张图片路径或目录；为目录时对该目录下所有支持的图片批量处理。  
- **格式**：支持由 PIL 决定的常见格式（jpg、jpeg、png、webp、bmp、gif 等）。  
- 压缩与转 JPEG 时可指定 `--quality`；其他格式由 PIL 默认处理。  
- 水印、滤镜、裁剪、旋转会保留或统一为常见格式（以脚本实现为准）。

详细参数与错误信息以运行 `python scripts/image_tool.py <子命令> --help` 为准。
