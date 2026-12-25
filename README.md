# Kigaketto Totonoe

[English](README.md) | [日本語](README.ja.md)

Thoughtful tools, in your pocket.

A small collection of file utilities in a single CLI for the little
annoyances around files. No account and no network access: everything
runs locally on your own PC.

## Features

| Subcommand | What it does |
| --- | --- |
| `send-check` | Pre-send file check (image EXIF, Office document properties, PDF metadata, hidden files in ZIP archives, patterns that look like personal information) |
| `mojibake` | Mojibake recovery (ranks Shift_JIS / UTF-8 / EUC-JP and other candidates by how Japanese the result looks) |
| `image-convert` | Batch image conversion (resize, format conversion such as WebP, EXIF removal, quality adjustment toward a target size in KB) |
| `dup-images` | Near-duplicate image detection (groups images by dHash and Hamming distance) |
| `pdf` | PDF utilities (`merge` / `split` / `extract` pages / `rotate`) |
| `rename` / `rename-undo` | Batch file renaming (sequence numbers, dates, replacement, preview, collision detection, undo log) |
| `privacy` | Screenshot privacy protection (text detection plus mosaic over specified rectangles; OCR via tesseract when available) |
| `folder-diff` | Folder diff (lists added / removed / changed files by size and hash) |

## Quick start

Requires Python 3.12. The only dependencies are Pillow and pypdf.

```bash
pip install -r requirements.txt
python -m kigaketto_totonoe --help
```

## Usage

```bash
# Check for traces before sending
python -m kigaketto_totonoe send-check photo.jpg report.docx

# Show recovery candidates for garbled text
python -m kigaketto_totonoe mojibake memo.txt

# Convert images to WebP, at most 800 px wide and 100 KB, stripping EXIF
python -m kigaketto_totonoe image-convert ./photos -o ./out --format webp --max-width 800 --target-kb 100

# Find similar images
python -m kigaketto_totonoe dup-images ./photos

# Merge, extract, rotate, and split PDFs
python -m kigaketto_totonoe pdf merge a.pdf b.pdf -o merged.pdf
python -m kigaketto_totonoe pdf extract merged.pdf --pages 1,3-5 -o part.pdf
python -m kigaketto_totonoe pdf rotate a.pdf --angle 90 --pages 1 -o rotated.pdf
python -m kigaketto_totonoe pdf split merged.pdf -o ./pages

# Rename files (preview first, apply with --apply, revert with rename-undo)
python -m kigaketto_totonoe rename ./photos --pattern "{date}_{n}_{name}"
python -m kigaketto_totonoe rename ./photos --pattern "{date}_{n}_{name}" --apply
python -m kigaketto_totonoe rename-undo ./photos

# Mosaic a rectangle of a screenshot / detect text
python -m kigaketto_totonoe privacy --image shot.png -o masked.png --rect 100,50,300,40
python -m kigaketto_totonoe privacy --text "Contact: taro@example.com"

# Folder diff
python -m kigaketto_totonoe folder-diff ./before ./after
```

## Limitations

- OCR integration only works when the `tesseract` command is installed.
  Without it, rectangle mosaic (`--rect`) and text detection still work;
  OCR is not required.
- Personal-information pattern detection is regex-based and only a guide.
  It can miss things and can false-positive, so do a final visual check.
- Target-size adjustment uses quality for JPEG / WebP and downscaling for
  other formats. Very small targets greatly reduce quality or dimensions.
- PDF rotation is in 90-degree steps only. Encrypted PDFs may not open.
- Office document property checks cover only the XML under `docProps`
  (`meta.xml` for ODF); personal information in the document body is not
  inspected.
- The rename undo log is saved as `.kigaketto-rename-undo.json` directly
  inside the target folder and is overwritten on each run.

## Development

```bash
python -m unittest discover -s tests -v
```

## License

MIT License (see `LICENSE`).
