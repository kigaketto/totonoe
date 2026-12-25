# 変更履歴

## [Unreleased]

- READMEを英日二本立てにした（README.md / README.ja.md）。

- CIに最小権限・同時実行制御（キャンセルはPRのみ）・タイムアウト、テスト0件素通り防止、秘密情報とブランド表記の混入スキャン（検出値はログへ出さない）、Dependabot（週次）を追加。
- Releaseはタグ形式とタグrefへの限定、チェックアウト先とタグの一致、版表記の追随とCHANGELOG節の事前確認、成果物欠落時の失敗、既存Releaseの上書き禁止、同時実行制御とタイムアウトを追加。
- Python 3.12／3.13／3.14で検証し、全ファイルの構文確認と、pyproject.tomlとrequirements.txtの依存宣言の一致確認を追加。

## v0.1.0（2026-12-24）

きがけっと ととのえ（Kigaketto Totonoe）初版。気が利く道具を、ポケットに。

- `send-check`: ファイル送信前チェック（画像EXIF、Office文書プロパティ、PDFメタデータ、ZIP内隠しファイル、個人情報らしきパターン）
- `mojibake`: 文字化け復元候補の提示（Shift_JIS／UTF-8／EUC-JP等、日本語らしさスコア順）
- `image-convert`: 画像一括変換（リサイズ、形式変換、EXIF除去、目標容量KBへの画質調整）
- `dup-images`: dHash＋ハミング距離による似ている画像のグループ化
- `pdf`: 結合・分割・回転・ページ抽出
- `rename` / `rename-undo`: ファイル名一括整形（プレビュー、衝突検出、取り消しログ）
- `privacy`: テキスト個人情報検出＋矩形モザイク（tesseractがあればOCR連携）
- `folder-diff`: 2フォルダの追加・削除・変更一覧
