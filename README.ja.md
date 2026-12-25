# きがけっと ととのえ（Kigaketto Totonoe）

[English](README.md) | [日本語](README.ja.md)

気が利く道具を、ポケットに。

ファイルまわりの「ちょっと困った」を1つのCLIにまとめた小道具集です。アカウント不要・通信なしで、すべて手元のPCで完結します。

## できること

| サブコマンド | 内容 |
|---|---|
| `send-check` | ファイル送信前チェック（画像EXIF、Office文書プロパティ、PDFメタデータ、ZIP内隠しファイル、個人情報らしきパターン） |
| `mojibake` | 文字化け復元（Shift_JIS／UTF-8／EUC-JP等の候補を日本語らしさで順位付け） |
| `image-convert` | 画像一括変換（リサイズ、WebP等の形式変換、EXIF除去、目標容量KBへの画質調整） |
| `dup-images` | 似ている画像の重複検出（dHash＋ハミング距離でグループ化） |
| `pdf` | PDF小道具（`merge` 結合／`split` 分割／`extract` ページ抽出／`rotate` 回転） |
| `rename` / `rename-undo` | ファイル名一括整形（連番・日付・置換、プレビュー、衝突検出、取り消しログ） |
| `privacy` | スクショ個人情報対策（テキスト検出＋指定矩形モザイク。tesseractがあればOCR連携） |
| `folder-diff` | フォルダ差分（追加／削除／変更をサイズ・ハッシュで一覧化） |

## クイックスタート

要件: Python 3.12、依存は Pillow と pypdf のみです。

```bash
pip install -r requirements.txt
python -m kigaketto_totonoe --help
```

## 使い方

```bash
# 送信前に痕跡チェック
python -m kigaketto_totonoe send-check photo.jpg report.docx

# 文字化けしたテキストの候補表示
python -m kigaketto_totonoe mojibake memo.txt

# 画像を幅800px以下・100KB以下のWebPへ一括変換（EXIF除去）
python -m kigaketto_totonoe image-convert ./photos -o ./out --format webp --max-width 800 --target-kb 100

# 似ている画像を探す
python -m kigaketto_totonoe dup-images ./photos

# PDF結合・抽出・回転・分割
python -m kigaketto_totonoe pdf merge a.pdf b.pdf -o merged.pdf
python -m kigaketto_totonoe pdf extract merged.pdf --pages 1,3-5 -o part.pdf
python -m kigaketto_totonoe pdf rotate a.pdf --angle 90 --pages 1 -o rotated.pdf
python -m kigaketto_totonoe pdf split merged.pdf -o ./pages

# ファイル名整形（まずプレビュー、--apply で適用、rename-undo で戻す）
python -m kigaketto_totonoe rename ./photos --pattern "{date}_{n}_{name}"
python -m kigaketto_totonoe rename ./photos --pattern "{date}_{n}_{name}" --apply
python -m kigaketto_totonoe rename-undo ./photos

# スクショの指定範囲へモザイク／テキスト検出
python -m kigaketto_totonoe privacy --image shot.png -o masked.png --rect 100,50,300,40
python -m kigaketto_totonoe privacy --text "連絡先は taro@example.com です"

# フォルダ差分
python -m kigaketto_totonoe folder-diff ./before ./after
```

## 制限

- OCR連携は `tesseract` コマンドがインストールされている場合のみ動きます。無い環境では `--rect` による矩形指定モザイクとテキスト検出のみ使えます（OCRは必須ではありません）。
- 個人情報パターン検出は正規表現ベースの目安です。検出漏れ・誤検出があり得るため、最終確認は目視で行ってください。
- 目標容量への調整はJPEG／WebPでは画質調整、それ以外の形式では縮小で対応します。極端に小さい目標では画質・寸法が大きく落ちます。
- PDFの回転は90度単位のみです。暗号化PDFは開けない場合があります。
- Office文書プロパティ検査は docProps 配下のXML（ODFは meta.xml）のみ対象で、本文中の個人情報は検査しません。
- リネームの取り消しログは対象フォルダ直下の `.kigaketto-rename-undo.json` に保存されます（上書きされます）。

## 開発・テスト

```bash
python -m unittest discover -s tests -v
```

## ライセンス

MIT License（`LICENSE` 参照）。
