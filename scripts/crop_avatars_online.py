import os
import sys
import time
import base64
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

import requests
from PIL import Image

"""
使用百度智能云【人脸检测】在线模型，批量识别人像并裁剪为「肩部以上头像」。

优点：
- 国内服务、免费额度
- 在线大模型推理，无需本地安装复杂依赖

使用前准备（必读）：
1. 注册百度智能云：https://cloud.baidu.com
2. 控制台中开通「人脸识别」服务，创建一个应用，拿到：
   - API Key
   - Secret Key
3. 在 Windows 配置环境变量（管理员 PowerShell）：
   setx BAIDU_API_KEY "你的APIKey" /M
   setx BAIDU_SECRET_KEY "你的SecretKey" /M
   重新打开终端使其生效。

运行示例（在 e:\\Skills\\image-cover 下）：
    python scripts/crop_avatars_online.py --input images --output avatars --size 512

参数说明：
    --input   输入图片目录（递归处理）
    --output  输出头像目录（自动创建）
    --size    输出头像统一缩放为 size x size（默认 512；设为 0 则按裁剪原始尺寸）
"""

BAIDU_TOKEN_URL = "https://aip.baidubce.com/oauth/2.0/token"
BAIDU_FACE_DETECT_URL = "https://aip.baidubce.com/rest/2.0/face/v3/detect"

# 这里的两个值是你已经填在代码里的实际 API Key / Secret Key
# 同时也兼容通过环境变量 BAIDU_API_KEY / BAIDU_SECRET_KEY 进行覆盖
BAIDU_API_KEY = "BAIDU_API_KEY"
BAIDU_SECRET_KEY = "BAIDU_SECRET_KEY"

_baidu_access_token: Optional[str] = None
_baidu_token_expire_at: float = 0.0  # epoch seconds


def _get_baidu_keys() -> Tuple[str, str]:
    """
    优先从环境变量 BAIDU_API_KEY / BAIDU_SECRET_KEY 读取；
    若未设置，则回退到代码中内置的 BAIDU_API_KEY / BAIDU_SECRET_KEY。
    """
    api_key = os.environ.get("BAIDU_API_KEY") or BAIDU_API_KEY
    secret_key = os.environ.get("BAIDU_SECRET_KEY") or BAIDU_SECRET_KEY

    if not api_key or not secret_key:
        print(
            "错误：未找到可用的百度智能云人脸识别 API Key / Secret Key。\n"
            "请在代码中填写 BAIDU_API_KEY / BAIDU_SECRET_KEY，"
            "或通过环境变量 BAIDU_API_KEY / BAIDU_SECRET_KEY 进行配置。"
        )
        sys.exit(1)

    return api_key, secret_key


def get_baidu_access_token() -> str:
    """
    从百度获取 access_token，并做简单缓存，避免每张图片都请求一次 token。
    """
    global _baidu_access_token, _baidu_token_expire_at

    now = time.time()
    if _baidu_access_token and now < _baidu_token_expire_at - 60:
        return _baidu_access_token

    api_key, secret_key = _get_baidu_keys()

    params = {
        "grant_type": "client_credentials",
        "client_id": api_key,
        "client_secret": secret_key,
    }

    try:
        resp = requests.post(BAIDU_TOKEN_URL, params=params, timeout=10)
    except Exception as e:  # noqa: BLE001
        print(f"获取百度 access_token 请求失败：{e}")
        sys.exit(1)

    if not resp.ok:
        print(f"获取百度 access_token 失败：HTTP {resp.status_code} - {resp.text[:200]}")
        sys.exit(1)

    try:
        data = resp.json()
    except Exception as e:  # noqa: BLE001
        print(f"解析 access_token 返回 JSON 失败：{e}")
        sys.exit(1)

    if "access_token" not in data:
        print(f"access_token 返回异常：{data}")
        sys.exit(1)

    token = data["access_token"]
    expires_in = data.get("expires_in", 30 * 24 * 3600)  # 缺省 30 天
    _baidu_access_token = token
    _baidu_token_expire_at = now + float(expires_in)

    return token


