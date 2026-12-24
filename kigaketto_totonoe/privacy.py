# 📌 スクショ個人情報対策
"""テキストからの個人情報検出と、画像へのモザイク。OCRはtesseractがあれば連携する。"""

from __future__ import annotations

import csv
import io
import shutil
import subprocess
from pathlib import Path

from .image_tools import mosaic_image
from .patterns import Finding, detect_patterns


def detect_in_text(text: str) -> list[Finding]:
    """テキスト中の個人情報らしきパターンを検出する。"""
    return detect_patterns(text)


def ocr_available() -> bool:
    """tesseractコマンドが使えるかどうか。"""
    return shutil.which("tesseract") is not None


def ocr_detect_rects(image: str | Path) -> tuple[list[tuple[int, int, int, int]], list[str]]:
    """OCRで個人情報らしき単語の矩形を探す。使えない場合はその旨を返す。"""
    if not ocr_available():
        return [], ["tesseractが見つからないためOCR連携は行いませんでした（--rect で矩形指定してください）"]
    # 💡 追加依存を増やさないためtesseractコマンドのTSV出力を直接読む
    proc = subprocess.run(
        ["tesseract", str(image), "stdout", "--psm", "6", "tsv"],
        capture_output=True, text=True, timeout=120,
    )
    if proc.returncode != 0:
        return [], [f"tesseractの実行に失敗しました: {proc.stderr.strip()[:200]}"]
    rects: list[tuple[int, int, int, int]] = []
    notes: list[str] = []
    reader = csv.DictReader(io.StringIO(proc.stdout), delimiter="\t", quoting=csv.QUOTE_NONE)
    for row in reader:
        word = (row.get("text") or "").strip()
        if not word:
            continue
        findings = detect_patterns(word)
        if findings:
            try:
                rect = (int(row["left"]), int(row["top"]), int(row["width"]), int(row["height"]))
            except (KeyError, TypeError, ValueError):
                continue
            rects.append(rect)
            notes.append(f"OCR検出: {findings[0].kind}（{findings[0].masked}）")
    return rects, notes


def protect_screenshot(
    src: str | Path,
    dst: str | Path,
    rects: list[tuple[int, int, int, int]] | None = None,
    *,
    use_ocr: bool = False,
    block: int = 12,
) -> tuple[Path, list[str]]:
    """矩形指定（と任意でOCR検出）へモザイクをかけて保存する。"""
    notes: list[str] = []
    all_rects = list(rects or [])
    if use_ocr:
        ocr_rects, ocr_notes = ocr_detect_rects(src)
        all_rects.extend(ocr_rects)
        notes.extend(ocr_notes)
    if not all_rects:
        notes.append("モザイク対象の矩形がありません（そのままコピーします）")
    result = mosaic_image(src, dst, all_rects, block=block)
    return result, notes
