from bidding_agent.models import PersonnelRecord, PerformanceRecord, Requirements
from bidding_agent.matcher.rules import filter_personnel, filter_performance

REQ = Requirements(task_name="t", min_career_months=36,
                   similar_min_amount=25_000_000, similar_window_months=36)


def _p(name, months):
    return PersonnelRecord(name=name, person_id="", position="", dept="",
                           career_total_months=months, duty="", certs="", edu_degree="")


def _f(name, amount):
    return PerformanceRecord(task_name=name, client="", start="", end="",
                             amount=amount, category="", keywords="")


def test_filter_personnel_keeps_career_ge_threshold():
    people = [_p("권은서", 60), _p("박소영", 35)]
    kept = {p.name for p in filter_personnel(people, REQ)}
    assert kept == {"권은서"}  # 박소영 2년11개월(35) < 36 탈락


def test_filter_performance_keeps_amount_ge_threshold():
    perfs = [_f("큰행사", 122_300_000), _f("소액", 1_000_000)]
    kept = {p.task_name for p in filter_performance(perfs, REQ)}
    assert kept == {"큰행사"}
