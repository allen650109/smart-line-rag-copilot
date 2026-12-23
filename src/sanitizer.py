"""企業資料去識別化模組（示範版）。

目的：在異常描述送往外部 LLM 前，先以 Regex 遮罩常見的工廠識別資訊。
限制：Regex 只能處理已知格式，不能保證遮罩所有個資或機密；正式導入
仍需人工複核、權限控管、稽核紀錄與公司資安審查。
"""

from __future__ import annotations

import re

# 順序很重要：先遮 IP 與機台編號，再遮工號，避免片段被誤判。
_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # IPv4，例如 10.24.11.5
    (
        re.compile(
            r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}"
            r"(?:25[0-5]|2[0-4]\d|1?\d?\d)\b"
        ),
        "[INTERNAL_IP]",
    ),
    # 機台編號，例如 SMT-LINE04-M02、CNC-B02-M11
    (
        re.compile(r"\b[A-Z]{2,5}-[A-Z0-9]{2,}-M\d{2,}\b"),
        "[MACHINE_ID]",
    ),
    # 員工工號，例如 F8829104（1 個英文字母 + 7 個數字）
    (re.compile(r"\b[A-Z]\d{7}\b"), "[EMP_ID]"),
]


def sanitize_factory_data(text: str) -> str:
    """遮罩工號、機台編號與 IP，回傳可送往 LLM 的 Safe Prompt 文字。"""
    sanitized = text
    for pattern, replacement in _PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


if __name__ == "__main__":
    sample = (
        "工號 F8829104 回報：SMT-LINE04-M02 貼片機出現 Error 504 "
        "吸嘴真空度異常，IP 10.24.11.5 連線逾時。"
    )
    result = sanitize_factory_data(sample)
    print("原始輸入：", sample)
    print("遮罩結果：", result)
    assert "F8829104" not in result
    assert "SMT-LINE04-M02" not in result
    assert "10.24.11.5" not in result
    assert "[EMP_ID]" in result
    assert "[MACHINE_ID]" in result
    assert "[INTERNAL_IP]" in result
    print("sanitizer 自我測試通過")
