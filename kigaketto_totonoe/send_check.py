# 📌 ファイル送信前チェック
"""送信前に、メタデータや個人情報らしき痕跡が残っていないか検査する。"""

from __future__ import annotations

import zipfile
from pathlib import Path
from xml.etree import ElementTree

from .patterns import detect_patterns

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".tiff", ".tif", ".heic"}
OFFICE_EXTS = {".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp"}
TEXT_EXTS = {".txt", ".md", ".csv", ".json", ".log", ".xml", ".html", ".py", ".js", ".ts"}
HIDDEN_NAMES = {".ds_store", "thumbs.db", "desktop.ini"}


def _check_image(path: Path, notes: list[str]) -> None:
    # 🖼️ 画像のEXIFを検査する
    try:
        from PIL import Image
        from PIL.ExifTags import GPSTAGS, TAGS
    except ImportError:
        notes.append("Pillowが無いためEXIF検査をスキップしました")
        return
    try:
        with Image.open(path) as img:
            exif = img.getexif()
            if not exif:
                notes.append("EXIF: なし")
                return
            for tag_id, value in exif.items():
                name = TAGS.get(tag_id, str(tag_id))
                if name == "GPSInfo":
                    gps = {GPSTAGS.get(k, str(k)): v for k, v in dict(value).items()} if isinstance(value, dict) else value
                    notes.append(f"⚠️ EXIF GPS情報あり: {gps}")
                else:
                    notes.append(f"⚠️ EXIF {name}: {value}")
            # 💡 PNG等のテキストチャンクも痕跡になる
            for key, value in getattr(img, "text", {}).items() if hasattr(img, "text") else []:
                notes.append(f"⚠️ 画像テキスト情報 {key}: {value}")
    except Exception as exc:  # 💡 壊れた画像でも検査全体は止めない
        notes.append(f"画像を開けませんでした: {exc}")


def _check_office(path: Path, notes: list[str]) -> None:
    # 📄 Office文書はzip内のプロパティXMLを解析する
    targets = ("docProps/core.xml", "docProps/app.xml", "docProps/custom.xml", "meta.xml")
    try:
        with zipfile.ZipFile(path) as zf:
            names = zf.namelist()
            for target in targets:
                if target not in names:
                    continue
                root = ElementTree.fromstring(zf.read(target))
                for elem in root.iter():
                    if elem.text and elem.text.strip():
                        tag = elem.tag.rsplit("}", 1)[-1]
                        notes.append(f"⚠️ 文書プロパティ {tag}: {elem.text.strip()}")
            _check_zip_entries(names, notes)
    except (zipfile.BadZipFile, ElementTree.ParseError) as exc:
        notes.append(f"Office文書を解析できませんでした: {exc}")


def _check_zip_entries(names: list[str], notes: list[str]) -> None:
    # 🗜️ zip内の隠しファイルと怪しいファイル名を検査する
    for name in names:
        base = Path(name).name
        if base.startswith(".") or base.lower() in HIDDEN_NAMES or "__MACOSX" in name:
            notes.append(f"⚠️ 隠しファイルらしきもの: {name}")
        for finding in detect_patterns(name):
            notes.append(f"⚠️ ファイル名に{finding.kind}: {name}（{finding.masked}）")


def _check_pdf(path: Path, notes: list[str]) -> None:
    # 📕 PDFメタデータを検査する
    try:
        from pypdf import PdfReader
    except ImportError:
        notes.append("pypdfが無いためPDFメタデータ検査をスキップしました")
        return
    try:
        reader = PdfReader(str(path))
        meta = reader.metadata
        if not meta:
            notes.append("PDFメタデータ: なし")
            return
        for key, value in meta.items():
            if value:
                notes.append(f"⚠️ PDFメタデータ {key}: {value}")
    except Exception as exc:  # 💡 暗号化PDF等でも止めない
        notes.append(f"PDFを開けませんでした: {exc}")


def send_check(path: str | Path) -> list[str]:
    """ファイル1件を検査し、注意点の一覧を返す。問題が無ければその旨を返す。"""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"ファイルがありません: {path}")
    notes: list[str] = []
    # 💡 ファイル名自体に個人情報が入っていることがある
    for finding in detect_patterns(path.name):
        notes.append(f"⚠️ ファイル名に{finding.kind}: {finding.masked}")
    ext = path.suffix.lower()
    if ext in IMAGE_EXTS:
        _check_image(path, notes)
    elif ext in OFFICE_EXTS:
        _check_office(path, notes)
    elif ext == ".pdf":
        _check_pdf(path, notes)
    elif ext == ".zip":
        try:
            with zipfile.ZipFile(path) as zf:
                _check_zip_entries(zf.namelist(), notes)
        except zipfile.BadZipFile as exc:
            notes.append(f"ZIPを開けませんでした: {exc}")
    if ext in TEXT_EXTS or path.stat().st_size < 1_000_000 and ext not in IMAGE_EXTS | OFFICE_EXTS | {".pdf", ".zip"}:
        # 💡 テキストとして読める範囲で本文も検査する
        try:
            text = path.read_bytes()[:2_000_000].decode("utf-8", errors="ignore")
            for finding in detect_patterns(text):
                notes.append(f"⚠️ 本文に{finding.kind}: {finding.masked}")
        except OSError as exc:
            notes.append(f"本文を読めませんでした: {exc}")
    if not notes:
        notes.append("✅ 特に注意点は見つかりませんでした")
    return notes
