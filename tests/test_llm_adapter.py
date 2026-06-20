from bidding_agent.llm.adapter import FakeLLMAdapter, LLMAdapter


def test_fake_adapter_returns_queued_responses_in_order():
    fake = FakeLLMAdapter([
        [{"ref": "허지수", "rationale": "총괄 적합"}],
        [{"ref": "메타버스·AI 콘텐츠 페스티벌", "rationale": "유사 행사"}],
    ])
    assert fake.rank_with_rationale("p1") == [{"ref": "허지수", "rationale": "총괄 적합"}]
    assert fake.rank_with_rationale("p2")[0]["ref"].startswith("메타버스")
    assert fake.rank_with_rationale("p3") == []  # 큐 소진 후 빈 응답


def test_fake_adapter_satisfies_protocol():
    fake = FakeLLMAdapter([])
    assert isinstance(fake, LLMAdapter)


class _StubBlock:
    type = "text"
    def __init__(self, text):
        self.text = text


class _StubMessages:
    def __init__(self, text):
        self._text = text
    def create(self, **kwargs):
        return type("Msg", (), {"content": [_StubBlock(self._text)]})()


class _StubClient:
    def __init__(self, text):
        self.messages = _StubMessages(text)


def test_claude_adapter_extracts_json_from_fenced_prose():
    from bidding_agent.llm.adapter import ClaudeAdapter
    client = _StubClient('다음과 같이 선택했습니다:\n```json\n'
                         '[{"ref": "허지수", "rationale": "적합"}]\n```\n이상입니다.')
    out = ClaudeAdapter(client=client).rank_with_rationale("prompt")
    assert out == [{"ref": "허지수", "rationale": "적합"}]


def test_claude_adapter_raises_on_no_json_array():
    import pytest
    from bidding_agent.llm.adapter import ClaudeAdapter
    client = _StubClient("죄송합니다, 적합한 항목이 없습니다.")
    with pytest.raises(ValueError):
        ClaudeAdapter(client=client).rank_with_rationale("prompt")


def test_openrouter_adapter_parses_choices_with_injected_post():
    from bidding_agent.llm.adapter import OpenRouterAdapter

    def fake_post(payload):
        assert payload["model"] and payload["messages"][0]["content"]
        return {"choices": [{"message": {"content":
            '추천 결과:\n```json\n[{"ref": "허지수", "rationale": "적합"}]\n```'}}]}

    out = OpenRouterAdapter(http_post=fake_post).rank_with_rationale("p")
    assert out == [{"ref": "허지수", "rationale": "적합"}]


def test_openrouter_adapter_requires_key_without_injected_post():
    import os
    import pytest
    from bidding_agent.llm.adapter import OpenRouterAdapter
    saved = os.environ.pop("OPENROUTER_API_KEY", None)
    try:
        with pytest.raises(ValueError):
            OpenRouterAdapter()
    finally:
        if saved is not None:
            os.environ["OPENROUTER_API_KEY"] = saved
