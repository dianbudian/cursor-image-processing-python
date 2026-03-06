#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片批量处理 CLI：压缩、尺寸、格式转换、水印、滤镜、等分裁剪、批量命名。
依赖: Python 3.6+、pip、Pillow。若缺失会尝试自动安装 pip/Pillow，无 Python 时提示安装。
"""
import os
import sys
import subprocess

# --- 环境与依赖检查：无 Python 时提示安装，无 pip 时尝试安装，无 Pillow 时尝试安装 ---
def _check_python_version():
    """要求 Python 3.6+"""
    if sys.version_info < (3, 6):
        print("错误：需要 Python 3.6 或更高版本。当前版本：", sys.version, file=sys.stderr)
        print("请从 https://www.python.org/downloads/ 下载安装，或 Windows 下运行：winget install Python.Python.3.12", file=sys.stderr)
        sys.exit(1)


def _ensure_pip():
    """若 pip 不可用则尝试安装（ensurepip）"""
    try:
        import pip  # noqa: F401
        return True
    except ImportError:
        pass
    try:
        subprocess.run(
            [sys.executable, "-m", "ensurepip", "--upgrade", "--default-pip"],
            check=True,
            capture_output=True,
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def _ensure_pillow():
    """若 Pillow 未安装则尝试 pip install Pillow"""
    try:
        from PIL import Image  # noqa: F401
        return True
    except ImportError:
        pass
    # 先确保有 pip
    try:
        import pip  # noqa: F401
    except ImportError:
        if not _ensure_pip():
            print("错误：未检测到 pip，且自动安装 pip 失败。", file=sys.stderr)
            print("请先安装 Python（勾选 Add to PATH）或手动安装 pip：https://pip.pypa.io/en/stable/installation/", file=sys.stderr)
            sys.exit(1)
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "Pillow"],
            check=True,
            capture_output=False,
        )
    except subprocess.CalledProcessError:
        print("错误：自动安装 Pillow 失败，请手动执行：pip install Pillow", file=sys.stderr)
        sys.exit(1)
    # 再次导入
    try:
        from PIL import Image  # noqa: F401
        return True
    except ImportError:
        print("错误：安装 Pillow 后仍无法导入，请检查环境。", file=sys.stderr)
        sys.exit(1)


def _bootstrap_deps():
    _check_python_version()
    _ensure_pillow()


_bootstrap_deps()

# 正常导入
from PIL import Image, ImageFilter, ImageDraw, ImageFont
import argparse
import shutil

# 常见图片扩展名
IMAGE_EXTS = ('.png', '.jpg', '.jpeg', '.webp', '.bmp', '.gif')


def is_image(path):
    return path.lower().endswith(IMAGE_EXTS)


def ensure_dir(path):
    if not os.path.exists(path):
        os.makedirs(path)


def collect_image_paths(input_path):
    """输入可为文件或目录。返回 [(完整路径, 文件名), ...]。"""
    if os.path.isfile(input_path):
        if is_image(input_path):
            return [(input_path, os.path.basename(input_path))]
        return []
    if os.path.isdir(input_path):
        return [
            (os.path.join(input_path, name), name)
            for name in os.listdir(input_path)
            if is_image(name)
        ]
    return []


def cmd_compress(args):
    """压缩：按 quality 保存到输出目录。输入可为文件或目录。"""
    ensure_dir(args.output)
    q = max(1, min(100, args.quality))
    for inp, name in collect_image_paths(args.input):
        out = os.path.join(args.output, name)
        try:
            with Image.open(inp) as img:
                if img.mode in ('RGBA', 'P'):
                    img = img.convert('RGB')
                img.save(out, quality=q)
            print(f"已压缩 {name} -> {out}")
        except Exception as e:
            print(f"处理 {name} 失败: {e}")


def cmd_resize(args):
    """等比缩放：按宽度、按高度、或限制在最大宽高内。输入可为文件或目录。"""
    ensure_dir(args.output)
    by_height = getattr(args, 'by_height', False)
    max_w = getattr(args, 'max_width', None)
    max_h = getattr(args, 'max_height', None)
    size = int(args.width) if args.width is not None and args.width != '' else None
    if max_w is not None and max_h is not None:
        max_w, max_h = int(max_w), int(max_h)
    elif size is not None:
        pass
    else:
        print("请指定宽度，或 --max-width 与 --max-height，或 --by-height 与高度值")
        return
    for inp, name in collect_image_paths(args.input):
        out = os.path.join(args.output, name)
        try:
            img = Image.open(inp).convert('RGB')
            ow, oh = img.size
            if max_w is not None and max_h is not None:
                # 限制在最大宽高内，等比缩放
                scale = min(max_w / ow, max_h / oh, 1.0)
                if scale >= 1.0:
                    nw, nh = ow, oh
                else:
                    nw, nh = int(ow * scale), int(oh * scale)
            elif by_height:
                nh = size
                nw = int(ow * nh / oh)
            else:
                nw = size
                nh = int(oh * nw / ow)
            img = img.resize((nw, nh), Image.LANCZOS)
            img.save(out)
            print(f"已缩放 {name} -> {out}")
        except Exception as e:
            print(f"处理 {name} 失败: {e}")


def cmd_convert(args):
    """格式转换。输入可为文件或目录。"""
    ensure_dir(args.output)
    ext = args.format.lower().lstrip('.')
    for inp, name in collect_image_paths(args.input):
        base = os.path.splitext(name)[0]
        out = os.path.join(args.output, f"{base}.{ext}")
        try:
            with Image.open(inp) as img:
                if img.mode in ('RGBA', 'P') and ext in ('jpg', 'jpeg'):
                    img = img.convert('RGB')
                save_kw = {}
                if ext in ('jpg', 'jpeg'):
                    save_kw['quality'] = 90
                img.save(out, **save_kw)
            print(f"已转换 {name} -> {out}")
        except Exception as e:
            print(f"处理 {name} 失败: {e}")


def _position_xy(img_w, img_h, block_w, block_h, position):
    """根据 position 计算块在图片上的 (x,y) 左上角。position: left-top, right-top, left-bottom, right-bottom, center"""
    margin = 20
    pos = (position or 'right-bottom').lower().replace('-', '').replace('_', '')
    if pos == 'lefttop':
        return margin, margin
    if pos == 'righttop':
        return img_w - block_w - margin, margin
    if pos == 'leftbottom':
        return margin, img_h - block_h - margin
    if pos == 'rightbottom':
        return img_w - block_w - margin, img_h - block_h - margin
    if pos == 'center':
        return (img_w - block_w) // 2, (img_h - block_h) // 2
    return img_w - block_w - margin, img_h - block_h - margin


def _draw_text_watermark(img, text, font_size=24, opacity=180, position='right-bottom'):
    draw = ImageDraw.Draw(img, 'RGBA')
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except OSError:
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", font_size)
        except OSError:
            font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = _position_xy(img.width, img.height, tw + 8, th + 4, position)
    draw.rectangle((x - 4, y - 2, x + tw + 4, y + th + 2), fill=(0, 0, 0, opacity))
    draw.text((x, y), text, font=font, fill=(255, 255, 255, 255))
    return img


def cmd_watermark_text(args):
    ensure_dir(args.output)
    size = getattr(args, 'size', 24) or 24
    opacity = getattr(args, 'opacity', 180) or 180
    position = getattr(args, 'position', None) or 'right-bottom'
    text = args.text
    for inp, name in collect_image_paths(args.input):
        out = os.path.join(args.output, name)
        try:
            img = Image.open(inp).convert('RGBA')
            _draw_text_watermark(img, text, font_size=size, opacity=opacity, position=position)
            if out.lower().endswith(('.jpg', '.jpeg')):
                img = img.convert('RGB')
            img.save(out)
            print(f"已加水印 {name} -> {out}")
        except Exception as e:
            print(f"处理 {name} 失败: {e}")


def cmd_watermark_image(args):
    ensure_dir(args.output)
    wm_path = args.watermark_image
    opacity = getattr(args, 'opacity', 0.8) or 0.8
    position = getattr(args, 'position', None) or 'right-bottom'
    wm_w = getattr(args, 'wm_width', None) or 200
    wm_h = getattr(args, 'wm_height', None) or 80
    if not os.path.isfile(wm_path):
        print(f"水印图片不存在: {wm_path}")
        return
    wm = Image.open(wm_path).convert('RGBA')
    wm = wm.resize((min(int(wm_w), wm.width), min(int(wm_h), wm.height)))
    for inp, name in collect_image_paths(args.input):
        out = os.path.join(args.output, name)
        try:
            img = Image.open(inp).convert('RGBA')
            x, y = _position_xy(img.width, img.height, wm.width, wm.height, position)
            img.paste(wm, (x, y), wm)
            if out.lower().endswith(('.jpg', '.jpeg')):
                img = img.convert('RGB')
            img.save(out)
            print(f"已加水印 {name} -> {out}")
        except Exception as e:
            print(f"处理 {name} 失败: {e}")


def cmd_filter(args):
    ensure_dir(args.output)
    name_map = {
        'grayscale': lambda img: img.convert('L').convert('RGB'),
        'blur': lambda img: img.filter(ImageFilter.GaussianBlur(radius=2)),
        'sharpen': lambda img: img.filter(ImageFilter.SHARPEN),
        'contour': lambda img: img.filter(ImageFilter.CONTOUR),
        'emboss': lambda img: img.filter(ImageFilter.EMBOSS),
    }
    fn = name_map.get(args.filter_name.lower())
    if not fn:
        print("未知滤镜，可选: grayscale, blur, sharpen, contour, emboss")
        return
    for inp, name in collect_image_paths(args.input):
        out = os.path.join(args.output, name)
        try:
            img = Image.open(inp).convert('RGB')
            img = fn(img)
            img.save(out)
            print(f"已应用滤镜 {name} -> {out}")
        except Exception as e:
            print(f"处理 {name} 失败: {e}")


def cmd_crop_equal(args):
    """等分裁剪：row=横向等分，col=纵向等分。--prefix 时输出名为 前缀+序号"""
    ensure_dir(args.output)
    n = int(args.parts)
    direction = (args.direction or 'row').lower()
    prefix = (args.prefix or "").strip()
    counter = [0]  # 用列表以便闭包内自增

    def next_name(ext):
        counter[0] += 1
        return f"{prefix}{counter[0]}{ext}" if prefix else None

    pairs = collect_image_paths(args.input)
    if not pairs:
        print("未找到可处理的图片")
        return
    file_list = sorted(pairs, key=lambda x: x[1])
    for inp, name in file_list:
        base, ext = os.path.splitext(name)
        try:
            img = Image.open(inp).convert('RGB')
            w, h = img.size
            if direction == 'col':
                step = h // n
                for i in range(n):
                    top = i * step
                    bottom = (i + 1) * step if i < n - 1 else h
                    part = img.crop((0, top, w, bottom))
                    out_name = next_name(ext) if prefix else f"{base}_{i+1}{ext}"
                    out = os.path.join(args.output, out_name)
                    part.save(out)
                    print(f"已裁剪 {name} 第 {i+1}/{n} -> {out_name}")
            else:
                step = w // n
                for i in range(n):
                    left = i * step
                    right = (i + 1) * step if i < n - 1 else w
                    part = img.crop((left, 0, right, h))
                    out_name = next_name(ext) if prefix else f"{base}_{i+1}{ext}"
                    out = os.path.join(args.output, out_name)
                    part.save(out)
                    print(f"已裁剪 {name} 第 {i+1}/{n} -> {out_name}")
        except Exception as e:
            print(f"处理 {name} 失败: {e}")


def cmd_crop(args):
    """居中裁剪为固定宽高（封面/头像等）。输入可为文件或目录。"""
    ensure_dir(args.output)
    tw, th = int(args.width), int(args.height)
    for inp, name in collect_image_paths(args.input):
        out = os.path.join(args.output, name)
        try:
            img = Image.open(inp).convert('RGB')
            w, h = img.size
            if w < tw or h < th:
                # 先等比放大到至少覆盖 tw x th
                scale = max(tw / w, th / h)
                nw, nh = int(w * scale), int(h * scale)
                img = img.resize((nw, nh), Image.LANCZOS)
                w, h = img.size
            left = (w - tw) // 2
            top = (h - th) // 2
            img = img.crop((left, top, left + tw, top + th))
            img.save(out)
            print(f"已裁剪 {name} -> {out}")
        except Exception as e:
            print(f"处理 {name} 失败: {e}")


def cmd_rotate(args):
    """批量旋转 90/180/270 度。输入可为文件或目录。"""
    ensure_dir(args.output)
    angle = int(getattr(args, 'angle', 90))
    if angle not in (90, 180, 270):
        angle = 90
    expand = getattr(args, 'expand', True)
    for inp, name in collect_image_paths(args.input):
        out = os.path.join(args.output, name)
        try:
            img = Image.open(inp)
            if img.mode in ('RGBA', 'P'):
                img = img.convert('RGBA')
                out_img = img.rotate(-angle, expand=expand)
            else:
                img = img.convert('RGB')
                out_img = img.rotate(-angle, expand=expand)
            if out.lower().endswith(('.jpg', '.jpeg')):
                out_img = out_img.convert('RGB')
            out_img.save(out)
            print(f"已旋转 {name} -> {out}")
        except Exception as e:
            print(f"处理 {name} 失败: {e}")


def cmd_list(args):
    """列出目录或单张图片的尺寸、格式、文件大小。"""
    path = args.path
    if os.path.isfile(path):
        if not is_image(path):
            print("不是支持的图片文件")
            return
        pairs = [(path, os.path.basename(path))]
    elif os.path.isdir(path):
        pairs = sorted(collect_image_paths(path), key=lambda x: x[1])
    else:
        print("路径不存在")
        return
    if not pairs:
        print("未找到图片")
        return
    for inp, name in pairs:
        try:
            with Image.open(inp) as img:
                w, h = img.size
                mode = img.mode
                fmt = img.format or "?"
            size_bytes = os.path.getsize(inp)
            size_k = size_bytes / 1024
            print(f"{name}\t{w}x{h}\t{mode}\t{fmt}\t{size_k:.1f} KB")
        except Exception as e:
            print(f"{name}\t错误: {e}")


def cmd_rename_index(args):
    """按序号重命名 01、02、03..."""
    directory = args.directory
    output = getattr(args, 'output', None)
    files = [f for f in os.listdir(directory) if os.path.isfile(os.path.join(directory, f)) and is_image(f)]
    files.sort()
    out_dir = output or directory
    ensure_dir(out_dir)
    for i, f in enumerate(files, start=1):
        ext = os.path.splitext(f)[1]
        new_name = f"{i:02d}{ext}"
        src = os.path.join(directory, f)
        dst = os.path.join(out_dir, new_name)
        if src == dst:
            continue
        if output:
            shutil.copy2(src, dst)
            print(f"已复制并重命名 {f} -> {new_name}")
        else:
            os.rename(src, dst)
            print(f"已重命名 {f} -> {new_name}")


def cmd_rename_replace(args):
    """文件名关键字替换"""
    directory = args.directory
    old_kw = args.old_keyword
    new_kw = args.new_keyword
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if not os.path.isfile(path):
            continue
        new_name = name.replace(old_kw, new_kw)
        if new_name == name:
            continue
        dst = os.path.join(directory, new_name)
        os.rename(path, dst)
        print(f"已重命名 {name} -> {new_name}")


def main():
    parser = argparse.ArgumentParser(description="图片批量处理：压缩、尺寸、格式、水印、滤镜、等分裁剪、重命名")
    sub = parser.add_subparsers(dest='command', help='子命令')

    # compress
    p = sub.add_parser('compress', help='按质量压缩')
    p.add_argument('input', help='输入目录')
    p.add_argument('output', help='输出目录')
    p.add_argument('--quality', type=int, default=80, help='1-100，默认80')
    p.set_defaults(func=cmd_compress)

    # resize
    p = sub.add_parser('resize', help='等比缩放：按宽/按高/限制最大宽高')
    p.add_argument('input', help='输入目录或单张图片')
    p.add_argument('output', help='输出目录')
    p.add_argument('width', nargs='?', default=None, help='目标宽度(像素)；与 --by-height 联用时表示高度')
    p.add_argument('--by-height', action='store_true', help='按高度缩放，此时 width 参数表示高度')
    p.add_argument('--max-width', type=int, default=None, help='与 --max-height 同时指定时，缩放为不超过该宽高')
    p.add_argument('--max-height', type=int, default=None, help='与 --max-width 同时指定时，缩放为不超过该宽高')
    p.set_defaults(func=cmd_resize)

    # convert
    p = sub.add_parser('convert', help='格式转换')
    p.add_argument('input', help='输入目录')
    p.add_argument('output', help='输出目录')
    p.add_argument('format', help='目标格式，如 jpg, png, webp')
    p.set_defaults(func=cmd_convert)

    # watermark
    pw = sub.add_parser('watermark', help='加水印')
    pw_sub = pw.add_subparsers(dest='wm_type')
    pt = pw_sub.add_parser('text', help='文字水印')
    pt.add_argument('input', help='输入目录')
    pt.add_argument('output', help='输出目录')
    pt.add_argument('text', help='水印文字')
    pt.add_argument('--size', type=int, default=24, help='字体大小')
    pt.add_argument('--opacity', type=int, default=180, help='背景不透明度0-255')
    pt.add_argument('--position', default='right-bottom', help='位置: left-top, right-top, left-bottom, right-bottom, center')
    pt.set_defaults(func=cmd_watermark_text)
    pi = pw_sub.add_parser('image', help='图片水印')
    pi.add_argument('input', help='输入目录或单张图片')
    pi.add_argument('output', help='输出目录')
    pi.add_argument('watermark_image', help='水印图片路径')
    pi.add_argument('--opacity', type=float, default=0.8, help='0.0-1.0')
    pi.add_argument('--position', default='right-bottom', help='位置: left-top, right-top, left-bottom, right-bottom, center')
    pi.add_argument('--wm-width', type=int, default=200, help='水印显示宽度(像素)')
    pi.add_argument('--wm-height', type=int, default=80, help='水印显示高度(像素)')
    pi.set_defaults(func=cmd_watermark_image)

    # filter
    p = sub.add_parser('filter', help='应用滤镜')
    p.add_argument('input', help='输入目录')
    p.add_argument('output', help='输出目录')
    p.add_argument('filter_name', help='grayscale|blur|sharpen|contour|emboss')
    p.set_defaults(func=cmd_filter)

    # crop-equal
    p = sub.add_parser('crop-equal', help='等分裁剪')
    p.add_argument('input', help='输入目录或单张图片')
    p.add_argument('output', help='输出目录')
    p.add_argument('parts', help='等分份数')
    p.add_argument('--direction', default='row', choices=['row', 'col'], help='row=横向 col=纵向')
    p.add_argument('--prefix', default='', help='输出文件名前缀，如 招商 则输出 招商1.jpg 招商2.jpg ...')
    p.set_defaults(func=cmd_crop_equal)

    # crop：居中裁剪为固定宽高
    p = sub.add_parser('crop', help='居中裁剪为固定宽高(封面/头像)')
    p.add_argument('input', help='输入目录或单张图片')
    p.add_argument('output', help='输出目录')
    p.add_argument('width', type=int, help='目标宽度')
    p.add_argument('height', type=int, help='目标高度')
    p.set_defaults(func=cmd_crop)

    # rotate
    p = sub.add_parser('rotate', help='批量旋转 90/180/270 度')
    p.add_argument('input', help='输入目录或单张图片')
    p.add_argument('output', help='输出目录')
    p.add_argument('--angle', type=int, default=90, choices=[90, 180, 270], help='旋转角度，默认90')
    p.set_defaults(func=cmd_rotate)

    # list
    p = sub.add_parser('list', help='列出图片尺寸、格式、文件大小')
    p.add_argument('path', help='目录或单张图片路径')
    p.set_defaults(func=cmd_list)

    # rename
    pr = sub.add_parser('rename', help='批量重命名')
    pr_sub = pr.add_subparsers(dest='rename_type')
    pri = pr_sub.add_parser('index', help='按序号 01 02 03...')
    pri.add_argument('directory', help='目录')
    pri.add_argument('--output', help='输出目录，不填则原地重命名')
    pri.set_defaults(func=cmd_rename_index)
    prr = pr_sub.add_parser('replace', help='关键字替换')
    prr.add_argument('directory', help='目录')
    prr.add_argument('old_keyword', help='要替换的字符串')
    prr.add_argument('new_keyword', help='新字符串')
    prr.set_defaults(func=cmd_rename_replace)

    args = parser.parse_args()
    if not args.command or not getattr(args, 'func', None):
        parser.print_help()
        return
    args.func(args)


if __name__ == '__main__':
    main()
