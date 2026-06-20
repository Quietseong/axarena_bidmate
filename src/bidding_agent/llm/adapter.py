"""LLM 어댑터 (ADR-0004) — 매칭 근거 생성을 어댑터 뒤에 둔다.

- LLMAdapter 프로토콜: rank_with_rationale(prompt) -> list[{"ref","rationale"}]
- FakeLLMAdapter: 테스트용 결정적 큐
- OpenRouterAdapter: OpenAI 호환 게이트웨이(키는 .env). 의존성 없이 urllib 사용.
- ClaudeAdapter: anthropic SDK 직결(선택)
실 LLM 응답이 코드펜스/산문에 감싸여도 JSON 배열을 견고하게 추출한다."""
import json
import os
import re
import urllib.request
from typing import Protocol, runtime_checkable


@runtime_checkable
class LLMAdapter(Protocol):
    def rank_with_rationale(self, prompt: str) -> list[dict]:
        ...


def _extract_json_array(text: str) -> list[dict]:
    m = re.search(r"\[.*\]", text or "", re.S)  # 코드펜스/산문 감싸도 첫 JSON 배열 추출
    if not m:
        raise ValueError(f"LLM이 JSON 배열을 반환하지 않음: {(text or '')[:200]!r}")
    return json.loads(m.group(0))


def _http_post_json(url: str, headers: dict, payload: dict, timeout: float = 60.0) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), method="POST")
    req.add_header("Content-Type", "application/json")
    for k, v in headers.items():
        req.add_header(k, v)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


class FakeLLMAdapter:
    def __init__(self, responses: list[list[dict]]):
        self._queue = list(responses)  # 호출마다 다음 응답 (인력→실적 순)

    def rank_with_rationale(self, prompt: str) -> list[dict]:
        return self._queue.pop(0) if self._queue else []


class OpenRouterAdapter:
    """OpenRouter(OpenAI 호환) 경유 LLM. 키·모델은 .env(OPENROUTER_*)에서 읽는다.
    http_post(payload)->dict 를 주입하면 네트워크 없이 테스트 가능."""

    def __init__(self, model: str | None = None, api_key: str | None = None,
                 base_url: str | None = None, http_post=None):
        self._model = model or os.environ.get("OPENROUTER_MODEL") or "anthropic/claude-sonnet-4.5"
        self._key = api_key or os.environ.get("OPENROUTER_API_KEY")
        self._base = (base_url or os.environ.get("OPENROUTER_BASE_URL")
                      or "https://openrouter.ai/api/v1").rstrip("/")
        self._http_post = http_post
        if http_post is None and not self._key:
            raise ValueError("OPENROUTER_API_KEY 미설정 — .env에 키를 넣어주세요")

    def rank_with_rationale(self, prompt: str) -> list[dict]:
        payload = {"model": self._model,
                   "messages": [{"role": "user", "content": prompt}],
                   "max_tokens": 2000}
        if self._http_post is not None:
            resp = self._http_post(payload)
        else:
            resp = _http_post_json(
                f"{self._base}/chat/completions",
                {"Authorization": f"Bearer {self._key}"}, payload)
        return _extract_json_array(resp["choices"][0]["message"]["content"])


class ClaudeAdapter:
    def __init__(self, model: str = "claude-sonnet-4-6", client=None):
        self._model = model
        if client is None:
            import anthropic
            client = anthropic.Anthropic()
        self._client = client

    def rank_with_rationale(self, prompt: str) -> list[dict]:
        msg = self._client.messages.create(
            model=self._model,
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(
            getattr(b, "text", "") for b in msg.content
            if getattr(b, "type", None) == "text"
        ) or getattr(msg.content[0], "text", "")
        return _extract_json_array(text)
