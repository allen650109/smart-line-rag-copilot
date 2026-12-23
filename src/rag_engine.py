"""RAG 檢索核心（示範版）。

目前實作：Markdown 依標題切片 + 本地 TF-IDF 餘弦相似度檢索。
這讓 Mock Mode 不需要 API Key、向量資料庫或大型套件即可離線展示。

Roadmap（尚未實作）：文件量變大後，再評估 Chroma / pgvector 等向量檢索，
並以固定測試集比較 TF-IDF 與 embedding 的 Top-K 命中率後再切換。
"""

from __future__ import annotations

import math
import os
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from sanitizer import sanitize_factory_data

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANUAL_DIR = PROJECT_ROOT / "data" / "mock_sop_manuals"


@dataclass
class Chunk:
    """一段可被檢索、引用的 SOP 內容。"""

    source: str
    heading: str
    text: str
    score: float = 0.0


def tokenize(text: str) -> list[str]:
    """切詞：英文/數字用完整詞，中文用單字 + 相鄰雙字組合。"""
    lowered = text.lower()
    tokens = re.findall(r"[a-z]+|\d+(?:\.\d+)?", lowered)
    chinese = re.findall(r"[\u4e00-\u9fff]", lowered)
    tokens.extend(chinese)
    tokens.extend(
        chinese[i] + chinese[i + 1] for i in range(len(chinese) - 1)
    )
    return tokens


def chunk_markdown(source: str, content: str) -> list[Chunk]:
    """以二級標題（##）切片；每個錯誤代碼自然成為一個 chunk。"""
    chunks: list[Chunk] = []
    heading = "文件說明"
    lines: list[str] = []

    def flush() -> None:
        text = "\n".join(lines).strip()
        if text:
            chunks.append(Chunk(source=source, heading=heading, text=text))

    for line in content.splitlines():
        if line.startswith("## "):
            flush()
            heading = line[3:].strip()
            lines = [line]
        else:
            lines.append(line)
    flush()
    # 文件開頭的模擬聲明不參與檢索，避免污染結果。
    return [c for c in chunks if c.heading != "文件說明"]


def load_chunks(manual_dir: Path = DEFAULT_MANUAL_DIR) -> list[Chunk]:
    """讀取手冊目錄內所有 Markdown 並切片。"""
    chunks: list[Chunk] = []
    for path in sorted(manual_dir.glob("*.md")):
        chunks.extend(
            chunk_markdown(path.name, path.read_text(encoding="utf-8"))
        )
    return chunks


def retrieve(
    query: str, chunks: list[Chunk] | None = None, top_k: int = 3
) -> list[Chunk]:
    """以 TF-IDF 餘弦相似度回傳最相關的 SOP 段落。"""
    corpus = chunks if chunks is not None else load_chunks()
    if not corpus:
        return []

    # 標題（錯誤代碼）權重較高：重複計入，避免被內文稀釋。
    doc_tokens = [
        tokenize(f"{c.heading}\n{c.heading}\n{c.heading}\n{c.text}")
        for c in corpus
    ]
    doc_freq: Counter[str] = Counter()
    for tokens in doc_tokens:
        doc_freq.update(set(tokens))

    total_docs = len(corpus)

    def vector(tokens: list[str]) -> dict[str, float]:
        counts = Counter(tokens)
        return {
            token: (1 + math.log(count))
            * (math.log((1 + total_docs) / (1 + doc_freq[token])) + 1)
            for token, count in counts.items()
            if token in doc_freq
        }

    query_vec = vector(tokenize(query))
    query_norm = math.sqrt(sum(v * v for v in query_vec.values())) or 1.0

    scored: list[Chunk] = []
    for chunk, tokens in zip(corpus, doc_tokens):
        doc_vec = vector(tokens)
        doc_norm = math.sqrt(sum(v * v for v in doc_vec.values())) or 1.0
        dot = sum(
            value * doc_vec.get(token, 0.0)
            for token, value in query_vec.items()
        )
        score = dot / (query_norm * doc_norm)
        # 領域規則：查詢含明確錯誤代碼時，該代碼的 SOP 必須優先。
        query_codes = set(re.findall(r"error\s*(\d{3})", query.lower()))
        heading_codes = set(
            re.findall(r"error\s*(\d{3})", chunk.heading.lower())
        )
        if query_codes & heading_codes:
            score += 0.5
        scored.append(
            Chunk(
                source=chunk.source,
                heading=chunk.heading,
                text=chunk.text,
                score=score,
            )
        )

    scored.sort(key=lambda c: c.score, reverse=True)
    return [c for c in scored[:top_k] if c.score > 0]


