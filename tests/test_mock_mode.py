"""The explicit mock CLI mode never needs or calls Gemini."""

import json
import sys

from main import main


def test_all_mock_mode_writes_clearly_marked_reports(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "--all",
            "--mock",
            "--reports",
            str(tmp_path),
            "--context",
            "fixture validation only",
        ],
    )

    assert main() == 0
    output = capsys.readouterr().out
    assert "not a Gemini response" in output
    assert len(list(tmp_path.iterdir())) == 5
    assert all(
        "MOCK FIXTURE" in path.read_text(encoding="utf-8")
        for path in tmp_path.glob("*.md")
    )
    data = json.loads((tmp_path / "consolidated.json").read_text(encoding="utf-8"))
    assert len(data) == 3
    assert {item["execution_mode"] for item in data} == {"mock"}
