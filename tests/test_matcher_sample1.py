"""매처 통합 검증 — 업로드된 과제용 DB 기준 '선택 메커니즘'을 검증한다.
Fake LLM으로 선택 메커니즘(규칙필터 ∩ LLM선택, 생성금지, PM 플래그)을 결정적으로 확인.
실제 Claude로 '공고 적합성 품질'이 좋은지는 별도 EVAL(네트워크, CI 분리)이 담당한다 —
Fake로 picks를 주입한 테스트는 메커니즘 검증이지 품질 검증이 아니다."""
from bidding_agent.db.loader import find_db_path, load_personnel, load_performance
from bidding_agent.llm.adapter import FakeLLMAdapter
from bidding_agent.matcher.recommend import recommend, _pick_pm
from bidding_agent.models import Requirements
from tests.fixtures.sample1_requirements import SAMPLE1_REQ

# 과제용 DB에 실재하는 인력/실적 (메커니즘 검증용, 완성본 정답 아님).
DB_PEOPLE_PICK = ["허지수", "권은서", "정해린", "김정민"]
DB_PERF_PICK = [
    "강서구 청년창업 지원센터 운영 위탁",      # 72,000,000
    "1인 창조기업 판로개척 프로그램 운영",      # 68,000,000
    "초기창업패키지 창업기업 멘토링 운영",      # 64,000,000
]


def test_recommend_returns_llm_picked_subset_present_in_db():
    path = find_db_path(".")
    people, perfs = load_personnel(path), load_performance(path)
    fake = FakeLLMAdapter([
        [{"ref": n, "rationale": "역할 적합"} for n in DB_PEOPLE_PICK],
        [{"ref": t, "rationale": "유사 행사 실적"} for t in DB_PERF_PICK],
    ])
    result = recommend(people, perfs, SAMPLE1_REQ, fake)

    assert {r.ref for r in result["personnel"]} == set(DB_PEOPLE_PICK)
    assert {r.ref for r in result["performance"]} == set(DB_PERF_PICK)
    assert all(r.rationale for r in result["personnel"])  # 근거 필수
    assert all(r.rationale for r in result["performance"])


def test_recommend_excludes_llm_pick_not_in_db():
    """생성 금지: LLM이 DB에 없는 이름을 골라도 최종 선택에서 배제."""
    path = find_db_path(".")
    people, perfs = load_personnel(path), load_performance(path)
    fake = FakeLLMAdapter([
        [{"ref": "존재하지않는사람", "rationale": "x"}],
        [{"ref": "존재하지않는실적", "rationale": "x"}],
    ])
    result = recommend(people, perfs, SAMPLE1_REQ, fake)
    assert result["personnel"] == []
    assert result["performance"] == []


def test_recommend_excludes_performance_below_amount_rule():
    """하이브리드 교집합: 금액 규칙 미달 실적은 LLM이 골라도 배제."""
    path = find_db_path(".")
    people, perfs = load_personnel(path), load_performance(path)
    # 임계 60,000,000 → '영등포구...'(50M) 탈락, '1인 창조기업...'(68M) 통과.
    req = Requirements(task_name="t", min_career_months=36,
                       similar_min_amount=60_000_000, similar_window_months=36)
    fake = FakeLLMAdapter([
        [],
        [{"ref": "영등포구 청년창업 생태계 조성사업 지원사업", "rationale": "x"},
         {"ref": "1인 창조기업 판로개척 프로그램 운영", "rationale": "x"}],
    ])
    result = recommend(people, perfs, req, fake)
    refs = {r.ref for r in result["performance"]}
    assert "영등포구 청년창업 생태계 조성사업 지원사업" not in refs
    assert "1인 창조기업 판로개척 프로그램 운영" in refs


def test_recommend_flags_pm_candidate_without_auto_confirm():
    """PM은 후보 표시만(자동확정 금지). _pick_pm 후보가 선택 인력에 있으면 정확히 1명 플래그."""
    path = find_db_path(".")
    people, perfs = load_personnel(path), load_performance(path)
    pm = _pick_pm(people)
    fake = FakeLLMAdapter([
        [{"ref": pm.name, "rationale": "총괄 적합"},
         {"ref": "허지수", "rationale": "실무"}],
        [],
    ])
    result = recommend(people, perfs, SAMPLE1_REQ, fake)
    flagged = [r for r in result["personnel"] if r.is_pm_candidate]
    assert len(flagged) == 1
    assert flagged[0].ref == pm.name


def test_recommend_never_emits_blank_rationale():
    """근거 필수(하드 제약): LLM이 근거 없이 ref만 줘도 빈 근거가 새지 않는다."""
    path = find_db_path(".")
    people, perfs = load_personnel(path), load_performance(path)
    fake = FakeLLMAdapter([
        [{"ref": "허지수"}],  # rationale 없음
        [{"ref": "강서구 청년창업 지원센터 운영 위탁"}],
    ])
    result = recommend(people, perfs, SAMPLE1_REQ, fake)
    assert all(r.rationale for r in result["personnel"])
    assert all(r.rationale for r in result["performance"])
    assert result["personnel"][0].rationale == "[근거 필요]"
