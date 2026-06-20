from bidding_agent.models import (
    PersonnelRecord, PerformanceRecord, Requirements, Recommendation,
)


def test_personnel_record_holds_core_fields_and_raw():
    p = PersonnelRecord(
        person_id="P001", name="허지수", position="팀장", dept="사업총괄",
        career_total_months=47, duty="총괄", certs="", edu_degree="석사",
        raw={"비고": "x"},
    )
    assert p.name == "허지수"
    assert p.career_total_months == 47
    assert p.raw["비고"] == "x"


def test_requirements_defaults_for_sample1():
    r = Requirements(
        task_name="2026 경북 글로벌 미래모빌리티 포럼 기획 및 운영 용역",
        min_career_months=36, similar_min_amount=25_000_000, similar_window_months=36,
    )
    assert r.min_career_months == 36
    assert r.similar_min_amount == 25_000_000


def test_recommendation_pm_flag_defaults_false():
    rec = Recommendation(kind="personnel", ref="허지수", rationale="총괄 적합")
    assert rec.is_pm_candidate is False
