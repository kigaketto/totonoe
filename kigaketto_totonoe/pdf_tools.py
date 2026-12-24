# 📌 PDF小道具
"""pypdfによる結合・分割・回転・ページ抽出。"""

from __future__ import annotations

from pathlib import Path


def _reader_writer():
    # 💡 pypdfが無い環境でも他機能は使えるよう遅延importする
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError as exc:
        raise RuntimeError("pypdfが必要です。pip install pypdf で導入してください") from exc
    return PdfReader, PdfWriter


def parse_page_spec(spec: str, total: int) -> list[int]:
    """「1,3-5」形式（1始まり）を0始まりのページ番号一覧へ変換する。"""
    pages: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            start, end = int(start_s), int(end_s)
            if start > end:
                start, end = end, start
            pages.extend(range(start, end + 1))
        else:
            pages.append(int(part))
    result: list[int] = []
    for page in pages:
        if not 1 <= page <= total:
            raise ValueError(f"ページ番号が範囲外です: {page}（全{total}ページ）")
        if page - 1 not in result:
            result.append(page - 1)
    if not result:
        raise ValueError("ページが指定されていません")
    return result


def merge_pdfs(inputs: list[str | Path], output: str | Path) -> Path:
    """複数PDFを指定順に結合する。"""
    PdfReader, PdfWriter = _reader_writer()
    writer = PdfWriter()
    for src in inputs:
        reader = PdfReader(str(src))
        for page in reader.pages:
            writer.add_page(page)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


def split_pdf(src: str | Path, out_dir: str | Path) -> list[Path]:
    """PDFを1ページずつのファイルへ分割する。"""
    PdfReader, PdfWriter = _reader_writer()
    src, out_dir = Path(src), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    reader = PdfReader(str(src))
    results: list[Path] = []
    for index, page in enumerate(reader.pages, start=1):
        writer = PdfWriter()
        writer.add_page(page)
        dst = out_dir / f"{src.stem}_p{index:03d}.pdf"
        with dst.open("wb") as fh:
            writer.write(fh)
        results.append(dst)
    return results


def extract_pages(src: str | Path, output: str | Path, spec: str) -> Path:
    """指定ページだけを抽出して保存する。"""
    PdfReader, PdfWriter = _reader_writer()
    reader = PdfReader(str(src))
    writer = PdfWriter()
    for index in parse_page_spec(spec, len(reader.pages)):
        writer.add_page(reader.pages[index])
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


def rotate_pdf(src: str | Path, output: str | Path, angle: int, spec: str | None = None) -> Path:
    """指定ページ（省略時は全ページ）を回転する。角度は90の倍数。"""
    if angle % 90 != 0:
        raise ValueError("回転角度は90の倍数で指定してください")
    PdfReader, PdfWriter = _reader_writer()
    reader = PdfReader(str(src))
    targets = set(parse_page_spec(spec, len(reader.pages))) if spec else set(range(len(reader.pages)))
    writer = PdfWriter()
    for index, page in enumerate(reader.pages):
        if index in targets:
            page.rotate(angle)
        writer.add_page(page)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output