def baidu_face_detect(image_bytes: bytes, max_face_num: int = 5) -> List[Dict[str, Any]]:
    """
    调用百度【人脸检测】API，返回人脸列表（含位置信息）。
    """
    token = get_baidu_access_token()
    url = f"{BAIDU_FACE_DETECT_URL}?access_token={token}"

    image_b64 = base64.b64encode(image_bytes).decode("utf-8")

    payload = {
        "image": image_b64,
        "image_type": "BASE64",
        "face_field": "quality",
        "max_face_num": max_face_num,
        "face_type": "LIVE",
    }

    headers = {"Content-Type": "application/json"}

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
    except Exception as e:  # noqa: BLE001
        print(f"调用百度人脸检测失败（请求异常）：{e}")
        return []

    try:
        data = resp.json()
    except Exception as e:  # noqa: BLE001
        print(f"解析百度人脸检测 JSON 失败：{e}")
        return []

    if data.get("error_code") != 0:
        print(f"百度人脸检测返回错误：{data.get('error_msg')} (code={data.get('error_code')})")
        return []

    result = data.get("result") or {}
    faces = result.get("face_list") or []
    return faces


def pick_main_face(faces: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """
    从多个人脸中选面积最大的那一张，作为主要人物。
    """
    if not faces:
        return None

    def area(face: Dict[str, Any]) -> float:
        loc = face.get("location") or {}
        return float(loc.get("width", 0.0)) * float(loc.get("height", 0.0))

    return max(faces, key=area)


def compute_head_shoulders_box(
    img_width: int,
    img_height: int,
    face_location: Dict[str, Any],
    top_extra_ratio: float = 0.3,
    bottom_extra_ratio: float = 1.2,
    side_ratio: float = 0.6,
    make_square: bool = True,
) -> Tuple[int, int, int, int]:
    """
    根据【人脸框】估算「头+肩部」框。

    face_location:
        left, top, width, height 为像素坐标（百度返回）。
    策略：
        - 在人脸框上方多留 top_extra_ratio * face_h
        - 在人脸框下方延伸 bottom_extra_ratio * face_h（大致到肩部）
        - 左右以人脸中心为参考，左右各扩 side_ratio * face_w
        - 可选：再调整为正方形框，便于做头像
    """
    left = float(face_location.get("left", 0.0))
    top = float(face_location.get("top", 0.0))
    width = float(face_location.get("width", 0.0))
    height = float(face_location.get("height", 0.0))

    if width <= 0 or height <= 0:
        return 0, 0, img_width, img_height

    face_center_x = left + width / 2.0

    # 上边界：稍微高于人脸框 top
    box_top = top - top_extra_ratio * height
    # 下边界：往下延伸到胸口/肩部附近
    box_bottom = top + height + bottom_extra_ratio * height

    # 左右边界：以人脸为中心左右扩展
    half_w = (0.5 + side_ratio) * width
    box_left = face_center_x - half_w
    box_right = face_center_x + half_w

    # 限制在图片内
    box_left = max(0.0, box_left)
    box_top = max(0.0, box_top)
    box_right = min(float(img_width), box_right)
    box_bottom = min(float(img_height), box_bottom)

    if make_square:
        # 再调整为正方形框，以中心点为基准
        cx = (box_left + box_right) / 2.0
        cy = (box_top + box_bottom) / 2.0
        half_size = max(box_right - box_left, box_bottom - box_top) / 2.0

        box_left = cx - half_size
        box_right = cx + half_size
        box_top = cy - half_size
        box_bottom = cy + half_size

        # 如果越界则整体平移回图片内部
        if box_left < 0:
            shift = -box_left
            box_left += shift
            box_right += shift
        if box_top < 0:
            shift = -box_top
            box_top += shift
            box_bottom += shift
        if box_right > img_width:
            shift = box_right - img_width
            box_left -= shift
            box_right -= shift
        if box_bottom > img_height:
            shift = box_bottom - img_height
            box_top -= shift
            box_bottom -= shift

        # 再做一次边界限制
        box_left = max(0.0, box_left)
        box_top = max(0.0, box_top)
        box_right = min(float(img_width), box_right)
        box_bottom = min(float(img_height), box_bottom)

    return int(round(box_left)), int(round(box_top)), int(round(box_right)), int(round(box_bottom))


def process_image(
    src_path: Path,
    dst_dir: Path,
    output_size: int,
) -> bool:
    """
    处理单张图片：调用百度人脸检测，裁剪出「肩部以上」头像并保存。
    """
    try:
        with src_path.open("rb") as f:
            img_bytes = f.read()
    except Exception as e:  # noqa: BLE001
        print(f"读取图片失败：{src_path} - {e}")
        return False

    faces = baidu_face_detect(img_bytes)
    if not faces:
        print(f"未检测到人脸：{src_path}")
        return False

    main_face = pick_main_face(faces)
    if not main_face:
        print(f"未找到主要人脸：{src_path}")
        return False

    location = main_face.get("location") or {}
    try:
        img = Image.open(src_path).convert("RGB")
    except Exception as e:  # noqa: BLE001
        print(f"Pillow 打开图片失败：{src_path} - {e}")
        return False

    left, top, right, bottom = compute_head_shoulders_box(
        img.width,
        img.height,
        location,
    )

    if right <= left or bottom <= top:
        print(f"计算得到的裁剪框无效：{src_path} - {(left, top, right, bottom)}")
        return False

    cropped = img.crop((left, top, right, bottom))

    if output_size > 0:
        cropped = cropped.resize((output_size, output_size), Image.LANCZOS)

    dst_dir.mkdir(parents=True, exist_ok=True)
    dst_path = dst_dir / src_path.name
    dst_path = dst_path.with_suffix(".jpg")

    try:
        cropped.save(dst_path, format="JPEG", quality=95)
        print(f"已生成头像：{dst_path}")
        return True
    except Exception as e:  # noqa: BLE001
        print(f"保存头像失败：{dst_path} - {e}")
        return False


def iter_images(input_dir: Path) -> List[Path]:
    exts = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
    files = [
        p for p in input_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in exts
    ]
    return sorted(files)


def main(argv: Optional[List[str]] = None) -> None:
    import argparse

    parser = argparse.ArgumentParser(
        description="使用百度智能云【人脸检测】在线模型，批量裁剪肩部以上头像。",
    )
    parser.add_argument(
        "--input",
        required=True,
        help="输入图片目录（包含多张人物照片）",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="输出头像目录（将自动创建）",
    )
    parser.add_argument(
        "--size",
        type=int,
        default=512,
        help="输出头像尺寸（size x size，默认 512，设为 0 则保持原始裁剪尺寸）",
    )

    args = parser.parse_args(argv)

    input_dir = Path(args.input).expanduser().resolve()
    output_dir = Path(args.output).expanduser().resolve()

    if not input_dir.exists() or not input_dir.is_dir():
        print(f"输入目录不存在或不是目录：{input_dir}")
        sys.exit(1)

    images = iter_images(input_dir)
    if not images:
        print(f"在目录中未找到图片文件：{input_dir}")
        sys.exit(1)

    print(f"共找到 {len(images)} 张图片，开始处理……")

    success = 0
    for idx, img_path in enumerate(images, start=1):
        print(f"[{idx}/{len(images)}] 处理：{img_path}")
        if process_image(img_path, output_dir, args.size):
            success += 1

    print(f"完成。成功生成头像 {success} 张，失败 {len(images) - success} 张。")


if __name__ == "__main__":
    main()

