"""Report content derives only from validated results."""

import json

import pytest

from src.utils.error_handler import ReportWriteError
from src.utils.report_generator import write_reports
from src.validation.output_schemas import AnalysisResult
from tests.conftest import result_payload


def test_reports_generated_from_model_result(tmp_path):
    result = AnalysisResult.model_validate(result_payload("medical"))
    markdown, json_path = write_reports([result], tmp_path)
    assert (tmp_path / "medical.md").exists()
    assert "exactly five" in markdown.read_text(encoding="utf-8")
    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert data[0]["task_name"] == "medical"
    assert data[0]["advantages"] == result.advantages


def test_empty_reports_are_rejected(tmp_path):
    with pytest.raises(ValueError, match="At least one"):
        write_reports([], tmp_path)


def test_report_filesystem_error_is_sanitized(tmp_path):
    result = AnalysisResult.model_validate(result_payload("ecommerce"))
    blocked_path = tmp_path / "file-not-directory"
    blocked_path.write_text("", encoding="utf-8")
    with pytest.raises(ReportWriteError, match="Check the output directory"):
        write_reports([result], blocked_path / "reports")
