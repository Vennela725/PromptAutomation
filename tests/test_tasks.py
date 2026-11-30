"""Task routing, structured output and model failure tests."""

import pytest
from langchain_core.exceptions import (
    ContextOverflowError,
    ModelRefusalError,
    OutputParserException,
)
from langchain_core.runnables import Runnable
from langchain_google_genai.chat_models import (
    GoogleAPIError,
    GoogleAuthenticationError,
    GoogleRateLimitError,
)

from src.llm.gemini_client import create_model
from src.prompts.task_prompts import build_prompt
from src.tasks.router import run_task
from src.utils.error_handler import ModelCallError, ModelResponseError
from src.validation.output_schemas import AnalysisResult
from tests.conftest import result_payload


class FakeModel(Runnable):
    def __init__(self, result=None, error=None):
        self.result, self.error = result, error

    def with_structured_output(self, *_args, **_kwargs):
        return self

    def invoke(self, _messages, config=None, **kwargs):
        if self.error:
            raise self.error
        return self.result


class CountingModel(FakeModel):
    def __init__(self, result=None, error=None):
        super().__init__(result=result, error=error)
        self.calls = 0

    def invoke(self, _messages, config=None, **kwargs):
        self.calls += 1
        return super().invoke(_messages, config=config, **kwargs)


@pytest.mark.parametrize("task", ["ecommerce", "medical", "quantum"])
def test_each_task_returns_validated_result(task, settings):
    result = run_task(
        task, "Analyze automation options", settings, FakeModel(result_payload(task))
    )
    assert result.task_name == task
    assert result.validation_status == "validated"


def test_empty_context_rejected(settings):
    with pytest.raises(ValueError, match="cannot be empty"):
        run_task("ecommerce", "  ", settings, FakeModel(result_payload()))


def test_invalid_selection_rejected(settings):
    with pytest.raises(ValueError, match="Choose ecommerce"):
        run_task("unknown", "context", settings)


def test_model_timeout_is_safely_reported(settings):
    with pytest.raises(ModelCallError, match="could not be reached"):
        run_task(
            "ecommerce",
            "context",
            settings,
            FakeModel(error=TimeoutError("secret request info")),
        )


def test_unexpected_model_failure_is_sanitized(settings):
    with pytest.raises(ModelCallError, match="request failed") as error:
        run_task(
            "ecommerce",
            "context",
            settings,
            FakeModel(error=RuntimeError("api-key=secret")),
        )
    assert "secret" not in str(error.value)


def test_unexpected_model_failure_does_not_log_exception_text(settings, caplog):
    with pytest.raises(ModelCallError):
        run_task(
            "ecommerce",
            "context",
            settings,
            FakeModel(error=RuntimeError("private-user-data")),
        )
    assert "private-user-data" not in caplog.text


def test_malformed_structured_output_rejected(settings):
    with pytest.raises(ModelResponseError, match="schema validation"):
        run_task(
            "ecommerce", "context", settings, FakeModel({"task_name": "ecommerce"})
        )


def test_response_for_wrong_task_rejected(settings):
    with pytest.raises(ModelResponseError, match="does not match"):
        run_task("ecommerce", "context", settings, FakeModel(result_payload("medical")))


def test_medical_requires_exact_counts(settings):
    bad = result_payload("medical")
    bad["advantages"].pop()
    with pytest.raises(ModelResponseError, match="exactly 5"):
        run_task("medical", "context", settings, FakeModel(bad))


def test_quantum_requires_five_comparison_points(settings):
    bad = result_payload("quantum")
    bad["comparison_points"].pop()
    with pytest.raises(ModelResponseError, match="exactly 5"):
        run_task("quantum", "context", settings, FakeModel(bad))


def test_quantum_requires_all_criticality_levels(settings):
    bad = result_payload("quantum")
    bad["criticality_levels"] = ["low", "medium"]
    with pytest.raises(ModelResponseError, match="low, medium, and high"):
        run_task("quantum", "context", settings, FakeModel(bad))


def test_model_json_parse_failure_is_classified_as_bad_response(settings):
    with pytest.raises(ModelResponseError, match="schema validation"):
        run_task(
            "ecommerce",
            "context",
            settings,
            FakeModel(error=OutputParserException("bad JSON")),
        )


def test_model_refusal_is_a_safe_response_error(settings):
    with pytest.raises(ModelResponseError, match="declined to provide"):
        run_task(
            "ecommerce",
            "context",
            settings,
            FakeModel(error=ModelRefusalError("provider refusal details")),
        )


def test_context_overflow_has_a_clear_error(settings):
    with pytest.raises(ModelCallError, match="Shorten the context"):
        run_task(
            "ecommerce",
            "context",
            settings,
            FakeModel(error=ContextOverflowError("provider context details")),
        )


def test_transient_failure_uses_configured_retry_count():
    from config import Settings

    settings = Settings(api_key="test-key", max_retries=2)
    model = CountingModel(error=TimeoutError("temporary timeout"))
    with pytest.raises(ModelCallError):
        run_task("ecommerce", "context", settings, model)
    assert model.calls == 3


def test_permanent_failure_is_not_retried():
    from config import Settings

    settings = Settings(api_key="test-key", max_retries=2)
    model = CountingModel(error=ValueError("permanent model error"))
    with pytest.raises(ModelCallError):
        run_task("ecommerce", "context", settings, model)
    assert model.calls == 1


def test_provider_rate_limit_is_retried_and_reported():
    from config import Settings

    settings = Settings(api_key="test-key", max_retries=1)
    error = GoogleRateLimitError.__new__(GoogleRateLimitError)
    Exception.__init__(error, "quota details")
    model = CountingModel(error=error)
    with pytest.raises(ModelCallError, match="rate limit reached"):
        run_task("ecommerce", "context", settings, model)
    assert model.calls == 2


def test_provider_server_error_is_retried():
    from config import Settings

    settings = Settings(api_key="test-key", max_retries=1)
    error = GoogleAPIError(code=503, response_json={"error": {"message": "temporary"}})
    model = CountingModel(error=error)
    with pytest.raises(ModelCallError, match="service failed after retries"):
        run_task("ecommerce", "context", settings, model)
    assert model.calls == 2


def test_authentication_failure_is_not_retried():
    from config import Settings

    settings = Settings(api_key="test-key", max_retries=2)
    error = GoogleAuthenticationError.__new__(GoogleAuthenticationError)
    Exception.__init__(error, "key details")
    model = CountingModel(error=error)
    with pytest.raises(ModelCallError, match="authentication failed"):
        run_task("ecommerce", "context", settings, model)
    assert model.calls == 1


def test_real_gemini_integration_constructs_structured_lcel_chain(settings):
    model = create_model(settings)
    assert model.model == settings.model
    assert model.timeout == settings.timeout_seconds
    assert model.max_retries == 1
    structured = model.with_structured_output(AnalysisResult, method="json_schema")
    assert (build_prompt("ecommerce", "test input") | structured) is not None
