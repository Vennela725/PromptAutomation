"""E-commerce task entry point."""

from typing import Any

from config import Settings
from src.llm.gemini_client import analyze
from src.validation.output_schemas import AnalysisResult


def run(context: str, settings: Settings, model: Any | None = None) -> AnalysisResult:
    """Analyze medium-criticality e-commerce automation."""
    return analyze("ecommerce", context, settings, model)
