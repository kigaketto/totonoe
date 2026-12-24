# 📌 全機能テスト
"""一時ファイルで各機能を実際に動かすunittest。"""

from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw  # noqa: E402

from kigaketto_totonoe.folder_diff import diff_folders  # noqa: E402
from kigaketto_totonoe.image_tools import convert_images, find_duplicates, mosaic_image  # noqa: E402
from kigaketto_totonoe.mojibake import decode_candidates  # noqa: E402
from kigaketto_totonoe.pdf_tools import extract_pages, merge_pdfs, rotate_pdf, split_pdf  # noqa: E402
from kigaketto_totonoe.privacy import detect_in_text, ocr_available, protect_screenshot  # noqa: E402
from kigaketto_totonoe.rename_tools import apply_renames, plan_renames, undo_renames  # noqa: E402
from kigaketto_totonoe.send_check import send_check  # noqa: E402


def _make_image(path: Path, size=(200, 100), color=(30, 120, 200)) -> Path:
    # 🖼️ テスト用画像を作る
    img = Image.new("RGB", size, color)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, size[0] // 2, size[1]], fill=(240, 240, 240))
    img.save(path)
    return path


class TotonoeTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # 📌 送信前チェック
    def test_send_check_image_exif(self) -> None:
        path = self.dir / "photo.jpg"
        img = Image.new("RGB", (50, 50), (255, 0, 0))
        exif = Image.Exif()
        exif[271] = "TestCamera"  # 💡 Make
        exif[272] = "Model X"  # 💡 Model
        img.save(path, exif=exif)
        notes = "\n".join(send_check(path))
        self.assertIn("EXIF", notes)
        self.assertIn("TestCamera", notes)

    def test_send_check_office_and_zip_and_text(self) -> None:
        docx = self.dir / "doc.docx"
        core = (
            '<?xml version="1.0"?><cp:coreProperties '
            'xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/">'
            "<dc:creator>山田太郎</dc:creator></cp:coreProperties>"
        )
        with zipfile.ZipFile(docx, "w") as zf:
            zf.writestr("docProps/core.xml", core)
            zf.writestr(".hidden", "x")
        notes = "\n".join(send_check(docx))
        self.assertIn("山田太郎", notes)
        self.assertIn("隠しファイル", notes)

        text = self.dir / "memo.txt"
        text.write_text("連絡先は taro@example.com です", encoding="utf-8")
        self.assertIn("メールアドレス", "\n".join(send_check(text)))

    def test_send_check_pdf_metadata(self) -> None:
        from pypdf import PdfWriter

        path = self.dir / "a.pdf"
        writer = PdfWriter()
        writer.add_blank_page(200, 200)
        writer.add_metadata({"/Author": "作成者名", "/Title": "題名"})
        with path.open("wb") as fh:
            writer.write(fh)
        notes = "\n".join(send_check(path))
        self.assertIn("作成者名", notes)

    # 📌 文字化け復元
    def test_mojibake_shift_jis(self) -> None:
        data = "これは日本語のテストです。東京は日本の首都です。".encode("cp932")
        candidates = decode_candidates(data)
        self.assertEqual(candidates[0].encoding, "cp932")
        self.assertIn("日本語", candidates[0].text)

    def test_mojibake_utf8(self) -> None:
        data = "これは日本語のテストです。明日も晴れるでしょう。".encode("utf-8")
        candidates = decode_candidates(data)
        self.assertEqual(candidates[0].encoding, "utf-8")

    # 📌 画像一括変換
    def test_image_convert_webp_resize(self) -> None:
        src = _make_image(self.dir / "in.png", size=(400, 200))
        results = convert_images([src], self.dir / "out", fmt="webp", max_width=100)
        self.assertEqual(len(results), 1)
        with Image.open(results[0]) as img:
            self.assertEqual(img.format, "WEBP")
            self.assertLessEqual(img.width, 100)

    def test_image_convert_target_kb_and_strip_exif(self) -> None:
        src = self.dir / "big.jpg"
        img = Image.new("RGB", (800, 600))
        draw = ImageDraw.Draw(img)
        for x in range(0, 800, 4):
            draw.line([(x, 0), (800 - x, 600)], fill=(x % 256, (x * 3) % 256, (x * 7) % 256))
        exif = Image.Exif()
        exif[271] = "SecretCamera"
        img.save(src, quality=95, exif=exif)
        results = convert_images([src], self.dir / "out", fmt="jpg", target_kb=30)
        self.assertLessEqual(results[0].stat().st_size, 30 * 1024)
        with Image.open(results[0]) as converted:
            self.assertFalse(dict(converted.getexif()))

    # 📌 似ている画像の重複検出
    def test_dup_images(self) -> None:
        a = _make_image(self.dir / "a.png", size=(200, 100))
        b = self.dir / "b.png"
        with Image.open(a) as img:
            img.resize((100, 50)).save(b)  # 💡 縮小版は似ているはず
        c = _make_image(self.dir / "c.png", size=(200, 100), color=(0, 0, 0))
        # 💡 cは左右反転させて別物にする
        with Image.open(c) as img:
            img.transpose(Image.FLIP_LEFT_RIGHT).save(c)
        groups = find_duplicates([a, b, c], threshold=10)
        flat = [sorted(p.name for p in g) for g in groups]
        self.assertIn(["a.png", "b.png"], flat)

    # 📌 PDF小道具
    def _make_pdf(self, name: str, pages: int) -> Path:
        from pypdf import PdfWriter

        path = self.dir / name
        writer = PdfWriter()
        for _ in range(pages):
            writer.add_blank_page(200, 300)
        with path.open("wb") as fh:
            writer.write(fh)
        return path

    def test_pdf_merge_split_extract_rotate(self) -> None:
        from pypdf import PdfReader

        a = self._make_pdf("a.pdf", 2)
        b = self._make_pdf("b.pdf", 3)
        merged = merge_pdfs([a, b], self.dir / "merged.pdf")
        self.assertEqual(len(PdfReader(str(merged)).pages), 5)

        parts = split_pdf(merged, self.dir / "parts")
        self.assertEqual(len(parts), 5)

        extracted = extract_pages(merged, self.dir / "ex.pdf", "2,4-5")
        self.assertEqual(len(PdfReader(str(extracted)).pages), 3)

        rotated = rotate_pdf(a, self.dir / "rot.pdf", 90, spec="1")
        reader = PdfReader(str(rotated))
        self.assertEqual(reader.pages[0].rotation, 90)
        self.assertEqual(reader.pages[1].rotation, 0)

    # 📌 ファイル名一括整形
    def test_rename_preview_apply_undo(self) -> None:
        for name in ("b.txt", "a.txt"):
            (self.dir / name).write_text(name, encoding="utf-8")
        plans = plan_renames(
            [self.dir / "a.txt", self.dir / "b.txt"],
            pattern="{date}_{n}_{name}", date="20261224",
        )
        self.assertEqual([p.new.name for p in plans], ["20261224_001_a.txt", "20261224_002_b.txt"])
        self.assertFalse(any(p.collision for p in plans))
        log = apply_renames(plans)
        self.assertTrue((self.dir / "20261224_001_a.txt").exists())
        self.assertEqual(undo_renames(log), 2)
        self.assertTrue((self.dir / "a.txt").exists())

    def test_rename_collision_and_replace(self) -> None:
        (self.dir / "x_old.txt").write_text("x", encoding="utf-8")
        (self.dir / "x_new.txt").write_text("y", encoding="utf-8")
        plans = plan_renames([self.dir / "x_old.txt"], replace=("old", "new"))
        self.assertTrue(plans[0].collision)
        with self.assertRaises(ValueError):
            apply_renames(plans)

    # 📌 スクショ個人情報対策
    def test_privacy_text_and_mosaic(self) -> None:
        findings = detect_in_text("メール taro@example.com / IP 192.168.0.1 / token ghp_" + "A" * 30)
        kinds = {f.kind for f in findings}
        self.assertIn("メールアドレス", kinds)
        self.assertIn("IPv4アドレス", kinds)
        self.assertIn("GitHubトークン", kinds)

        src = _make_image(self.dir / "shot.png", size=(100, 100))
        dst = mosaic_image(src, self.dir / "masked.png", [(0, 0, 50, 50)], block=10)
        self.assertTrue(dst.exists())
        # 💡 OCRが無い環境ではその旨が返ること
        _, notes = protect_screenshot(src, self.dir / "masked2.png", [(0, 0, 10, 10)], use_ocr=True)
        if not ocr_available():
            self.assertTrue(any("tesseract" in n for n in notes))

    # 📌 フォルダ差分
    def test_folder_diff(self) -> None:
        left, right = self.dir / "left", self.dir / "right"
        left.mkdir()
        right.mkdir()
        (left / "same.txt").write_text("same", encoding="utf-8")
        (right / "same.txt").write_text("same", encoding="utf-8")
        (left / "changed.txt").write_text("old!", encoding="utf-8")
        (right / "changed.txt").write_text("new!", encoding="utf-8")
        (left / "removed.txt").write_text("x", encoding="utf-8")
        (right / "added.txt").write_text("y", encoding="utf-8")
        diff = diff_folders(left, right)
        self.assertEqual(diff.added, ["added.txt"])
        self.assertEqual(diff.removed, ["removed.txt"])
        self.assertEqual(diff.changed, ["changed.txt"])
        self.assertEqual(diff.same, ["same.txt"])


if __name__ == "__main__":
    unittest.main()
