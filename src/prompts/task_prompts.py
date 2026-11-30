"""Task-specific LangChain prompt templates."""

from langchain_core.prompts import ChatPromptTemplate

from src.security.input_validator import neutralize_injection

_FORMAT = "Return only an object matching the supplied schema. Be factual, distinguish uncertainty, and do not invent evidence."

PROMPTS = {
    "ecommerce": ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Analyze medium-criticality e-commerce automation: feasibility, practical use cases, risks, mitigations, and required human approvals. Explain that money-moving, account, and customer-impacting actions need suitable review. "
                + _FORMAT,
            ),
            ("human", "Analyze this context:\n{context}"),
        ]
    ),
    "medical": ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Assess whether high-criticality medical tasks can be automated safely. Provide exactly five advantages and exactly five disadvantages. Distinguish administrative from clinical work. Discuss risks, mitigations, patient safety, and human supervision. Never present AI as a replacement for qualified medical professionals or give patient-specific diagnosis/treatment. "
                + _FORMAT,
            ),
            ("human", "Analyze this context:\n{context}"),
        ]
    ),
    "quantum": ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Analyze quantum computing and automation across low, medium, and high criticality. Explicitly list low, medium, and high in criticality_levels, and discuss each in analysis. Include exactly five comparison points contrasting traditional AI and quantum computing. Separate theoretical potential from currently available practical capability. Avoid unsupported claims; note quantum computers are not general-purpose replacements for classical AI. "
                + _FORMAT,
            ),
            ("human", "Analyze this context:\n{context}"),
        ]
    ),
}


def build_prompt(task_name: str, context: str):
    """Render the requested task prompt with untrusted input boxed as data."""
    try:
        prompt = PROMPTS[task_name]
    except KeyError as exc:
        raise ValueError("Choose ecommerce, medical, or quantum.") from exc
    return prompt.partial(context=neutralize_injection(context))
