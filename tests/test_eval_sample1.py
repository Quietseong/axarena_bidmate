"""실 LLM EVAL (Phase 6) — 키 있을 때만 실행(.env: OPENROUTER_API_KEY).

Fake가 아닌 실제 LLM이 과제용 DB에서 공고요건에 맞는 '합리적 부분집합'을
근거와 함께 선택하는지 검증한다(선택 품질). 네트워크 필요 → 키 없으면 skip."""
import os

import pytest

from bidding_agent.config import load_dotenv
from bidding_agent.db.loader import find_db_path, load_personnel, load_performance
from bidding_agent.matcher.recommend import recommend
from tests.fixtures.sample1_requirements import SAMPLE1_REQ

load_dotenv()
_HAS_KEY = bool(os.environ.get("OPENROUTER_API_KEY") or os.environ.get("ANTHROPIC_API_KEY"))


@pytest.mark.skipif(not _HAS_KEY, reason="실 LLM 키 없음 (.env에 OPENROUTER_API_KEY 설정)")
def test_real_llm_selects_sane_subset_for_sample1():
    if os.environ.get("OPENROUTER_API_KEY"):
        from bidding_agent.llm.adapter import OpenRouterAdapter
        llm = OpenRouterAdapter()
    else:
        from bidding_agent.llm.adapter import ClaudeAdapter
        llm = ClaudeAdapter()

    path = find_db_path(".")
    people, perfs = load_personnel(path), load_performance(path)
    result = recommend(people, perfs, SAMPLE1_REQ, llm)

    names = {p.name for p in people}
    tasks = {p.task_name for p in perfs}
    # DB 실재 항목의 비어있지 않은 부분집합 + 모든 선택에 근거(생성금지·근거필수 하드제약).
    assert 1 <= len(result["personnel"]) <= len(people)
    assert all(r.ref in names and r.rationale for r in result["personnel"])
    assert all(r.ref in tasks and r.rationale for r in result["performance"])
    # PM 후보는 자동확정이 아니라 표시만(최대 1명 플래그).
    assert sum(r.is_pm_candidate for r in result["personnel"]) <= 1
