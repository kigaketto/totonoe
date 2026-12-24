# 📌 画像変換・重複検出・モザイク
"""Pillowによる画像の一括変換、dHash重複検出、矩形モザイク。"""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tiff", ".tif"}
_FORMATS = {"jpg": "JPEG", "jpeg": "JPEG", "png": "PNG", "webp": "WEBP", "bmp": "BMP"}


def _prepare(img: Image.Image, fmt: str) -> Image.Image:
    # 💡 JPEGは透過を持てないので白背景に合成する
    if fmt == "JPEG" and img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img, mask=img.split()[-1])
        return bg
    if fmt == "JPEG" and img.mode != "RGB":
        return img.convert("RGB")
    return img


def _encode(img: Image.Image, fmt: str, quality: int) -> bytes:
    # 💡 メモリ上で符号化して容量を測る
    buf = io.BytesIO()
    kwargs: dict = {}
    if fmt in ("JPEG", "WEBP"):
        kwargs["quality"] = quality
    if fmt == "PNG":
        kwargs["optimize"] = True
    img.save(buf, format=fmt, **kwargs)
    return buf.getvalue()


def convert_image(
    src: str | Path,
    dst: str | Path,
    *,
    fmt: str | None = None,
    max_width: int | None = None,
    max_height: int | None = None,
    quality: int = 85,
    target_kb: int | None = None,
    keep_exif: bool = False,
) -> Path:
    """画像1枚を変換する。EXIFは既定で除去し、目標容量があれば画質を調整する。"""
    src, dst = Path(src), Path(dst)
    out_fmt = _FORMATS.get((fmt or dst.suffix.lstrip(".")).lower())
    if out_fmt is None:
        raise ValueError(f"未対応の形式です: {fmt or dst.suffix}")
    with Image.open(src) as opened:
        exif = opened.info.get("exif") if keep_exif else None
        img = opened.copy()
    if max_width or max_height:
        img.thumbnail((max_width or img.width, max_height or img.height), Image.LANCZOS)
    img = _prepare(img, out_fmt)
    if target_kb is not None:
        data = _fit_target(img, out_fmt, target_kb * 1024)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    kwargs: dict = {}
    if out_fmt in ("JPEG", "WEBP"):
        kwargs["quality"] = quality
    if exif and out_fmt == "JPEG":
        kwargs["exif"] = exif
    img.save(dst, format=out_fmt, **kwargs)
    return dst


def _fit_target(img: Image.Image, fmt: str, target_bytes: int) -> bytes:
    # 💡 画質の二分探索で目標容量以下に収める。無理なら少しずつ縮小する
    current = img
    for _ in range(8):
        if fmt in ("JPEG", "WEBP"):
            lo, hi, best = 5, 95, None
            while lo <= hi:
                mid = (lo + hi) // 2
                data = _encode(current, fmt, mid)
                if len(data) <= target_bytes:
                    best = data
                    lo = mid + 1
                else:
                    hi = mid - 1
            if best is not None:
                return best
        else:
            data = _encode(current, fmt, 85)
            if len(data) <= target_bytes:
                return data
        # 💡 最低画質でも超える場合は寸法を落とす
        current = current.resize((max(1, int(current.width * 0.8)), max(1, int(current.height * 0.8))), Image.LANCZOS)
    return _encode(current, fmt, 5)


def convert_images(
    inputs: list[str | Path],
    out_dir: str | Path,
    *,
    fmt: str = "webp",
    max_width: int | None = None,
    max_height: int | None = None,
    quality: int = 85,
    target_kb: int | None = None,
    keep_exif: bool = False,
) -> list[Path]:
    """複数画像をまとめて変換し、出力パス一覧を返す。"""
    out_dir = Path(out_dir)
    results: list[Path] = []
    ext = ".jpg" if fmt.lower() in ("jpg", "jpeg") else f".{fmt.lower()}"
    for src in inputs:
        src = Path(src)
        dst = out_dir / (src.stem + ext)
        # 💡 同名衝突時は連番を付ける
        counter = 2
        while dst.exists() and not (src.exists() and dst.resolve() == src.resolve()):
            dst = out_dir / f"{src.stem}_{counter}{ext}"
            counter += 1
        results.append(
            convert_image(src, dst, fmt=fmt, max_width=max_width, max_height=max_height,
                          quality=quality, target_kb=target_kb, keep_exif=keep_exif)
        )
    return results


# 📌 dHashによる類似画像検出
def dhash(path: str | Path, hash_size: int = 8) -> int:
    """dHash（差分ハッシュ）を整数で返す。"""
    with Image.open(path) as img:
        small = img.convert("L").resize((hash_size + 1, hash_size), Image.LANCZOS)
        pixels = list(small.getdata())
    value = 0
    for row in range(hash_size):
        for col in range(hash_size):
            left = pixels[row * (hash_size + 1) + col]
            right = pixels[row * (hash_size + 1) + col + 1]
            value = (value << 1) | (1 if left > right else 0)
    return value


def hamming(a: int, b: int) -> int:
    """ハミング距離を返す。"""
    return bin(a ^ b).count("1")


def find_duplicates(paths: list[str | Path], threshold: int = 10) -> list[list[Path]]:
    """似ている画像をグループ化して返す。単独のものは含めない。"""
    hashed: list[tuple[Path, int]] = []
    for path in paths:
        path = Path(path)
        if path.suffix.lower() in IMAGE_EXTS:
            try:
                hashed.append((path, dhash(path)))
            except Exception:  # 💡 開けない画像は飛ばす
                continue
    parent = list(range(len(hashed)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(hashed)):
        for j in range(i + 1, len(hashed)):
            if hamming(hashed[i][1], hashed[j][1]) <= threshold:
                parent[find(i)] = find(j)
    groups: dict[int, list[Path]] = {}
    for i, (path, _) in enumerate(hashed):
        groups.setdefault(find(i), []).append(path)
    return [g for g in groups.values() if len(g) > 1]


def collect_images(target: str | Path) -> list[Path]:
    """ファイルまたはフォルダから画像パスを集める。"""
    target = Path(target)
    if target.is_dir():
        return sorted(p for p in target.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTS)
    return [target]


# 📌 矩形モザイク
def mosaic_image(
    src: str | Path,
    dst: str | Path,
    rects: list[tuple[int, int, int, int]],
    block: int = 12,
) -> Path:
    """指定矩形（x, y, 幅, 高さ）にモザイクをかけて保存する。"""
    src, dst = Path(src), Path(dst)
    with Image.open(src) as opened:
        img = opened.convert("RGB")
    for x, y, w, h in rects:
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(img.width, x + w), min(img.height, y + h)
        if x1 <= x0 or y1 <= y0:
            continue
        region = img.crop((x0, y0, x1, y1))
        small = region.resize((max(1, (x1 - x0) // block), max(1, (y1 - y0) // block)), Image.BOX)
        img.paste(small.resize((x1 - x0, y1 - y0), Image.NEAREST), (x0, y0))
    dst.parent.mkdir(parents=True, exist_ok=True)
    img.save(dst)
    return dst
