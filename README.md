# 智慧產線異常排查與知識檢索系統（Enterprise RAG Copilot 模擬專案）

以大型精密製造業智慧產線為情境模型，展示「異常描述去識別化 → SOP 檢索 →
附來源的排查建議 → 工程師回饋」的完整 RAG 流程。

> **定位聲明**：這是個人作品集模擬專案，SOP、錯誤代碼、參數與成效數字
> 皆為虛構示範，與任何企業無隸屬、合作或導入關係。
> 模擬 SOP 不可直接用於真實設備操作。

## 痛點分析

- 異常發生時，工程師要在大量 SOP 與錯誤代碼表中人工搜尋，MTTR 被搜尋時間拉長。
- 異常描述常夾帶工號、機台編號、內部 IP，直接送往外部 LLM 有資安風險。
- 一般聊天式 AI 若沒有引用來源，工程師無法判斷建議是否符合核准 SOP。

本專案的解法是先遮罩、再檢索、最後才生成，並把來源段落攤開給工程師核對。

## 系統架構

```mermaid
flowchart LR
    A[工程師輸入異常描述] --> B[Sanitizer 去識別化]
    B --> C[Safe Prompt]
    C --> D[本地 TF-IDF 檢索]
    E[模擬 SOP 手冊 Markdown] --> F[依錯誤代碼切片]
    F --> D
    D --> G{有 Gemini API Key?}
    G -- 否 --> H[Mock Mode 整理 SOP 步驟]
    G -- 是 --> I[Gemini 依 SOP 生成建議]
    H --> J[Streamlit 顯示建議與來源]
    I --> J
    J --> K[工程師回饋 有效 / 無效]
```

目前檢索使用本地 TF-IDF，原因是文件量小、可離線展示、安裝輕量。
文件規模擴大後，Roadmap 是以固定問題集比較 embedding／Chroma／pgvector
與混合檢索，再決定是否導入向量資料庫；本 repo 不宣稱已完成向量檢索。

## 功能

- Regex 遮罩工號、機台編號、IPv4，畫面顯示 Safe Prompt。
- 兩份模擬手冊共 6 個錯誤代碼，依標題切片並以 TF-IDF 排序。
- Mock Mode 無 API Key 也能完整 Demo；Gemini Mode 使用 `gemini-2.5-flash`。
- 回答附 SOP 來源、章節與相似度，可展開核對原文。
- 有效／無效回饋按鈕（示範版僅存於 session，未寫入資料庫）。
- 單元測試覆蓋遮罩、切片與主要檢索情境。

## 模擬量化成效（目標值，未實測）

| 指標 | 模擬目標 | 驗證方式 |
|---|---:|---|
| 平均異常排查時間 MTTR | 降低 65% | 導入前後相同異常類型的中位數比較 |
| SOP 檢索準確率 | 94.2% | 建立標註問題集，量測 Top-1／Top-3 命中率 |

以上是企劃階段的假設目標，尚未在真實產線量測，不可解讀為已達成成效。

## 安裝與啟動（Windows PowerShell）

```powershell
cd smart-line-rag-copilot
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src\sanitizer.py
streamlit run src\app.py
```

開啟瀏覽器顯示的本機網址後，直接按「啟動 AI 診斷」即可用 Mock Mode 展示。

### 可選：串接 Gemini

複製 `.env.example` 為 `.env`，填入自己的金鑰：

```text
GEMINI_API_KEY=your_api_key_here
```

`.env` 已列入 `.gitignore`，不要把真實金鑰提交到 GitHub。

### 執行測試

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

## 專案結構

```text
smart-line-rag-copilot/
├── README.md
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── docs/
│   ├── PRD_and_RFC.md
│   ├── security_policy.md
│   └── 104_project_field.txt
├── data/mock_sop_manuals/
│   ├── SMT_Maintenance_SOP.md
│   └── CNC_Error_Codes.md
├── src/
│   ├── sanitizer.py
│   ├── rag_engine.py
│   └── app.py
└── tests/
    ├── test_sanitizer.py
    └── test_rag_engine.py
```

## 已知限制

- Regex 只能遮罩已知格式，不能保證清除所有機密資訊，需人工複核。
- TF-IDF 對同義詞與語意查詢的理解有限；向量檢索列在 Roadmap。
- 回饋尚未持久化，無法做長期檢索品質分析。
- 模擬參數（例如氣壓、流量）僅供展示文件結構，真實操作以原廠手冊為準。

## License

MIT
