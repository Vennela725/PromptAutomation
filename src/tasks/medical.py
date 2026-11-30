"""Medical task entry point."""

from typing import Any

from config import Settings
from src.llm.gemini_client import analyze
from src.validation.output_schemas import AnalysisResult


def run(context: str, settings: Settings, model: Any | None = None) -> AnalysisResult:
    """Analyze high-criticality medical automation with safety constraints."""
    return analyze("medical", context, settings, model)
