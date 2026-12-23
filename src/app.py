"""智慧產線異常排查與知識檢索系統 — Streamlit 示範介面。

啟動：streamlit run src/app.py
未填 API Key 時自動使用本地 Mock Mode，仍可完整展示去識別化與 SOP 檢索。
"""

from __future__ import annotations

import os

import streamlit as st
from dotenv import load_dotenv

from rag_engine import generate_answer

load_dotenv()

st.set_page_config(page_title="智慧產線 AI Copilot（模擬）", layout="wide")
st.title("智慧產線異常排查與知識檢索系統")
st.caption(
    "個人作品集模擬專案：資料與 SOP 皆為虛構示範，"
    "與任何企業無隸屬關係，不可直接用於真實設備操作。"
)

with st.sidebar:
    st.header("導入成效預估看板")
    st.metric("MTTR 降低（模擬目標）", "65%")
    st.metric("SOP 檢索準確率（模擬目標）", "94.2%")
    st.warning(
        "以上為企劃階段的模擬目標，尚未在真實產線實測，"
        "不可解讀為已達成成效。正式導入需以基準期與導入後數據驗證。"
    )
    api_key = st.text_input(
        "Gemini API Key（選填）",
        value=os.getenv("GEMINI_API_KEY", ""),
        type="password",
        help="未填寫時自動使用本地 Mock Mode。金鑰只用於本次呼叫，不會寫入檔案。",
    )
    st.caption("目前模式：" + ("Gemini" if api_key.strip() else "Mock（本地檢索）"))

default_report = (
    "工號 F8829104 回報：SMT-LINE04-M02 貼片機出現 Error 504 "
    "吸嘴真空度異常，IP 10.24.11.5 連線逾時。"
)
report = st.text_area("異常回報輸入", value=default_report, height=110)

if st.button("啟動 AI 診斷", type="primary"):
    if not report.strip():
        st.error("請先輸入異常描述。")
    else:
        result = generate_answer(report, api_key=api_key or None)
        st.session_state["result"] = result
        st.session_state.pop("feedback", None)

result = st.session_state.get("result")
if result:
    st.subheader("1. 資安過濾後的 Safe Prompt")
    st.code(result["safe_query"], language="text")
    st.caption(f"回答模式：{result['mode']}")

    st.subheader("2. 檢索到的內部 SOP 參考來源")
    if result["chunks"]:
        for index, chunk in enumerate(result["chunks"], start=1):
            with st.expander(
                f"[{index}] {chunk.source} / {chunk.heading}"
                f"（相似度 {chunk.score:.3f}）",
                expanded=index == 1,
            ):
                st.markdown(chunk.text)
    else:
        st.info("查無相關 SOP 段落。")

    st.subheader("3. 結構化 AI 排查步驟建議")
    st.markdown(result["answer"])

    st.subheader("工程師回饋")
    col1, col2 = st.columns(2)
    if col1.button("有效"):
        st.session_state["feedback"] = "有效"
    if col2.button("無效"):
        st.session_state["feedback"] = "無效"
    if st.session_state.get("feedback"):
        st.success(
            f"回饋已記錄：{st.session_state['feedback']}"
            "（示範版僅存於本次瀏覽 session，未寫入資料庫）"
        )
