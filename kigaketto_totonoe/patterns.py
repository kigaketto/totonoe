# 📌 個人情報らしき文字列の検出
"""メール・電話・トークンなど、漏らすと困る文字列のパターン検出。"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class Finding:
    """検出結果1件。"""

    kind: str
    match: str
    start: int = 0

    @property
    def masked(self) -> str:
        # 💡 報告時にそのまま漏らさないよう伏せ字にする
        text = self.match
        if len(text) <= 4:
            return "*" * len(text)
        return text[:2] + "*" * min(len(text) - 4, 12) + text[-2:]


# 📌 検出パターン定義
_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("メールアドレス", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("IPv4アドレス", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")),
    ("電話番号", re.compile(r"\b0\d{1,4}[- ]\d{1,4}[- ]\d{3,4}\b|\b0[789]0\d{8}\b")),
    ("郵便番号", re.compile(r"〒\s?\d{3}-\d{4}")),
    ("クレジットカードらしき番号", re.compile(r"\b(?:\d[ -]?){15}\d\b")),
    ("GitHubトークン", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("APIキーらしき文字列", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b|\bAKIA[0-9A-Z]{16}\b")),
    ("Bearerトークン", re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]{12,}", re.IGNORECASE)),
    ("秘密鍵の見出し", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("パスワードらしき記述", re.compile(r"(?:password|passwd|pwd|パスワード)\s*[:=]\s*\S+", re.IGNORECASE)),
    ("長い16進数文字列", re.compile(r"\b[0-9a-fA-F]{40,}\b")),
]


def detect_patterns(text: str) -> list[Finding]:
    """テキスト中の個人情報・秘密情報らしきパターンをすべて返す。"""
    findings: list[Finding] = []
    occupied: list[tuple[int, int]] = []
    for kind, pattern in _PATTERNS:
        for m in pattern.finditer(text):
            span = m.span()
            # 💡 より具体的なパターンで既に拾った範囲は二重に報告しない
            if any(span[0] < end and start < span[1] for start, end in occupied):
                continue
            occupied.append(span)
            findings.append(Finding(kind=kind, match=m.group(0), start=span[0]))
    findings.sort(key=lambda f: f.start)
    return findings
