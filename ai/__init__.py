"""Opt-in AI intelligence layer for rskd (summarization, insights, and NLQ assistant)."""
from ai.assistant import (
    ALLOWED_TOOLS,
    AssistantResponse,
    DashboardToolbox,
    ask_dashboard_assistant,
)
from ai.insights import RemediationRecommendation, RiskInsights, generate_risk_insights
from ai.provider import (
    DisabledProvider,
    LLMProvider,
    OpenAICompatibleProvider,
    get_default_provider,
    sanitize_untrusted_text,
)
from ai.summarizer import IncidentSummary, summarize_incidents

__all__ = [
    "ALLOWED_TOOLS",
    "AssistantResponse",
    "DashboardToolbox",
    "DisabledProvider",
    "IncidentSummary",
    "LLMProvider",
    "OpenAICompatibleProvider",
    "RemediationRecommendation",
    "RiskInsights",
    "ask_dashboard_assistant",
    "generate_risk_insights",
    "get_default_provider",
    "sanitize_untrusted_text",
    "summarize_incidents",
]
