from bidding_agent.db.loader import find_db_path
from bidding_agent.llm.adapter import FakeLLMAdapter
from bidding_agent.orchestrator import build_completion_draft, render_preview
from tests.fixtures.sample1_requirements import SAMPLE1_REQ

PATH = find_db_path(".")


def _fake_team():
    # 과제용 DB 실재 인력/실적 (행사 성격 위주, 메커니즘 데모용).
    people = ["정해린", "허지수", "권은서", "김정민", "강민지", "조병혁"]
    perfs = ["강서구 청년창업 지원센터 운영 위탁", "1인 창조기업 판로개척 프로그램 운영",
             "초기창업패키지 창업기업 멘토링 운영", "G-콘텐츠 테스트베드 지원사업 운영"]
    return FakeLLMAdapter([
        [{"ref": n, "rationale": "행사 기획·운영 역할 적합"} for n in people],
        [{"ref": t, "rationale": "0.25억 이상 유사 운영 실적"} for t in perfs],
    ])


def test_draft_assembles_matched_and_transcribed_slots():
    draft = build_completion_draft(PATH, SAMPLE1_REQ, _fake_team())
    # 매칭 슬롯
    assert {p.record.name for p in draft.personnel} >= {"정해린", "허지수"}
    assert draft.perf_count == 4
    assert draft.career_ge_count == len(draft.personnel)  # 과제용 DB 전원 경력총합 ≥36
    # 전사 슬롯
    assert draft.company.name == "㈜인트윈"
    assert draft.financials.credit_rating == "BBB+"
    assert len(draft.agents) == 3
    # 사실 기반 제재 플래그(해석 주의)
    assert draft.sanctions.has_sanction is True
    assert any("제재이력" in f for f in draft.flags)


def test_draft_flags_missing_pm_when_no_candidate_selected():
    # PM 후보(_pick_pm 결과)를 제외한 팀만 선택 → PM 미지정 플래그.
    fake = FakeLLMAdapter([[{"ref": "허지수", "rationale": "실무"}], []])
    draft = build_completion_draft(PATH, SAMPLE1_REQ, fake)
    assert draft.pm_candidate is None
    assert any("PM" in f for f in draft.flags)
    assert any("수행실적 없음" in f for f in draft.flags)


def test_render_preview_contains_key_sections_and_is_draft():
    preview = render_preview(build_completion_draft(PATH, SAMPLE1_REQ, _fake_team()))
    for token in ("㈜인트윈", "참여인력", "유사 수행실적", "경영상태", "검토용 초안"):
        assert token in preview
    assert "★PM후보" in preview  # PM 후보 표시
