import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rag_engine import generate_answer, load_chunks, retrieve


def test_loads_six_error_code_chunks():
    chunks = load_chunks()
    assert len(chunks) == 6
    assert {c.source for c in chunks} == {
        "SMT_Maintenance_SOP.md",
        "CNC_Error_Codes.md",
    }


def test_retrieves_smt_vacuum_sop_first():
    results = retrieve("Error 504 吸嘴真空度異常，供氣壓力要多少？")
    assert results
    assert "Error 504" in results[0].heading


def test_retrieves_cnc_spindle_sop_first():
    results = retrieve("CNC 主軸過熱警報 Error 201 怎麼排查？")
    assert results
    assert "Error 201" in results[0].heading


def test_mock_mode_sanitizes_before_answering():
    result = generate_answer(
        "工號 F8829104 回報：SMT-LINE04-M02 Error 504，IP 10.24.11.5"
    )
    assert "F8829104" not in result["safe_query"]
    assert "[EMP_ID]" in result["safe_query"]
    assert "Mock Mode" in result["mode"]
    assert "Error 504" in result["answer"]
