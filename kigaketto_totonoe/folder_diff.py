# 📌 フォルダ差分
"""2フォルダの追加・削除・変更をサイズとハッシュで一覧化する。"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class FolderDiff:
    """差分結果。addedは右だけ、removedは左だけにあるもの。"""

    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)
    same: list[str] = field(default_factory=list)


def _scan(root: Path) -> dict[str, Path]:
    # 💡 相対パスをキーに全ファイルを集める
    return {
        str(p.relative_to(root)): p
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 256), b""):
            digest.update(chunk)
    return digest.hexdigest()


def diff_folders(left: str | Path, right: str | Path) -> FolderDiff:
    """左フォルダと右フォルダを比較する。"""
    left, right = Path(left), Path(right)
    if not left.is_dir() or not right.is_dir():
        raise NotADirectoryError("比較対象はどちらもフォルダで指定してください")
    left_files, right_files = _scan(left), _scan(right)
    diff = FolderDiff()
    for rel in sorted(right_files.keys() - left_files.keys()):
        diff.added.append(rel)
    for rel in sorted(left_files.keys() - right_files.keys()):
        diff.removed.append(rel)
    for rel in sorted(left_files.keys() & right_files.keys()):
        a, b = left_files[rel], right_files[rel]
        # 💡 サイズが違えば即変更、同じならハッシュで確認する
        if a.stat().st_size != b.stat().st_size or _sha256(a) != _sha256(b):
            diff.changed.append(rel)
        else:
            diff.same.append(rel)
    return diff
