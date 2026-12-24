# 📌 コマンドライン入口
"""きがけっと ととのえのサブコマンド定義。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .folder_diff import diff_folders
from .image_tools import collect_images, convert_images, find_duplicates
from .mojibake import decode_candidates
from .pdf_tools import extract_pages, merge_pdfs, rotate_pdf, split_pdf
from .privacy import detect_in_text, protect_screenshot
from .rename_tools import UNDO_LOG_NAME, apply_renames, plan_renames, undo_renames
from .send_check import send_check


def _parse_rect(text: str) -> tuple[int, int, int, int]:
    # 💡 「x,y,幅,高さ」形式を受ける
    parts = [int(p) for p in text.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("矩形は x,y,幅,高さ で指定してください")
    return parts[0], parts[1], parts[2], parts[3]


def build_parser() -> argparse.ArgumentParser:
    """引数パーサを組み立てる。"""
    parser = argparse.ArgumentParser(
        prog="kigaketto-totonoe",
        description="きがけっと ととのえ — 気が利く道具を、ポケットに。ファイルまわりの小道具集。",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("send-check", help="ファイル送信前チェック")
    p.add_argument("paths", nargs="+")

    p = sub.add_parser("mojibake", help="文字化け復元候補を表示")
    p.add_argument("path")
    p.add_argument("--top", type=int, default=3)

    p = sub.add_parser("image-convert", help="画像一括変換")
    p.add_argument("inputs", nargs="+")
    p.add_argument("-o", "--out-dir", required=True)
    p.add_argument("--format", default="webp", choices=["webp", "jpg", "jpeg", "png", "bmp"])
    p.add_argument("--max-width", type=int)
    p.add_argument("--max-height", type=int)
    p.add_argument("--quality", type=int, default=85)
    p.add_argument("--target-kb", type=int)
    p.add_argument("--keep-exif", action="store_true", help="EXIFを残す（既定は除去）")

    p = sub.add_parser("dup-images", help="似ている画像の重複検出")
    p.add_argument("target", help="画像ファイルまたはフォルダ")
    p.add_argument("--threshold", type=int, default=10)

    p = sub.add_parser("pdf", help="PDF小道具")
    pdf_sub = p.add_subparsers(dest="pdf_command", required=True)
    q = pdf_sub.add_parser("merge", help="結合")
    q.add_argument("inputs", nargs="+")
    q.add_argument("-o", "--output", required=True)
    q = pdf_sub.add_parser("split", help="1ページずつ分割")
    q.add_argument("input")
    q.add_argument("-o", "--out-dir", required=True)
    q = pdf_sub.add_parser("extract", help="ページ抽出")
    q.add_argument("input")
    q.add_argument("--pages", required=True, help="例: 1,3-5")
    q.add_argument("-o", "--output", required=True)
    q = pdf_sub.add_parser("rotate", help="回転")
    q.add_argument("input")
    q.add_argument("--angle", type=int, default=90)
    q.add_argument("--pages", help="省略時は全ページ")
    q.add_argument("-o", "--output", required=True)

    p = sub.add_parser("rename", help="ファイル名一括整形（既定はプレビュー）")
    p.add_argument("target", help="対象フォルダ")
    p.add_argument("--pattern", default="{name}", help="{name} {n} {date} が使える")
    p.add_argument("--replace", nargs=2, metavar=("旧", "新"))
    p.add_argument("--number-start", type=int, default=1)
    p.add_argument("--number-digits", type=int, default=3)
    p.add_argument("--date", help="YYYYMMDD形式で固定する")
    p.add_argument("--mtime-date", action="store_true", help="各ファイルの更新日を使う")
    p.add_argument("--apply", action="store_true", help="実際に適用する")

    p = sub.add_parser("rename-undo", help="リネームを取り消す")
    p.add_argument("target", help="対象フォルダまたは取り消しログ")

    p = sub.add_parser("privacy", help="スクショ個人情報対策")
    p.add_argument("--text", help="検出したいテキスト")
    p.add_argument("--image", help="モザイクをかける画像")
    p.add_argument("-o", "--output", help="モザイク後の出力先")
    p.add_argument("--rect", action="append", type=_parse_rect, default=[], help="x,y,幅,高さ（複数可）")
    p.add_argument("--ocr", action="store_true", help="tesseractがあればOCR検出も行う")
    p.add_argument("--block", type=int, default=12)

    p = sub.add_parser("folder-diff", help="フォルダ差分")
    p.add_argument("left")
    p.add_argument("right")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI本体。終了コードを返す。"""
    args = build_parser().parse_args(argv)
    try:
        if args.command == "send-check":
            for path in args.paths:
                print(f"== {path}")
                for note in send_check(path):
                    print(f"  {note}")
        elif args.command == "mojibake":
            data = Path(args.path).read_bytes()
            for cand in decode_candidates(data, top=args.top):
                preview = cand.text[:200].replace("\n", " ")
                print(f"[{cand.encoding}] スコア {cand.score} 置換文字 {cand.errors}件: {preview}")
        elif args.command == "image-convert":
            inputs: list[Path] = []
            for item in args.inputs:
                inputs.extend(collect_images(item))
            results = convert_images(
                inputs, args.out_dir, fmt=args.format, max_width=args.max_width,
                max_height=args.max_height, quality=args.quality,
                target_kb=args.target_kb, keep_exif=args.keep_exif,
            )
            for result in results:
                print(f"変換: {result}（{result.stat().st_size}バイト）")
        elif args.command == "dup-images":
            groups = find_duplicates(collect_images(args.target), threshold=args.threshold)
            if not groups:
                print("似ている画像のグループは見つかりませんでした")
            for index, group in enumerate(groups, start=1):
                print(f"グループ{index}:")
                for path in group:
                    print(f"  {path}")
        elif args.command == "pdf":
            if args.pdf_command == "merge":
                print(f"結合: {merge_pdfs(args.inputs, args.output)}")
            elif args.pdf_command == "split":
                for result in split_pdf(args.input, args.out_dir):
                    print(f"分割: {result}")
            elif args.pdf_command == "extract":
                print(f"抽出: {extract_pages(args.input, args.output, args.pages)}")
            elif args.pdf_command == "rotate":
                print(f"回転: {rotate_pdf(args.input, args.output, args.angle, args.pages)}")
        elif args.command == "rename":
            target = Path(args.target)
            files = sorted(p for p in target.iterdir() if p.is_file() and p.name != UNDO_LOG_NAME)
            plans = plan_renames(
                files, pattern=args.pattern,
                replace=tuple(args.replace) if args.replace else None,
                number_start=args.number_start, number_digits=args.number_digits,
                date=args.date, use_mtime_date=args.mtime_date,
            )
            for plan in plans:
                mark = " ⚠️衝突" if plan.collision else ""
                print(f"{plan.old.name} -> {plan.new.name}{mark}")
            if args.apply:
                log = apply_renames(plans)
                print(f"適用しました。取り消しログ: {log}")
            else:
                print("（プレビューのみ。適用するには --apply）")
        elif args.command == "rename-undo":
            target = Path(args.target)
            log = target / UNDO_LOG_NAME if target.is_dir() else target
            print(f"{undo_renames(log)}件を元に戻しました")
        elif args.command == "privacy":
            if args.text:
                findings = detect_in_text(args.text)
                if not findings:
                    print("個人情報らしきパターンは見つかりませんでした")
                for finding in findings:
                    print(f"⚠️ {finding.kind}: {finding.masked}")
            if args.image:
                if not args.output:
                    print("--image には -o/--output が必要です", file=sys.stderr)
                    return 2
                result, notes = protect_screenshot(
                    args.image, args.output, args.rect, use_ocr=args.ocr, block=args.block
                )
                for note in notes:
                    print(note)
                print(f"保存: {result}")
            if not args.text and not args.image:
                print("--text か --image を指定してください", file=sys.stderr)
                return 2
        elif args.command == "folder-diff":
            diff = diff_folders(args.left, args.right)
            for label, items in (("追加（右のみ）", diff.added), ("削除（左のみ）", diff.removed),
                                 ("変更", diff.changed)):
                print(f"{label}: {len(items)}件")
                for item in items:
                    print(f"  {item}")
            print(f"同一: {len(diff.same)}件")
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
