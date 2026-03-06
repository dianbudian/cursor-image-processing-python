# 图片处理 Skill（image-processing）

在 Cursor 中用于批量处理图片的 Skill，支持：压缩、尺寸调整、格式转换、加水印、滤镜、等分裁剪、批量命名。

## 安装

### 1. 安装到 Cursor（本机可用）

将整个 `image-processing` 文件夹复制到 Cursor 的 skills 目录：

- **Windows**：`%USERPROFILE%\.cursor\skills\image-processing\`
- **macOS / Linux**：`~/.cursor/skills/image-processing/`

即：把当前项目里的 `image-processing`（或本仓库中的 `skill-image-processing-python`）文件夹复制到上述路径，使目录结构类似于：

```
.cursor/skills/image-processing/
├── SKILL.md
├── README.md
├── requirements.txt
└── scripts/
    ├── image_tool.py            # 通用批量图片处理入口
    ├── crop_avatars_online.py   # 调用百度人脸识别裁剪人物头像
    └── setup_env.ps1            # Windows 环境检查与安装 Python/pip/Pillow
```

### 2. 环境准备（Python / pip / Pillow）

- **无 Python**：Windows 可在 skill 根目录运行 `.\scripts\setup_env.ps1`，按提示选择自动安装（winget）；或从 [python.org](https://www.python.org/downloads/) 安装并勾选 “Add to PATH”。
- **无 pip**：运行 `image_tool.py` 时会自动尝试 `python -m ensurepip`；或先运行 `setup_env.ps1` 一次性检查。
- **无 Pillow**：运行 `image_tool.py` 时会自动尝试 `pip install Pillow`；或手动执行：

```bash
pip install -r image-processing/requirements.txt
# 或
pip install Pillow
```

## 使用

在 Cursor 里与 AI 对话时，直接说明需求即可，例如：

- “把 `./photos` 里的图片压缩到 80 质量，输出到 `./out`”
- “把 `./img` 按宽度 1920 等比缩放”
- “把 `./pngs` 转成 jpg”
- “给 `./pic` 的图右下角加文字水印「仅供参考」”
- “把 `./pic` 等分裁成 6 份，横向”
- “把 `./pic` 里的图按 01、02、03 重命名”

AI 会根据本 Skill 调用 `scripts/image_tool.py` 并生成对应命令。也可在项目根目录或 `scripts` 所在目录手动执行，例如：

```bash
python scripts/image_tool.py compress ./photos ./out --quality 80
python scripts/image_tool.py resize ./photos ./resized 1920
python scripts/image_tool.py convert ./pngs ./jpgs jpg
python scripts/image_tool.py watermark text ./pic ./out "仅供参考"
python scripts/image_tool.py crop-equal ./pic ./cropped 6 --direction row
python scripts/image_tool.py rename index ./pic --output ./named
```

查看帮助：

```bash
python scripts/image_tool.py --help
python scripts/image_tool.py compress --help
python scripts/image_tool.py watermark --help
```

## 功能概览

| 子命令 | 说明 |
|--------|------|
| `compress` | 按 JPEG 质量压缩 |
| `resize` | 等比缩放（按宽/按高/限制最大宽高） |
| `convert` | 格式转换（jpg/png/webp 等） |
| `watermark text` | 文字水印（可调位置） |
| `watermark image` | 图片水印（可调位置与尺寸） |
| `filter` | 滤镜（灰度/模糊/锐化/轮廓/浮雕） |
| `crop-equal` | 横向或纵向等分裁剪 |
| `crop` | 居中裁剪为固定宽高（封面/头像） |
| `crop-avatars-online` | 使用百度智能云人脸识别，自动裁剪人物「肩部以上」头像 |
| `rotate` | 批量旋转 90/180/270° |
| `list` | 列出图片尺寸、格式、文件大小 |
| `rename index` | 按序号重命名（01、02…） |
| `rename replace` | 文件名关键字替换 |

除 `rename`/`list` 外，**输入均可为单张图片或目录**。详细用法与常见场景见 `SKILL.md`。

## AI 人像识别裁剪头像（crop-avatars-online）

- **功能**：调用百度智能云【人脸检测】在线模型，批量识别人像并裁剪为「肩部以上头像」，适合从合影或人物照片中自动生成头像。  
- **Key 配置方式（二选一）**：
  - 在 `@.cursor/skills/skill-image-processing-python/scripts/crop_avatars_online.py` 顶部直接填写 `BAIDU_API_KEY`、`BAIDU_SECRET_KEY`；
  - 或在系统中设置环境变量 `BAIDU_API_KEY`、`BAIDU_SECRET_KEY`（推荐多人协作/多机器场景）。  
- **示例命令（在项目根目录）**：

```bash
python scripts/crop_avatars_online.py --input images --output avatars --size 512
```

会递归扫描 `images` 下的图片，识别出人脸后裁出头像，并统一输出到 `avatars` 目录。

### 在百度人脸识别中创建应用并获取 Key（简要步骤）

1. 打开浏览器进入百度智能云官网，登录账号后进入控制台。  
2. 在产品列表中找到 **「智能视觉」→「人脸识别」**，首次使用按提示**开通服务**。  
3. 进入人脸识别控制台后，切到 **「应用列表」/「创建应用」** 页面，点击「创建应用」。  
4. 填写应用名称（随便起）、选择业务场景（通用即可），提交后在列表中找到刚创建的应用。  
5. 点击该应用右侧的「查看」或「详情」，在详情页可以看到：  
   - **API Key**  
   - **Secret Key**  
6. 复制这两个值：  
   - 要么填入 `crop_avatars_online.py` 顶部的 `BAIDU_API_KEY`、`BAIDU_SECRET_KEY`；  
   - 要么在系统里用 `setx BAIDU_API_KEY "你的APIKey"` / `setx BAIDU_SECRET_KEY "你的SecretKey"` 配置为环境变量。
