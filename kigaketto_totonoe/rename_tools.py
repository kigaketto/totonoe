# 📌 ファイル名一括整形
"""連番・日付・置換による一括リネーム。プレビュー・衝突検出・取り消し付き。"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

UNDO_LOG_NAME = ".kigaketto-rename-undo.json"


@dataclass
class RenamePlan:
    """リネーム予定1件。"""

    old: Path
    new: Path
    collision: bool = False


def plan_renames(
    paths: list[str | Path],
    *,
    pattern: str = "{name}",
    replace: tuple[str, str] | None = None,
    number_start: int = 1,
    number_digits: int = 3,
    date: str | None = None,
    use_mtime_date: bool = False,
) -> list[RenamePlan]:
    """リネーム予定を作る。patternの {name} {n} {date} を置換する。"""
    plans: list[RenamePlan] = []
    for offset, raw in enumerate(sorted(Path(p) for p in paths)):
        name = raw.stem
        if replace:
            name = name.replace(replace[0], replace[1])
        if use_mtime_date:
            date_text = datetime.fromtimestamp(raw.stat().st_mtime).strftime("%Y%m%d")
        else:
            date_text = date or datetime.now().strftime("%Y%m%d")
        new_stem = (
            pattern.replace("{name}", name)
            .replace("{n}", str(number_start + offset).zfill(number_digits))
            .replace("{date}", date_text)
        )
        plans.append(RenamePlan(old=raw, new=raw.with_name(new_stem + raw.suffix)))
    # 💡 衝突検出: 新名同士の重複と、対象外の既存ファイルとの重複
    new_names = [p.new for p in plans]
    old_set = {p.old for p in plans}
    for plan in plans:
        if new_names.count(plan.new) > 1:
            plan.collision = True
        elif plan.new.exists() and plan.new not in old_set:
            plan.collision = True
    return plans


def apply_renames(plans: list[RenamePlan], undo_log: str | Path | None = None) -> Path:
    """衝突が無ければリネームを適用し、取り消しログを書く。"""
    collisions = [p for p in plans if p.collision]
    if collisions:
        names = ", ".join(str(p.new) for p in collisions)
        raise ValueError(f"名前が衝突するため中止しました: {names}")
    # 💡 入れ替えリネームでも壊れないよう一時名を経由する
    staged: list[tuple[Path, Path]] = []
    for index, plan in enumerate(plans):
        if plan.old == plan.new:
            continue
        tmp = plan.old.with_name(f".kigaketto-tmp-{index}-{plan.old.name}")
        plan.old.rename(tmp)
        staged.append((tmp, plan.new))
    for tmp, new in staged:
        tmp.rename(new)
    if undo_log is None:
        base = plans[0].old.parent if plans else Path(".")
        undo_log = base / UNDO_LOG_NAME
    undo_log = Path(undo_log)
    records = [{"old": str(p.old), "new": str(p.new)} for p in plans if p.old != p.new]
    undo_log.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    return undo_log


def undo_renames(undo_log: str | Path) -> int:
    """取り消しログを読んで元の名前へ戻す。戻した件数を返す。"""
    undo_log = Path(undo_log)
    records = json.loads(undo_log.read_text(encoding="utf-8"))
    count = 0
    staged: list[tuple[Path, Path]] = []
    for index, record in enumerate(reversed(records)):
        new, old = Path(record["new"]), Path(record["old"])
        if not new.exists():
            continue
        tmp = new.with_name(f".kigaketto-tmp-undo-{index}-{new.name}")
        new.rename(tmp)
        staged.append((tmp, old))
    for tmp, old in staged:
        tmp.rename(old)
        count += 1
    return count
