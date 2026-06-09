import asyncio

import pytest

from common import llm as llm_module
from exercises.exercise_2_tools import (
    LEGAL_KNOWLEDGE,
    check_statute_of_limitations,
)
from exercises.exercise_4_multiagent import build_graph, check_routing
from law_agent.graph import check_routing as check_law_routing


def test_get_llm_requires_gemini_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        llm_module.get_llm()


def test_get_llm_uses_gemini_configuration(monkeypatch):
    captured = {}

    class FakeGemini:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr(llm_module, "ChatGoogleGenerativeAI", FakeGemini)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")

    llm_module.get_llm()

    assert captured == {
        "model": "gemini-test",
        "google_api_key": "test-key",
        "temperature": 0.3,
        "thinking_budget": 0,
        "output_version": "v0",
        "retries": 2,
        "request_timeout": 60,
    }


def test_exercise_2_contains_labor_law_and_statute_tool():
    assert any(entry["id"] == "labor_law" for entry in LEGAL_KNOWLEDGE)
    assert "4 năm" in check_statute_of_limitations.invoke({"case_type": "contract"})
    assert "4 năm" in check_statute_of_limitations.invoke({"case_type": "vi phạm hợp đồng"})
    assert check_statute_of_limitations.invoke({"case_type": "unknown"}) == "Không xác định"


def test_privacy_routing_dispatches_privacy_and_tax_agents():
    sends = check_routing(
        {
            "question": "Công ty rò rỉ dữ liệu khách hàng và có vấn đề thuế",
            "law_analysis": "",
            "tax_analysis": "",
            "compliance_analysis": "",
            "privacy_analysis": "",
            "final_response": "",
        }
    )

    assert {send.node for send in sends} == {"privacy_agent", "tax_agent"}


def test_privacy_graph_compiles():
    assert build_graph() is not None


def test_keyword_routing_avoids_llm_call(monkeypatch):
    monkeypatch.setenv("LAW_ROUTING_MODE", "keyword")

    result = asyncio.run(
        check_law_routing(
            {
                "question": "Tax evasion and GDPR data breach",
                "context_id": "context",
                "trace_id": "trace",
                "delegation_depth": 0,
                "law_analysis": "",
                "needs_tax": False,
                "needs_compliance": False,
                "tax_result": "",
                "compliance_result": "",
                "final_answer": "",
            }
        )
    )

    assert result == {"needs_tax": True, "needs_compliance": True}