def build_mock_answer(safe_query: str, chunks: list[Chunk]) -> str:
    """無 API Key 時，直接整理檢索到的 SOP，不假裝 LLM 已推論。"""
    if not chunks:
        return (
            "查無足夠相關的模擬 SOP。請補充錯誤代碼與設備類型，"
            "或升級給設備工程師，不要自行猜測維修步驟。"
        )

    top = chunks[0]
    steps = [
        line.strip()
        for line in top.text.splitlines()
        if re.match(r"\s*\d+\.", line)
    ]
    safety = [
        line.strip().lstrip("- ").strip()
        for line in top.text.splitlines()
        if "安全注意事項" in line
    ]
    lines = [
        f"最相關 SOP：{top.heading}（來源：{top.source}）",
        "",
        "建議排查順序（依模擬 SOP 原文整理）：",
    ]
    lines.extend(steps or ["- 請依下方 SOP 原文逐步確認。"])
    if safety:
        lines.extend(["", safety[0]])
    lines.extend(
        [
            "",
            "提醒：此為 Mock Mode，未呼叫 LLM；內容來自模擬手冊，"
            "真實設備請依原廠手冊與公司核准 SOP。",
        ]
    )
    return "\n".join(lines)


def generate_answer(
    raw_query: str, api_key: str | None = None, top_k: int = 3
) -> dict:
    """完整流程：先去識別化，再檢索，最後 Mock 或 Gemini 回答。"""
    safe_query = sanitize_factory_data(raw_query)
    chunks = retrieve(safe_query, top_k=top_k)
    key = (api_key or os.getenv("GEMINI_API_KEY") or "").strip()

    if not key or key == "your_api_key_here":
        return {
            "safe_query": safe_query,
            "chunks": chunks,
            "answer": build_mock_answer(safe_query, chunks),
            "mode": "Mock Mode（本地檢索，未呼叫 LLM）",
        }

    try:
        from google import genai

        context = "\n\n".join(
            f"[{i + 1}] {c.source} / {c.heading}\n{c.text}"
            for i, c in enumerate(chunks)
        )
        prompt = (
            "你是智慧產線異常排查助理。只能根據以下 SOP 回答，"
            "不可自行發明參數或步驟；證據不足就明說並建議升級工程師。"
            "回答需包含：可能根因、排查順序、安全注意事項、引用來源編號。\n\n"
            f"異常描述（已去識別化）：{safe_query}\n\nSOP：\n{context}"
        )
        client = genai.Client(api_key=key)
        response = client.models.generate_content(
            model="gemini-2.5-flash", contents=prompt
        )
        answer = (response.text or "").strip()
        if not answer:
            raise ValueError("Gemini 回傳空內容")
        return {
            "safe_query": safe_query,
            "chunks": chunks,
            "answer": answer,
            "mode": "Gemini Mode（gemini-2.5-flash）",
        }
    except Exception as exc:  # API 失敗時降級，不讓 Demo 中斷
        return {
            "safe_query": safe_query,
            "chunks": chunks,
            "answer": build_mock_answer(safe_query, chunks),
            "mode": f"Mock Mode（Gemini 呼叫失敗，已降級：{type(exc).__name__}）",
        }
