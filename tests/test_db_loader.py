import pytest
from openpyxl import Workbook

from bidding_agent.db.loader import (
    find_db_path, load_personnel, load_performance, parse_career_to_months, _col,
)

ROOT = "."


def test_parse_career_to_months():
    assert parse_career_to_months("3년 11개월") == 47
    assert parse_career_to_months("5년 0개월") == 60
    assert parse_career_to_months("") == 0


def test_find_db_path_returns_single_xlsx():
    path = find_db_path(ROOT)
    assert path.endswith(".xlsx")


def test_load_personnel_contains_known_people():
    people = load_personnel(find_db_path(ROOT))
    names = {p.name for p in people}
    # 과제용 DB(DB3_인력)에 실재하는 인력 (32명). 완성본 정답이 아니라 '이 DB의 사실'.
    assert {"최세헌", "허지수", "권은서", "김정민", "정해린", "조병혁"} <= names
    assert len(people) == 32
    heo = next(p for p in people if p.name == "허지수")
    assert heo.career_total_months == 61  # 경력 총합 "5년 1개월"


def test_load_performance_contains_known_projects_with_correct_amounts():
    perfs = load_performance(find_db_path(ROOT))
    assert len(perfs) == 10
    by_name = {p.task_name: p for p in perfs}
    assert "강서구 청년창업 지원센터 운영 위탁" in by_name
    # float 셀(50000000.0) 정확 파싱 — _to_int 10배 버그가 있으면 50,000,000이 아니라 실패.
    assert by_name["영등포구 청년창업 생태계 조성사업 지원사업"].amount == 50_000_000
    assert all(p.amount > 0 for p in perfs)


def test_col_prefers_exact_match_over_substring():
    # 업로드 DB에 '계약금액'과 '계약금액(부가세포함)'이 함께 있어도 정확일치 우선.
    header = {"계약금액부가세포함": 0, "계약금액": 1}
    assert _col(header, "계약금액") == 1


def test_col_raises_on_ambiguous_substring():
    header = {"발주처기관명": 1, "발주처부서명": 2}
    with pytest.raises(KeyError):
        _col(header, "발주처")  # 2개 헤더에 부분일치 → 모호 에러(조용한 오결합 방지)


def test_load_personnel_raises_on_empty_sheet(tmp_path):
    wb = Workbook()
    wb.active.title = "DB3_인력"
    wb.active["A1"] = "DB3. 인력 (제목만, 데이터 없음)"
    p = tmp_path / "empty.xlsx"
    wb.save(p)
    with pytest.raises(ValueError):
        load_personnel(str(p))
