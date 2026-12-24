# 📌 文字化け復元
"""バイト列を複数エンコーディングでデコードし、日本語らしさで順位付けする。"""

from __future__ import annotations

import re
from dataclasses import dataclass

ENCODINGS = ["utf-8", "cp932", "euc_jp", "iso2022_jp", "utf-16"]

# 💡 日本語文で頻出する助詞・語尾は強い手がかりになる
_COMMON = ["です", "ます", "した", "して", "から", "まで", "こと", "もの", "ため", "れる", "ない", "ある", "いる", "この", "その", "日本", "東京"]


@dataclass
class Candidate:
    """デコード候補1件。"""

    encoding: str
    text: str
    score: float
    errors: int


def japanese_score(text: str) -> float:
    """日本語らしいほど高いスコアを返す。"""
    if not text:
        return -100.0
    score = 0.0
    for ch in text:
        code = ord(ch)
        if 0x3040 <= code <= 0x309F:  # 💡 ひらがな
            score += 3.0
        elif 0x30A0 <= code <= 0x30FF:  # 💡 カタカナ
            score += 2.5
        elif 0x4E00 <= code <= 0x9FFF:  # 💡 漢字
            score += 2.0
        elif ch == "�":
            score -= 10.0
        elif code < 0x20 and ch not in "\n\r\t":
            score -= 8.0
        elif 0xFF61 <= code <= 0xFF9F:  # 💡 半角カナは化けの兆候になりやすい
            score -= 1.0
        elif ch.isascii() and ch.isprintable():
            score += 0.2
    for word in _COMMON:
        score += text.count(word) * 5.0
    # 💡 記号の連続や見慣れないラテン拡張文字は減点する
    score -= len(re.findall(r"[^\w\s]{4,}", text)) * 3.0
    score -= sum(1 for ch in text if 0x00C0 <= ord(ch) <= 0x024F) * 2.0
    return score / max(len(text), 1) * 10.0


def decode_candidates(data: bytes, top: int = 5) -> list[Candidate]:
    """候補エンコーディングでデコードし、スコア順に返す。"""
    candidates: list[Candidate] = []
    seen: set[str] = set()
    for enc in ENCODINGS:
        try:
            text = data.decode(enc)
            errors = 0
        except (UnicodeDecodeError, LookupError):
            text = data.decode(enc, errors="replace")
            errors = text.count("�")
        if text in seen:
            continue
        seen.add(text)
        score = japanese_score(text) - errors * 5.0
        candidates.append(Candidate(encoding=enc, text=text, score=round(score, 2), errors=errors))
    candidates.sort(key=lambda c: c.score, reverse=True)
    return candidates[:top]
