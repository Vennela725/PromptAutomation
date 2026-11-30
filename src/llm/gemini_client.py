"""LangChain Gemini client with structured output and bounded retries."""

import logging
from typing import Any

from httpx import NetworkError as HttpxNetworkError
from httpx import TimeoutException as HttpxTimeoutError
from httpx2 import NetworkError as Httpx2NetworkError
from httpx2 import TimeoutException as Httpx2TimeoutError
from langchain_core.exceptions import (
    ContextOverflowError,
    ModelAuthenticationError,
    ModelInvalidRequestError,
    ModelNotFoundError,
    ModelPermissionDeniedError,
    ModelRateLimitError,
    ModelRefusalError,
    OutputParserException,
)
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai.chat_models import GoogleAPIError
from pydantic import ValidationError

from config import Settings
from src.prompts.task_prompts import build_prompt
from src.security.input_validator import validate_user_context
from src.utils.error_handler import ModelCallError, ModelResponseError
from src.validation.output_schemas import AnalysisResult

logger = logging.getLogger("prompt_automation.gemini")


def create_model(settings: Settings) -> ChatGoogleGenerativeAI:
    """Create the supported LangChain Google GenAI chat integration."""
    return ChatGoogleGenerativeAI(
        model=settings.model,
        api_key=settings.api_key,
        temperature=0.1,
        timeout=settings.timeout_seconds,
        # The integration parameter counts total attempts, including the first.
        # Keep provider retries off and apply our typed transient-only retry below.
        max_retries=1,
    )


def analyze(
    task_name: str,
    context: str,
    settings: Settings,
    model: Any | None = None,
) -> AnalysisResult:
    """Invoke Gemini through LangChain and validate structured response."""
    if task_name not in {"ecommerce", "medical", "quantum"}:
        raise ValueError("Choose ecommerce, medical, or quantum.")
    context = validate_user_context(context)
    llm = model if model is not None else create_model(settings)
    try:
        structured_llm = llm.with_structured_output(
            AnalysisResult, method="json_schema"
        )
        chain = build_prompt(task_name, context) | structured_llm
        if settings.max_retries:
            chain = chain.with_retry(
                retry_if_exception_type=TRANSIENT_ERRORS,
                stop_after_attempt=settings.max_retries + 1,
                wait_exponential_jitter=True,
            )
        result = chain.invoke({})
    except NETWORK_ERRORS as exc:
        logger.warning(
            "Gemini request timed out or network failed (%s).", type(exc).__name__
        )
        raise ModelCallError(
            "Gemini could not be reached. Check your connection and try again."
        ) from exc
    except (ValidationError, OutputParserException) as exc:
        raise ModelResponseError(
            "Gemini returned data that failed schema validation."
        ) from exc
    except ModelRefusalError as exc:
        raise ModelResponseError(
            "Gemini declined to provide an analysis for this context."
        ) from exc
    except ContextOverflowError as exc:
        raise ModelCallError(
            "Gemini could not fit the request into the model context. Shorten the context and retry."
        ) from exc
    except ModelRateLimitError as exc:
        raise ModelCallError(
            "Gemini rate limit reached after retries. Please wait and try again."
        ) from exc
    except ModelAuthenticationError as exc:
        raise ModelCallError(
            "Gemini authentication failed. Check GOOGLE_API_KEY."
        ) from exc
    except ModelPermissionDeniedError as exc:
        raise ModelCallError(
            "Gemini denied access. Check the key permissions and model access."
        ) from exc
    except ModelNotFoundError as exc:
        raise ModelCallError(
            "The configured Gemini model was not found or is unavailable to this key."
        ) from exc
    except ModelInvalidRequestError as exc:
        raise ModelCallError(
            "Gemini rejected the request. Check the model and request settings."
        ) from exc
    except GoogleAPIError as exc:
        logger.warning("Gemini server error after retries (%s).", type(exc).__name__)
        raise ModelCallError(
            "Gemini service failed after retries. Please try again later."
        ) from exc
    except Exception as exc:
        # Provider libraries expose inconsistent exception types across versions;
        # do not forward their text because it may contain request details.
        logger.warning("Gemini request failed (%s).", type(exc).__name__)
        raise ModelCallError(
            "Gemini request failed. Check your settings and try again later."
        ) from exc
    if isinstance(result, dict):
        try:
            result = AnalysisResult.model_validate(result)
        except ValidationError as exc:
            raise ModelResponseError(
                "Gemini returned data that failed schema validation."
            ) from exc
    if not isinstance(result, AnalysisResult):
        raise ModelResponseError("Gemini returned an unexpected response format.")
    if result.task_name != task_name:
        raise ModelResponseError("Gemini response does not match the selected task.")
    try:
        return result.validate_task_requirements()
    except ValueError as exc:
        raise ModelResponseError(str(exc)) from exc


TRANSIENT_ERRORS = (
    TimeoutError,
    ConnectionError,
    HttpxTimeoutError,
    HttpxNetworkError,
    Httpx2TimeoutError,
    Httpx2NetworkError,
    ModelRateLimitError,
    GoogleAPIError,
)

NETWORK_ERRORS = (
    TimeoutError,
    ConnectionError,
    HttpxTimeoutError,
    HttpxNetworkError,
    Httpx2TimeoutError,
    Httpx2NetworkError,
)
