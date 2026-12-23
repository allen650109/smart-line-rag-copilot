import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sanitizer import sanitize_factory_data


def test_masks_employee_machine_and_ip():
    text = "F8829104 回報 SMT-LINE04-M02 異常，IP 10.24.11.5 逾時"
    result = sanitize_factory_data(text)
    assert result == "[EMP_ID] 回報 [MACHINE_ID] 異常，IP [INTERNAL_IP] 逾時"


def test_masks_cnc_machine_id():
    assert sanitize_factory_data("CNC-B02-M11 過熱") == "[MACHINE_ID] 過熱"


def test_keeps_error_code():
    assert "Error 504" in sanitize_factory_data("Error 504 吸嘴真空度異常")
